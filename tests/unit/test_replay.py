"""Tests for the Replay API and CLI."""

import json
from datetime import UTC, datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path
from typing import IO, Any

import pytest

from collector.replay import ReplayLineError, iter_replay, main
from schemas import validator_for

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests" / "fixtures" / "telemetry" / "telemetry.valid.jsonl"
RECORDED_FIXTURE = ROOT / "tests" / "fixtures" / "envelopes" / "received-event.valid.jsonl"


def test_replay_fixture_yields_valid_envelopes_with_injected_clock() -> None:
    fixed_time = datetime(2026, 11, 30, 9, 0, 0, 123456, tzinfo=timezone(timedelta(hours=7)))
    events = list(iter_replay(FIXTURE, clock=lambda: fixed_time))

    assert [event["telemetry"]["uptime_ms"] for event in events] == [1200, 1250]
    assert [event["received_at"] for event in events] == ["2026-11-30T02:00:00.123Z"] * 2
    validator = validator_for("received-event")
    for event in events:
        validator.validate(event)


def test_replay_preserves_decreasing_uptime_and_reads_final_line(tmp_path: Path) -> None:
    source = tmp_path / "decreasing.jsonl"
    first, second = FIXTURE.read_bytes().splitlines()
    source.write_bytes(second + b"\r\n" + first)
    times = iter([datetime(2026, 11, 30, 2, 0, 0, tzinfo=UTC), datetime(2026, 11, 30, 2, 0, 1, tzinfo=UTC)])

    events = list(iter_replay(source, clock=lambda: next(times)))

    assert [event["telemetry"]["uptime_ms"] for event in events] == [1250, 1200]
    assert [event["received_at"] for event in events] == [
        "2026-11-30T02:00:00.000Z",
        "2026-11-30T02:00:01.000Z",
    ]


def test_replay_rejects_naive_clock() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        next(iter_replay(FIXTURE, clock=lambda: datetime(2026, 11, 30)))


def test_replay_preserves_recorded_timestamp_without_calling_clock() -> None:
    def unexpected_clock() -> datetime:
        pytest.fail("Replay called the clock for a recorded envelope")

    events = list(iter_replay(RECORDED_FIXTURE, input_format="received_event_jsonl", clock=unexpected_clock))

    assert events == [json.loads(RECORDED_FIXTURE.read_bytes())]
    assert events[0]["received_at"] == "2026-10-27T02:00:00.000Z"
    assert events[0]["telemetry"]["uptime_ms"] == 1200


def test_replay_keeps_file_order_for_decreasing_recorded_timestamps(tmp_path: Path) -> None:
    source = tmp_path / "recorded.jsonl"
    original = RECORDED_FIXTURE.read_bytes().rstrip()
    later = original.replace(b"2026-10-27T02:00:00.000Z", b"2026-10-27T02:00:01.000Z", 1)
    source.write_bytes(later + b"\n" + original + b"\n")

    events = list(iter_replay(source, input_format="received_event_jsonl"))

    assert [event["received_at"] for event in events] == [
        "2026-10-27T02:00:01.000Z",
        "2026-10-27T02:00:00.000Z",
    ]


def _write_config(config_path: Path, input_path: Path, input_format: str = "telemetry_jsonl") -> None:
    config_path.write_text(
        f'[replay]\ninput_format = "{input_format}"\n'
        f"input_path = {json.dumps(input_path.as_posix(), ensure_ascii=False)}\n",
        encoding="utf-8",
    )


@pytest.mark.parametrize("absolute", [False, True])
def test_cli_resolves_configured_input_path_from_another_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], absolute: bool
) -> None:
    config = tmp_path / "replay.toml"
    _write_config(config, FIXTURE if absolute else FIXTURE.relative_to(ROOT))
    monkeypatch.chdir(tmp_path)

    assert main(["--config", config.name]) == 0
    assert capsys.readouterr() == ("Accepted records: 2\n", "")


@pytest.mark.parametrize(
    ("input_path", "input_format", "accepted"),
    [(FIXTURE, "telemetry_jsonl", 2), (RECORDED_FIXTURE, "received_event_jsonl", 1)],
)
@pytest.mark.parametrize("explicit_privacy", [False, True])
def test_cli_keeps_default_privacy_with_configured_output_path(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    input_path: Path,
    input_format: str,
    accepted: int,
    explicit_privacy: bool,
) -> None:
    config = tmp_path / "replay.toml"
    output = tmp_path / "events.jsonl"
    _write_config(config, input_path.relative_to(ROOT), input_format)
    with config.open("a", encoding="utf-8") as stream:
        stream.write(f"\n[collector]\noutput_path = {json.dumps(output.as_posix(), ensure_ascii=False)}\n")
        if explicit_privacy:
            stream.write("\n[privacy]\npersist_identifiers = false\n")

    assert main(["--config", str(config)]) == 0
    assert capsys.readouterr() == (f"Accepted records: {accepted}\n", "")
    assert not output.exists()


