"""Exercise the public Live API with a simulated serial connection."""

import json
import sys
from collections import deque
from contextlib import closing
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from collector import live
from collector.alerts import write_alerts
from collector.live import LiveConfigError, LiveSerialError, LiveSettings, iter_live, iter_live_decisions
from collector.parser import parse_received_event, parse_telemetry
from collector.replay import ReplayLineError, iter_replay
from detection.burst import BurstDecision, ManagementFrameBurstDetector
from detection.config import BurstConfig
from schemas import validator_for

ROOT = Path(__file__).resolve().parents[2]
RECEIVED = datetime(2026, 12, 2, 12, 0, 0, 123456, tzinfo=timezone(timedelta(hours=7)))


class FakeSerial:
    def __init__(self, *reads: bytes | OSError | KeyboardInterrupt) -> None:
        self.reads = deque(reads)
        self.read_sizes: list[int] = []
        self.close_calls = 0

    @property
    def in_waiting(self) -> int:
        result = self.reads[0]
        return len(result) if isinstance(result, bytes) else 0

    def read(self, size: int) -> bytes:
        self.read_sizes.append(size)
        result = self.reads.popleft()
        if not isinstance(result, bytes):
            raise result
        if len(result) > size:
            self.reads.appendleft(result[size:])
        return result[:size]

    def close(self) -> None:
        self.close_calls += 1


class FakeSerialFactory:
    def __init__(self, *opens: FakeSerial | OSError) -> None:
        self.opens = deque(opens)
        self.calls: list[tuple[str, int, float]] = []

    def __call__(self, port: str, baudrate: int, timeout_seconds: float) -> FakeSerial:
        self.calls.append((port, baudrate, timeout_seconds))
        result = self.opens.popleft()
        if isinstance(result, OSError):
            raise result
        return result


@pytest.fixture
def wire_record() -> bytes:
    fixture = ROOT / "tests/fixtures/serial/serial.valid.txt"
    return next(line for line in fixture.read_bytes().splitlines() if line.startswith(b"WIDS:"))


@pytest.fixture
def burst_rule() -> BurstConfig:
    config = BurstConfig.from_toml(ROOT / "configs/detection.example.toml")
    return replace(config, threshold=3, window_ms=1000, cooldown_ms=1000)


def _with_uptime(record: bytes, uptime_ms: int) -> bytes:
    return record.replace(b'"uptime_ms":1200', f'"uptime_ms":{uptime_ms}'.encode())


def test_loads_config_and_passes_settings_to_pyserial(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, wire_record: bytes
) -> None:
    template = (ROOT / "configs/live.example.toml").read_text(encoding="utf-8")
    path = tmp_path / "live.toml"
    path.write_text(
        template.replace('"CHANGE_ME"', '"COM97"')
        .replace("baudrate = 115200", "baudrate = 57600")
        .replace("timeout_seconds = 1.0", "timeout_seconds = 0.25")
        .replace("max_line_bytes = 4096", f"max_line_bytes = {len(wire_record)}")
        .replace("reconnect_attempts = 3", "reconnect_attempts = 1")
        .replace("reconnect_delay_seconds = 1.0", "reconnect_delay_seconds = 0.25"),
        encoding="utf-8",
    )
    source = FakeSerial(wire_record + b"\n")
    opened: list[dict[str, object]] = []

    def serial(**kwargs: object) -> FakeSerial:
        opened.append(kwargs)
        return source

    monkeypatch.setitem(sys.modules, "serial", SimpleNamespace(Serial=serial))
    settings = LiveSettings.from_toml(path)
    assert settings.max_line_bytes == len(wire_record)
    assert (settings.reconnect_attempts, settings.reconnect_delay_seconds) == (1, 0.25)
    with closing(iter_live(settings, clock=lambda: RECEIVED)) as events:
        event = next(events)

    assert opened == [{"port": "COM97", "baudrate": 57600, "timeout": 0.25}]
    assert source.close_calls == 1
    assert event == {
        "schema_version": "1.0",
        "received_at": "2026-12-02T05:00:00.123Z",
        "telemetry": parse_telemetry(wire_record.removeprefix(b"WIDS:")),
    }
    assert parse_received_event(json.dumps(event).encode("utf-8")) == event


