"""Exercise real Live and Replay pipelines with synthetic inputs only."""

import json
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from unittest.mock import Mock

import pytest

from collector import live_cli, replay
from collector.live_config import LiveConfig
from schemas import validator_for

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests/fixtures/telemetry/management-burst.positive.jsonl"
BURST = FIXTURE.read_bytes().splitlines()


@pytest.fixture
def config(tmp_path: Path) -> LiveConfig:
    path = tmp_path / "live.toml"
    template = (ROOT / "configs/live.example.toml").read_text(encoding="utf-8")
    text = template.replace('"CHANGE_ME"', '"COM97"')
    text = text.replace("data/events.jsonl", (tmp_path / "raw.jsonl").as_posix())
    text = text.replace("logs/security-alerts.jsonl", (tmp_path / "live.jsonl").as_posix())
    path.write_text(text, encoding="utf-8")
    return LiveConfig.from_toml(path)


def wire(records: list[bytes]) -> bytes:
    return b"".join(b"WIDS:" + record + b"\n" for record in records)


def at(uptime: int) -> bytes:
    return json.dumps(dict(json.loads(BURST[0]), uptime_ms=uptime)).encode()


class Serial:
    """Resume the script only after the previous batch has been processed."""

    in_waiting = 73  # Split records across reads.

    def __init__(self, batches: Iterator[bytes]) -> None:
        self.batches = batches
        self.pending = b""
        self.closed = False

    def read(self, size: int) -> bytes:
        assert not self.closed
        if not self.pending:
            self.pending = next(self.batches, b"")
            if not self.pending:
                raise KeyboardInterrupt
        chunk, self.pending = self.pending[:size], self.pending[size:]
        return chunk

    def close(self) -> None:
        self.closed = True


def read_external(path: Path) -> bytes:
    return subprocess.check_output(
        [sys.executable, "-I", "-B", "-c",
         "import pathlib,sys; sys.stdout.buffer.write(pathlib.Path(sys.argv[1]).read_bytes())",
         str(path)],
        timeout=15,
    )


@pytest.mark.parametrize(("size", "expected"), [(19, 0), (20, 1)])
def test_independent_threshold_sessions(config: LiveConfig, size: int, expected: int) -> None:
    def session() -> Iterator[bytes]:
        yield wire(BURST[:size])
        assert read_external(config.output_path).count(b"\n") == expected

    port = Serial(session())
    assert live_cli.run(config, open_serial=Mock(return_value=port)) == 0
    assert port.closed and config.output_path.read_bytes().count(b"\n") == expected


def test_live_visibility_cooldown_and_replay(
    config: LiveConfig, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    log = config.output_path
    # First trigger at 2,000 ms. Build a fresh qualifying window just before expiry.
    suppressed = [at(t) for t in range(31980, 32000)]
    expiry = [at(32000)]
    snapshots: list[bytes] = []

    def session() -> Iterator[bytes]:
        yield b"debug private-marker\nWIDS:private-marker\n" + wire(BURST[:19])
        assert read_external(log) == b""
        yield wire(BURST[19:])
        first = read_external(log)
        assert first.endswith(b"\n") and first.count(b"\n") == 1
        yield wire(suppressed)
        assert read_external(log) == first
        yield wire(expiry)
        second = read_external(log)
        assert second.startswith(first) and second.endswith(b"\n") and second.count(b"\n") == 2
        snapshots.append(second)

    port = Serial(session())
    assert live_cli.run(config, open_serial=Mock(return_value=port)) == 0
    assert port.closed and snapshots == [log.read_bytes()]
    output = capsys.readouterr()
    assert "Alerts written: 2" in output.out and "Rejected records: 1" in output.out
    assert "invalid_json" in output.err and "private-marker" not in output.out + output.err
    assert not (tmp_path / "raw.jsonl").exists()
    for marker in (b"private-marker", b"WIDS:", b"src_mac", b"dst_mac", b"uptime_ms",
                   json.loads(BURST[0])["bssid"].encode()):
        assert marker not in snapshots[0]

    source = tmp_path / "events.jsonl"
    source.write_bytes(b"\n".join(BURST + suppressed + expiry) + b"\n")
    snapshot = tmp_path / "replay.jsonl"
    path = tmp_path / "replay.toml"
    template = (ROOT / "configs/replay.example.toml").read_text(encoding="utf-8")
    text = template.replace("tests/fixtures/telemetry/telemetry.valid.jsonl", source.as_posix())
    text = text.replace("logs/replayed-security-alerts.jsonl", snapshot.as_posix())
    path.write_text(text.replace("# detection_config_path =", "detection_config_path ="), encoding="utf-8")
    assert replay.main(["--config", str(path)]) == 0
    assert "Accepted records: 41" in capsys.readouterr().out
    assert log.read_bytes() == snapshots[0]
    validator = validator_for("security-alert")
    for count, live_line, replay_line in zip(
        (20, 21), snapshots[0].splitlines(), snapshot.read_bytes().splitlines(), strict=True
    ):
        actual, expected = json.loads(live_line), json.loads(replay_line)
        for alert in (actual, expected):
            validator.validate(alert)
            assert alert.pop("timestamp").endswith("Z")
        assert actual == expected
        assert actual["rule_id"] == "WIDS-MGMT-BURST" and actual["severity"] == "medium"
        assert actual["evidence"] == {
            "frame_subtype": "deauthentication", "event_count": count,
            "threshold": 20, "window_ms": 10000, "bssid": None,
        }


def test_reconnect_resets_partial_window_and_restart_appends(config: LiveConfig) -> None:
    log = config.output_path

    def disconnected() -> Iterator[bytes]:
        yield wire(BURST[:19])
        raise OSError("simulated disconnect")

    def resumed() -> Iterator[bytes]:
        yield wire([at(2000)])
        assert log.read_bytes() == b""
        yield wire([at(t) for t in range(2100, 4000, 100)])

    first, second = Serial(disconnected()), Serial(resumed())
    delays: list[float] = []
    assert live_cli.run(config, open_serial=Mock(side_effect=[first, second]), wait=delays.append) == 0
    assert first.closed and second.closed and delays == [config.serial.reconnect_delay_seconds]
    original = log.read_bytes()
    assert json.loads(original)["evidence"]["event_count"] == 20
    third = Serial(iter([wire(BURST)]))
    assert live_cli.run(config, open_serial=Mock(return_value=third)) == 0
    combined = log.read_bytes()
    assert third.closed and combined.startswith(original) and combined.count(b"\n") == 2


def test_incomplete_log_prevents_serial_open(config: LiveConfig) -> None:
    config.output_path.write_bytes(b'{"partial":')
    factory = Mock()
    assert live_cli.run(config, open_serial=factory) == 1
    factory.assert_not_called()
    assert config.output_path.read_bytes() == b'{"partial":'
