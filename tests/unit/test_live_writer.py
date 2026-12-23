"""Verify Live publication with independent readers and simulated I/O faults."""

import json
import subprocess
import sys
from dataclasses import replace
from datetime import UTC, datetime
from io import FileIO
from pathlib import Path
from unittest.mock import Mock

import pytest

from collector.alerts import AlertOutputError, serialize_alert
from collector.live_writer import LiveAlertWriter
from detection.burst import BurstDecision
from schemas import validator_for

DECISION = BurstDecision(
    rule_id="WIDS-MGMT-BURST", event_type="management_frame_burst", severity="medium",
    sensor_id="lab-sensor-01", frame_subtype="deauthentication", uptime_ms=2000,
    event_count=20, threshold=20, window_ms=10000,
)


def clock() -> datetime:
    return datetime(2026, 12, 23, 8, 0, 0, 123000, tzinfo=UTC)


def test_process_reads_each_alert_before_writer_closes(tmp_path: Path) -> None:
    path = tmp_path / "logs" / "live.jsonl"
    with LiveAlertWriter(path, clock=clock) as writer:
        assert path.read_bytes() == b""
        for count in (20, 25):
            writer.write(replace(DECISION, event_count=count))
            data = subprocess.check_output([
                sys.executable, "-I", "-B", "-c",
                "import pathlib, sys; sys.stdout.buffer.write(pathlib.Path(sys.argv[1]).read_bytes())",
                str(path),
            ], timeout=10)
            assert data.endswith(b"\n") and b"\r" not in data
            alerts = [json.loads(line.decode("utf-8")) for line in data.splitlines()]
            assert [a["evidence"]["event_count"] for a in alerts] == ([20] if count == 20 else [20, 25])
            validator_for("security-alert").validate(alerts[-1])
            assert alerts[-1]["timestamp"] == "2026-12-23T08:00:00.123Z"
            assert alerts[-1]["evidence"]["bssid"] is None
            assert b"src_mac" not in data and b"dst_mac" not in data


def test_restart_preserves_existing_bytes(tmp_path: Path) -> None:
    path = tmp_path / "live.jsonl"
    line = serialize_alert(DECISION, clock=clock).encode()
    previous = line + b"\r\n"
    path.write_bytes(previous)
    for _ in range(2):
        with LiveAlertWriter(path, clock=clock) as writer:
            writer.write(DECISION)
        previous += line + b"\n"
        assert path.read_bytes() == previous


@pytest.mark.parametrize("tail", [b"{", b'{"private-marker":', b"{}\r", b"{}"])
def test_unterminated_tail_is_never_modified(tmp_path: Path, tail: bytes) -> None:
    path = tmp_path / "live.jsonl"
    previous = b"{}\n" + tail
    path.write_bytes(previous)
    with pytest.raises(AlertOutputError, match="incomplete final line") as error:
        with LiveAlertWriter(path):
            pytest.fail("expected startup rejection")
    assert "private-marker" not in str(error.value)
    assert path.read_bytes() == previous
    path.unlink()  # Windows also checks the failed open released the handle.


def test_validation_failure_does_not_append_or_expose_input(tmp_path: Path) -> None:
    path = tmp_path / "live.jsonl"
    with LiveAlertWriter(path) as writer:
        writer.write(DECISION)
        previous = path.read_bytes()
        with pytest.raises(AlertOutputError, match="security-alert v1") as error:
            writer.write(replace(DECISION, sensor_id="private marker"))
        assert "private marker" not in str(error.value)
        assert path.read_bytes() == previous


def test_lifecycle_and_caller_error(tmp_path: Path) -> None:
    path = tmp_path / "live.jsonl"
    writer = LiveAlertWriter(path)
    with pytest.raises(AlertOutputError, match="not open"):
        writer.write(DECISION)
    with pytest.raises(RuntimeError, match="caller"):
        with writer:
            with pytest.raises(AlertOutputError, match="already open"):
                with writer:
                    pytest.fail("nested context accepted")
            raise RuntimeError("caller")
    with pytest.raises(AlertOutputError, match="not open"):
        writer.write(DECISION)
    path.unlink()


def test_open_error_omits_path(tmp_path: Path) -> None:
    directory = tmp_path / "private-marker"
    directory.mkdir()
    with pytest.raises(AlertOutputError, match="open") as error:
        with LiveAlertWriter(directory):
            pytest.fail("opened directory")
    assert "private-marker" not in str(error.value)


@pytest.fixture
def stream(monkeypatch: pytest.MonkeyPatch) -> Mock:
    handle = Mock(spec=FileIO)
    handle.seek.return_value = 0
    handle.write.side_effect = len
    monkeypatch.setattr(Path, "open", lambda *args, **kwargs: handle)
    return handle


def test_tail_read_error_closes_handle(tmp_path: Path, stream: Mock) -> None:
    stream.seek.return_value = 1
    stream.read.side_effect = OSError("private-marker")
    with pytest.raises(AlertOutputError, match="tail") as error:
        with LiveAlertWriter(tmp_path / "live.jsonl"):
            pytest.fail("opened unreadable file")
    assert "private-marker" not in str(error.value)
    stream.close.assert_called_once()
    stream.write.assert_not_called()


@pytest.mark.parametrize("fault", ["short", "write", "flush"])
def test_uncertain_write_stops_without_retry(tmp_path: Path, stream: Mock, fault: str) -> None:
    if fault == "short":
        stream.write.side_effect = lambda line: len(line) - 1
    else:
        getattr(stream, fault).side_effect = OSError("private-marker")
    with LiveAlertWriter(tmp_path / "live.jsonl") as writer:
        with pytest.raises(AlertOutputError, match="write") as error:
            writer.write(DECISION)
        assert "private-marker" not in str(error.value)
        with pytest.raises(AlertOutputError, match="inspect"):
            writer.write(DECISION)
    stream.write.assert_called_once()
    assert stream.flush.call_count == int(fault == "flush")
    stream.close.assert_called_once()


def test_flush_per_alert_and_close_error(tmp_path: Path, stream: Mock) -> None:
    stream.close.side_effect = OSError("private-marker")
    with pytest.raises(AlertOutputError, match="close") as error:
        with LiveAlertWriter(tmp_path / "live.jsonl") as writer:
            writer.write(DECISION)
            writer.write(DECISION)
            assert [call[0] for call in stream.method_calls][-4:] == ["write", "flush"] * 2
    assert "private-marker" not in str(error.value)


def test_close_failure_preserves_original_error(
    tmp_path: Path, stream: Mock, caplog: pytest.LogCaptureFixture
) -> None:
    stream.close.side_effect = OSError("private-marker")
    with pytest.raises(RuntimeError, match="caller"):
        with LiveAlertWriter(tmp_path / "live.jsonl"):
            raise RuntimeError("caller")
    assert "error recovery" in caplog.text
    assert "private-marker" not in caplog.text