@pytest.mark.parametrize(
    ("key", "replacement"),
    [
        ("port", '"CHANGE_ME"'),
        ("port", '""'),
        ("port", "true"),
        ("baudrate", "0"),
        ("baudrate", "115200.0"),
        ("timeout_seconds", "0"),
        ("timeout_seconds", "inf"),
        ("timeout_seconds", "nan"),
        ("timeout_seconds", "true"),
        ("max_line_bytes", "0"),
        ("max_line_bytes", "true"),
        ("reconnect_attempts", "-1"),
        ("reconnect_attempts", "1.5"),
        ("reconnect_attempts", "true"),
        ("reconnect_delay_seconds", "-0.25"),
        ("reconnect_delay_seconds", "inf"),
        ("reconnect_delay_seconds", "nan"),
        ("reconnect_delay_seconds", "true"),
    ],
)
def test_rejects_invalid_serial_settings(tmp_path: Path, key: str, replacement: str) -> None:
    fields = {
        "port": '"SIMULATED"',
        "baudrate": "115200",
        "timeout_seconds": "1.0",
        "max_line_bytes": "4096",
        "reconnect_attempts": "3",
        "reconnect_delay_seconds": "1.0",
    }
    fields[key] = replacement
    limit = fields.pop("max_line_bytes")
    serial_rows = "\n".join(f"{key} = {value}" for key, value in fields.items())
    path = tmp_path / "live.toml"
    path.write_text(f"[collector]\nmax_line_bytes = {limit}\n[serial]\n{serial_rows}\n", encoding="utf-8")

    with pytest.raises(LiveConfigError, match=key):
        LiveSettings.from_toml(path)


def test_defaults_reconnect_settings_when_absent_from_toml(tmp_path: Path) -> None:
    path = tmp_path / "live.toml"
    path.write_text(
        '[collector]\nmax_line_bytes = 4096\n[serial]\nport = "SIMULATED"\n'
        'baudrate = 115200\ntimeout_seconds = 1.0\n',
        encoding="utf-8",
    )

    settings = LiveSettings.from_toml(path)
    assert (settings.reconnect_attempts, settings.reconnect_delay_seconds) == (3, 1.0)


@pytest.mark.parametrize("content", [None, b"[serial", b"\xff", b"serial = 1\n[collector]\n"])
def test_reports_unavailable_or_invalid_toml(tmp_path: Path, content: bytes | None) -> None:
    path = tmp_path / "live.toml"
    if content is not None:
        path.write_bytes(content)
    with pytest.raises(LiveConfigError, match="Live TOML configuration|serial and collector tables"):
        LiveSettings.from_toml(path)


@pytest.mark.parametrize("ending", [b"\n", b"\r\n"])
def test_keeps_split_prefix_and_exact_limit_across_timeouts(
    wire_record: bytes, ending: bytes, monkeypatch: pytest.MonkeyPatch
) -> None:
    last = wire_record[3:] + ending
    source = FakeSerial(wire_record[:3], b"", last[:-1], b"", last[-1:])
    calls: list[str] = []

    def clock() -> datetime:
        assert len(source.read_sizes) == 5
        calls.append("clock")
        return RECEIVED

    def parser(payload: bytes) -> dict[str, object]:
        calls.append("parser")
        assert payload == wire_record.removeprefix(b"WIDS:")
        return parse_telemetry(payload)

    monkeypatch.setattr(live, "parse_telemetry", parser)
    settings = LiveSettings("SIMULATED", 115200, 1, len(wire_record))
    with closing(iter_live(settings, clock=clock, open_serial=lambda *_: source)) as events:
        event = next(events)

    assert calls == ["clock", "parser"]
    assert event["telemetry"]["uptime_ms"] == 1200
    assert event["received_at"] == "2026-12-02T05:00:00.123Z"
    assert source.close_calls == 1


def test_yields_each_line_in_order_even_when_one_read_has_multiple_records(wire_record: bytes) -> None:
    lines = [_with_uptime(wire_record, uptime) for uptime in (1, 2, 3)]
    source = FakeSerial(b"\n".join(lines), b"\n")
    timestamps = iter(RECEIVED + timedelta(seconds=second) for second in range(3))
    settings = LiveSettings("SIMULATED", 115200, 1, 4096)
    with closing(
        iter_live(settings, clock=lambda: next(timestamps), open_serial=lambda *_: source)
    ) as events:
        first = next(events)
        second = next(events)
        assert len(source.read_sizes) == 1
        third = next(events)
        assert len(source.read_sizes) == 2

    assert [item["telemetry"]["uptime_ms"] for item in (first, second, third)] == [1, 2, 3]
    assert [item["received_at"] for item in (first, second, third)] == [
        "2026-12-02T05:00:00.123Z",
        "2026-12-02T05:00:01.123Z",
        "2026-12-02T05:00:02.123Z",
    ]