@pytest.mark.parametrize(
    ("input_path", "input_format", "rejected"),
    [(FIXTURE, "received_event_jsonl", 2), (RECORDED_FIXTURE, "telemetry_jsonl", 1)],
)
def test_cli_rejects_a_record_from_the_other_format(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], input_path: Path, input_format: str, rejected: int
) -> None:
    config = tmp_path / "replay.toml"
    _write_config(config, input_path, input_format)

    assert main(["--config", str(config)]) == 1
    assert capsys.readouterr() == (
        f"Accepted records: 0\nRejected records: {rejected}\n",
        "".join(f"Replay skipped line {line} (schema_invalid).\n" for line in range(1, rejected + 1)),
    )


@pytest.mark.parametrize("input_format", ["telemetry_jsonl", "received_event_jsonl"])
def test_replay_continues_after_invalid_line_and_does_not_expose_record(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], input_format: str
) -> None:
    source = tmp_path / "malformed.jsonl"
    if input_format == "received_event_jsonl":
        first = RECORDED_FIXTURE.read_bytes().rstrip()
        later = json.loads(first)
        later["telemetry"]["uptime_ms"] = 1250
        second = json.dumps(later).encode("utf-8")
    else:
        first, second = FIXTURE.read_bytes().splitlines()
    source.write_bytes(first + b'\n{"private-marker":\n' + second + b"\n")
    config = tmp_path / "replay.toml"
    _write_config(config, source, input_format)
    diagnostics: list[ReplayLineError] = []

    events = list(iter_replay(source, input_format=input_format, on_invalid_line=diagnostics.append))
    assert [event["telemetry"]["uptime_ms"] for event in events] == [1200, 1250]
    assert [(error.line_number, error.code) for error in diagnostics] == [(2, "invalid_json")]

    assert main(["--config", str(config)]) == 1
    assert capsys.readouterr() == (
        "Accepted records: 2\nRejected records: 1\n",
        "Replay skipped line 2 (invalid_json).\n",
    )


def test_replay_logs_safe_diagnostic_by_default(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    source = tmp_path / "malformed.jsonl"
    source.write_bytes(b'{"private-marker":\n' + FIXTURE.read_bytes())

    assert len(list(iter_replay(source))) == 2
    assert caplog.messages == ["Replay skipped line 1 (invalid_json)."]


@pytest.mark.parametrize(
    ("content", "reason"),
    [
        ('[invalid', "valid UTF-8 TOML"),
        ('[collector]\nmode = "replay"', "requires a [replay] table"),
        ('[replay]\ninput_path = "input.jsonl"', "input_format must be set"),
        (
            '[replay]\ninput_format = "serial_text"\ninput_path = "input.jsonl"',
            "input_format must be telemetry_jsonl or received_event_jsonl",
        ),
        ('[replay]\ninput_format = "telemetry_jsonl"\ninput_path = 123', "nonempty file path"),
    ],
)
def test_cli_rejects_invalid_config(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], content: str, reason: str
) -> None:
    config = tmp_path / "invalid.toml"
    config.write_text(content, encoding="utf-8")

    assert main(["--config", str(config)]) == 1
    out, err = capsys.readouterr()
    assert not out
    assert reason in err


def test_cli_reports_unavailable_config_and_input_files(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    config = tmp_path / "replay.toml"
    assert main(["--config", str(config)]) == 1
    assert capsys.readouterr() == ("", "Replay failed: could not read the Replay configuration.\n")

    missing = tmp_path / "missing.jsonl"
    with pytest.raises(FileNotFoundError):
        next(iter_replay(missing))

    _write_config(config, missing)
    assert main(["--config", str(config)]) == 1
    assert capsys.readouterr() == ("", "Replay could not open or read the input file.\n")


def test_replay_propagates_a_mid_file_read_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    class FailingReader(BytesIO):
        def __next__(self) -> bytes:
            if self.tell():
                raise OSError("simulated read failure")
            return super().__next__()

    source = tmp_path / "broken.jsonl"
    config = tmp_path / "replay.toml"
    _write_config(config, source)
    valid_bytes = FIXTURE.read_bytes()
    original_open = Path.open
    readers: list[FailingReader] = []

    def open_file(path: Path, *args: Any, **kwargs: Any) -> IO[Any]:
        if path == source:
            reader = FailingReader(valid_bytes)
            readers.append(reader)
            return reader
        return original_open(path, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "open", open_file)
        events = iter_replay(source)
        assert next(events)["telemetry"]["uptime_ms"] == 1200
        with pytest.raises(OSError, match="simulated read failure"):
            next(events)

        assert main(["--config", str(config)]) == 1

    assert all(reader.closed for reader in readers)
    assert capsys.readouterr() == ("", "Replay could not open or read the input file.\n")