def test_ignores_debug_and_reports_rejected_lines_without_raw_content(
    wire_record: bytes, caplog: pytest.LogCaptureFixture
) -> None:
    source = FakeSerial(
        b"\nDEBUG_MARKER WIDS:{}\n WIDS:{}\nWIDS:{RAW_MARKER\nWIDS:{}\n" + wire_record + b"\n"
    )
    clock_calls: list[datetime] = []

    def clock() -> datetime:
        clock_calls.append(RECEIVED)
        return RECEIVED

    settings = LiveSettings("SIMULATED", 115200, 1, 4096)
    with closing(iter_live(settings, clock=clock, open_serial=lambda *_: source)) as events:
        assert next(events)["telemetry"]["uptime_ms"] == 1200

    assert len(clock_calls) == 3
    assert [record.args for record in caplog.records] == [("invalid_json",), ("schema_invalid",)]
    assert "DEBUG_MARKER" not in caplog.text
    assert "RAW_MARKER" not in caplog.text


@pytest.mark.parametrize("extra", [b" ", b"\rX", b"\r\r"])
def test_discards_limit_overflow_and_recovers_in_the_same_read(wire_record: bytes, extra: bytes) -> None:
    source = FakeSerial(wire_record + extra + b"\n" + wire_record + b"\n")
    rejections: list[live.LiveRejectionCode] = []
    clock = iter([RECEIVED])
    settings = LiveSettings("SIMULATED", 115200, 1, len(wire_record))
    with closing(
        iter_live(settings, clock=lambda: next(clock), open_serial=lambda *_: source, on_rejected=rejections.append)
    ) as events:
        assert next(events)["telemetry"]["uptime_ms"] == 1200

    assert len(source.read_sizes) == 1
    assert rejections == ["line_too_long"]


def test_counts_utf8_bytes_before_parsing_and_drops_oversized_debug(wire_record: bytes) -> None:
    limit = len(wire_record)
    oversized = b"WIDS:" + b"x" * (limit - 6) + b"\xc3\xa9"
    assert len(oversized.decode("utf-8")) == limit
    source = FakeSerial(b"d" * 4096 + b"\n" + oversized + b"\n" + wire_record + b"\n")
    rejections: list[live.LiveRejectionCode] = []
    clock = iter([RECEIVED])
    settings = LiveSettings("SIMULATED", 115200, 1, limit)
    with closing(
        iter_live(settings, clock=lambda: next(clock), open_serial=lambda *_: source, on_rejected=rejections.append)
    ) as events:
        assert next(events)["telemetry"]["uptime_ms"] == 1200

    assert rejections == ["line_too_long"]
    assert max(source.read_sizes) == 1024


def test_discard_state_survives_timeout_and_ignores_prefix_inside_dropped_line(wire_record: bytes) -> None:
    embedded = _with_uptime(wire_record, 99)
    source = FakeSerial(wire_record + b" ", b"", embedded + b"\n" + wire_record + b"\n")
    rejections: list[live.LiveRejectionCode] = []
    settings = LiveSettings("SIMULATED", 115200, 1, len(wire_record))
    with closing(iter_live(settings, open_serial=lambda *_: source, on_rejected=rejections.append)) as events:
        assert next(events)["telemetry"]["uptime_ms"] == 1200

    assert rejections == ["line_too_long"]


def test_rejects_prefixed_lines_with_a_limit_shorter_than_the_prefix() -> None:
    source = FakeSerial(b"WID", b"S:{}\nDEBUG\n", OSError("SERIAL_MARKER"))
    rejections: list[live.LiveRejectionCode] = []
    settings = LiveSettings("SIMULATED", 115200, 1, 3)
    with pytest.raises(LiveSerialError, match="^serial_read_failed$"):
        next(iter_live(settings, open_serial=lambda *_: source, on_rejected=rejections.append))

    assert rejections == ["line_too_long"]
    assert source.close_calls == 1


def test_reports_initial_open_failure_without_retrying() -> None:
    opens: list[tuple[object, ...]] = []

    def fail(*settings: object) -> FakeSerial:
        opens.append(settings)
        raise OSError("SERIAL_MARKER")

    with pytest.raises(LiveSerialError, match="^serial_open_failed$"):
        next(iter_live(LiveSettings("SIMULATED", 115200, 1, 4096), open_serial=fail))
    assert opens == [("SIMULATED", 115200, 1)]


def test_read_failure_closes_connection_after_an_event(wire_record: bytes) -> None:
    source = FakeSerial(wire_record + b"\nWID", OSError("SERIAL_MARKER"))
    settings = LiveSettings("SIMULATED", 115200, 1, 4096)
    with closing(iter_live(settings, open_serial=lambda *_: source)) as events:
        assert next(events)["telemetry"]["uptime_ms"] == 1200
        with pytest.raises(LiveSerialError, match="^serial_read_failed$") as failure:
            next(events)
    assert failure.value.code == "serial_read_failed"
    assert source.close_calls == 1


def test_reports_missing_optional_pyserial(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "serial", None)
    with pytest.raises(LiveSerialError, match="^pyserial_unavailable$"):
        next(iter_live(LiveSettings("SIMULATED", 115200, 1, 4096)))


def test_reconnect_clears_partial_prefix_and_resets_window_and_cooldown(
    wire_record: bytes, burst_rule: BurstConfig, caplog: pytest.LogCaptureFixture
) -> None:
    before = [_with_uptime(wire_record, uptime) for uptime in (100, 400, 600)]
    old_suffix = _with_uptime(wire_record, 650)[3:]
    after = [_with_uptime(wire_record, uptime) for uptime in (700, 800, 900)]
    old_port = FakeSerial(b"\n".join([*before, b"WID"]), OSError("READ_MARKER"))
    new_port = FakeSerial(b"\n".join([old_suffix, *after]) + b"\n", KeyboardInterrupt())
    open_serial = FakeSerialFactory(old_port, OSError("OPEN_MARKER"), new_port)
    waits: list[float] = []

    def wait(delay: float) -> None:
        assert old_port.close_calls == 1
        waits.append(delay)

    settings = LiveSettings("SIMULATED", 57600, 0.25, 4096)
    decisions = list(iter_live_decisions(settings, burst_rule, open_serial=open_serial, wait=wait))

    assert [(item.uptime_ms, item.event_count) for item in decisions] == [(600, 3), (900, 3)]
    assert waits == [1.0, 1.0]
    assert open_serial.calls == [("SIMULATED", 57600, 0.25)] * 3
    assert new_port.close_calls == 1
    assert [record.args for record in caplog.records] == [("serial_read_failed",), ("serial_open_failed",)]
    assert "READ_MARKER" not in caplog.text and "OPEN_MARKER" not in caplog.text


def test_reconnect_clears_discard_state_from_oversized_line(
    wire_record: bytes, burst_rule: BurstConfig
) -> None:
    old_port = FakeSerial(wire_record + b" ", OSError("disconnected"))
    new_port = FakeSerial(wire_record + b"\n", KeyboardInterrupt())
    open_serial = FakeSerialFactory(old_port, new_port)
    waits: list[float] = []
    rejections: list[live.LiveRejectionCode] = []
    settings = LiveSettings("SIMULATED", 115200, 1, len(wire_record))
    decisions = list(
        iter_live_decisions(
            settings,
            replace(burst_rule, threshold=1),
            open_serial=open_serial,
            wait=waits.append,
            on_rejected=rejections.append,
        )
    )

    assert [(item.uptime_ms, item.event_count) for item in decisions] == [(1200, 1)]
    assert rejections == ["line_too_long"]
    assert waits == [1.0]
    assert old_port.close_calls == new_port.close_calls == 1


@pytest.mark.parametrize(("attempts", "delay"), [(3, 1.0), (1, 0.25)])
def test_reconnect_exhaustion_respects_configured_budget_and_delay(
    attempts: int, delay: float, burst_rule: BurstConfig
) -> None:
    old_port = FakeSerial(OSError("disconnected"))
    open_serial = FakeSerialFactory(old_port, *(OSError("port busy") for _ in range(attempts)))
    waits: list[float] = []
    settings = LiveSettings(
        "SIMULATED", 115200, 1, 4096, reconnect_attempts=attempts, reconnect_delay_seconds=delay
    )

    with pytest.raises(LiveSerialError, match="^serial_reconnect_exhausted$") as failure:
        list(iter_live_decisions(settings, burst_rule, open_serial=open_serial, wait=waits.append))

    assert failure.value.code == "serial_reconnect_exhausted"
    assert waits == [delay] * attempts
    assert len(open_serial.calls) == attempts + 1
    assert old_port.close_calls == 1


@pytest.mark.parametrize("attempts", [0, 3])
def test_initial_open_failure_stops_before_waiting(attempts: int, burst_rule: BurstConfig) -> None:
    open_serial = FakeSerialFactory(OSError("port busy"))
    waits: list[float] = []
    settings = LiveSettings("SIMULATED", 115200, 1, 4096, reconnect_attempts=attempts)

    with pytest.raises(LiveSerialError, match="^serial_open_failed$"):
        list(iter_live_decisions(settings, burst_rule, open_serial=open_serial, wait=waits.append))

    assert len(open_serial.calls) == 1
    assert waits == []


def test_zero_retries_reports_read_failure_without_reopening(burst_rule: BurstConfig) -> None:
    source = FakeSerial(OSError("disconnected"))
    open_serial = FakeSerialFactory(source)
    waits: list[float] = []
    settings = LiveSettings("SIMULATED", 115200, 1, 4096, reconnect_attempts=0)

    with pytest.raises(LiveSerialError, match="^serial_read_failed$"):
        list(iter_live_decisions(settings, burst_rule, open_serial=open_serial, wait=waits.append))

    assert len(open_serial.calls) == 1
    assert waits == []
    assert source.close_calls == 1


def test_successful_reopen_renews_budget_even_if_the_next_read_fails(burst_rule: BurstConfig) -> None:
    old_port = FakeSerial(OSError("first disconnect"))
    failed_port = FakeSerial(OSError("second disconnect"))
    new_port = FakeSerial(KeyboardInterrupt())
    open_serial = FakeSerialFactory(old_port, failed_port, new_port)
    waits: list[float] = []
    settings = LiveSettings("SIMULATED", 115200, 1, 4096, reconnect_attempts=1)

    assert list(iter_live_decisions(settings, burst_rule, open_serial=open_serial, wait=waits.append)) == []
    assert len(open_serial.calls) == 3
    assert waits == [1.0, 1.0]
    assert old_port.close_calls == failed_port.close_calls == new_port.close_calls == 1


@pytest.mark.parametrize("during_wait", [False, True])
def test_interrupt_discards_partial_line_and_stops_without_reopening(
    during_wait: bool, burst_rule: BurstConfig
) -> None:
    error = OSError("disconnected") if during_wait else KeyboardInterrupt()
    source = FakeSerial(b"WIDS:{", error)
    open_serial = FakeSerialFactory(source)
    waits: list[float] = []
    rejections: list[live.LiveRejectionCode] = []

    def interrupt_wait(delay: float) -> None:
        assert source.close_calls == 1
        waits.append(delay)
        raise KeyboardInterrupt

    settings = LiveSettings("SIMULATED", 115200, 1, 4096)
    assert list(
        iter_live_decisions(
            settings, burst_rule, open_serial=open_serial, wait=interrupt_wait, on_rejected=rejections.append
        )
    ) == []
    assert len(open_serial.calls) == 1
    assert waits == ([1.0] if during_wait else [])
    assert rejections == []
    assert source.close_calls == 1


def test_timeout_and_rejected_lines_keep_the_connection_and_detector_state(
    wire_record: bytes, burst_rule: BurstConfig
) -> None:
    first = _with_uptime(wire_record, 900)
    source = FakeSerial(
        first + b"\nWID", b"", b"S:{\n" + wire_record + b" \n" + wire_record + b"\n", KeyboardInterrupt()
    )
    open_serial = FakeSerialFactory(source)
    waits: list[float] = []
    rejections: list[live.LiveRejectionCode] = []
    settings = LiveSettings("SIMULATED", 115200, 1, len(wire_record))
    decisions = list(
        iter_live_decisions(
            settings,
            replace(burst_rule, threshold=2),
            open_serial=open_serial,
            wait=waits.append,
            on_rejected=rejections.append,
        )
    )

    assert [(item.uptime_ms, item.event_count) for item in decisions] == [(1200, 2)]
    assert len(open_serial.calls) == 1
    assert waits == []
    assert rejections == ["invalid_json", "line_too_long"]
    assert source.close_calls == 1


def test_closing_decision_iterator_closes_active_port_without_retrying(
    wire_record: bytes, burst_rule: BurstConfig
) -> None:
    source = FakeSerial(wire_record + b"\n")
    open_serial = FakeSerialFactory(source)
    waits: list[float] = []
    settings = LiveSettings("SIMULATED", 115200, 1, 4096)
    with closing(
        iter_live_decisions(settings, replace(burst_rule, threshold=1), open_serial=open_serial, wait=waits.append)
    ) as decisions:
        assert next(decisions).uptime_ms == 1200

    assert source.close_calls == 1
    assert len(open_serial.calls) == 1
    assert waits == []


@pytest.mark.parametrize(
    ("scenario", "record_count", "trigger_uptime_ms"),
    [("benign", 19, None), ("positive", 20, 2000)],
    ids=["benign", "positive"],
)
def test_live_and_replay_match_decisions_and_private_alerts(
    scenario: str,
    record_count: int,
    trigger_uptime_ms: int | None,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    fixture = ROOT / f"tests/fixtures/telemetry/management-burst.{scenario}.jsonl"
    rule = BurstConfig.from_toml(ROOT / "configs/detection.example.toml")
    wire = b"".join(b"WIDS:" + line + b"\n" for line in fixture.read_bytes().splitlines())
    source = FakeSerial(wire[:3], wire[3:], KeyboardInterrupt())
    open_serial = FakeSerialFactory(source)
    live_clock_samples: list[datetime] = []
    live_rejections: list[live.LiveRejectionCode] = []
    replay_rejections: list[ReplayLineError] = []
    waits: list[float] = []

    def live_clock() -> datetime:
        live_clock_samples.append(RECEIVED)
        return RECEIVED

    settings = LiveSettings("SIMULATED", 115200, 1, 4096)
    live_decisions = list(
        iter_live_decisions(
            settings,
            rule,
            clock=live_clock,
            open_serial=open_serial,
            on_rejected=live_rejections.append,
            wait=waits.append,
        )
    )
    replay_events = list(
        iter_replay(
            fixture,
            input_format="telemetry_jsonl",
            clock=lambda: RECEIVED,
            on_invalid_line=replay_rejections.append,
        )
    )
    replay_detector = ManagementFrameBurstDetector(rule)
    replay_decisions: list[BurstDecision] = []
    for event in replay_events:
        decision = replay_detector.observe(event)
        if decision is not None:
            replay_decisions.append(decision)

    assert len(live_clock_samples) == len(replay_events) == record_count
    assert live_rejections == replay_rejections == []
    assert len(open_serial.calls) == source.close_calls == 1
    assert waits == []
    assert not source.reads

    expected_decisions: list[BurstDecision] = []
    if trigger_uptime_ms is not None:
        expected_decisions.append(
            BurstDecision(
                rule_id="WIDS-MGMT-BURST",
                event_type="management_frame_burst",
                severity="medium",
                sensor_id="lab-sensor-01",
                frame_subtype="deauthentication",
                uptime_ms=trigger_uptime_ms,
                event_count=20,
                threshold=20,
                window_ms=10000,
            )
        )
    assert live_decisions == replay_decisions == expected_decisions

    live_output = tmp_path / "live.alerts.jsonl"
    replay_output = tmp_path / "replay.alerts.jsonl"
    alert_created = RECEIVED + timedelta(seconds=1)
    assert write_alerts(live_output, live_decisions, clock=lambda: alert_created) == len(expected_decisions)
    assert write_alerts(replay_output, replay_decisions, clock=lambda: alert_created) == len(expected_decisions)
    assert live_output.read_bytes() == replay_output.read_bytes()
    assert set(tmp_path.iterdir()) == {live_output, replay_output}

    alerts = [json.loads(line) for line in live_output.read_text(encoding="utf-8").splitlines()]
    assert len(alerts) == len(expected_decisions)
    validator = validator_for("security-alert")
    for alert in alerts:
        validator.validate(alert)
        assert alert["timestamp"] == "2026-12-02T05:00:01.123Z"
        assert alert["rule_id"] == "WIDS-MGMT-BURST"
        assert alert["evidence"] == {
            "frame_subtype": "deauthentication",
            "event_count": 20,
            "threshold": 20,
            "window_ms": 10000,
            "bssid": None,
        }
