"""Exercise the foreground Live runner using synthetic serial input only."""

import json
import subprocess
import sys
from functools import partial
from pathlib import Path
from unittest.mock import Mock

import pytest

from collector import live_cli
from collector.alerts import AlertOutputError
from collector.live_config import LiveConfig
from collector.live_writer import LiveAlertWriter

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests/fixtures/telemetry/management-burst.positive.jsonl"
WIRE = b"".join(b"WIDS:" + line + b"\n" for line in FIXTURE.read_bytes().splitlines())


@pytest.fixture
def config(tmp_path: Path) -> Path:
    path = tmp_path / "live.toml"
    output = tmp_path / "logs/live.jsonl"
    text = (ROOT / "configs/live.example.toml").read_text(encoding="utf-8")
    text = text.replace('"CHANGE_ME"', '"COM97"').replace("logs/security-alerts.jsonl", output.as_posix())
    path.write_text(text, encoding="utf-8")
    return path


def port(data: bytes, stop: BaseException) -> Mock:
    serial = Mock(in_waiting=1024)
    serial.read.side_effect = [data[i:i + 1024] for i in range(0, len(data), 1024)] + [stop]
    return serial


def test_check_config_entrypoint_has_no_output_side_effects(config: Path) -> None:
    result = subprocess.run(
        [sys.executable, "-B", "-m", "collector.live_cli", "--config", str(config), "--check-config"],
        cwd=ROOT, capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0 and "valid" in result.stdout
    assert result.stderr == ""
    assert not (config.parent / "logs").exists()


@pytest.mark.parametrize("invalid", [b"private-marker =", b"\xff", b'[collector]\nmode="live"'])
def test_bad_config_stops_before_runner(
    config: Path, invalid: bytes, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    config.write_bytes(invalid)
    runner = Mock()
    monkeypatch.setattr(live_cli, "run", runner)
    assert live_cli.main(["--config", str(config)]) == 2
    runner.assert_not_called()
    error = capsys.readouterr().err
    assert "private-marker" not in error and str(config) not in error


def test_no_abbreviated_check_flag(config: Path, capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as error:
        live_cli.main(["--config", str(config), "--check"])
    assert error.value.code == 2
    assert str(config) not in capsys.readouterr().err


def test_check_only_never_runs_collector(
    config: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    runner = Mock()
    monkeypatch.setattr(live_cli, "run", runner)
    assert live_cli.main(["--check-config", "--config", str(config)]) == 0
    assert live_cli.main(["--config", str(ROOT / "configs/live.example.toml")]) == 2
    runner.assert_not_called()
    diagnostic = capsys.readouterr().err
    assert "serial.port" in diagnostic and "CHANGE_ME" not in diagnostic


def test_initial_open_failure(config: Path, capsys: pytest.CaptureFixture[str]) -> None:
    factory = Mock(side_effect=OSError("private-marker"))
    assert live_cli.run(LiveConfig.from_toml(config), open_serial=factory) == 1
    factory.assert_called_once()
    summary = capsys.readouterr()
    assert "serial_open_failed" in summary.err and "private-marker" not in summary.err


def test_cli_reconnects_publishes_and_closes(
    config: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    first = port(b"debug private-marker\nWIDS:private-marker\n", OSError("private-marker"))
    second = port(WIRE, KeyboardInterrupt())
    factory = Mock(side_effect=[first, second])
    wait = Mock()
    monkeypatch.setattr(live_cli, "run", partial(live_cli.run, open_serial=factory, wait=wait))
    assert live_cli.main(["--config", str(config)]) == 0
    wait.assert_called_once_with(1.0)
    first.close.assert_called_once()
    second.close.assert_called_once()
    output = config.parent / "logs/live.jsonl"
    alert = json.loads(output.read_bytes())
    assert alert["evidence"]["bssid"] is None
    assert alert["evidence"]["event_count"] == 20
    output.unlink()
    summary = capsys.readouterr()
    assert "Alerts written: 1" in summary.out and "Rejected records: 1" in summary.out
    assert "invalid_json" in summary.err
    assert "private-marker" not in summary.err + summary.out


def test_exhaustion_is_fatal(config: Path, capsys: pytest.CaptureFixture[str]) -> None:
    first = port(b"", OSError("lost"))
    factory = Mock(side_effect=[first] + [OSError("private-marker")] * 3)
    assert live_cli.run(LiveConfig.from_toml(config), open_serial=factory, wait=Mock()) == 1
    assert factory.call_count == 4
    first.close.assert_called_once()
    summary = capsys.readouterr()
    assert "serial_reconnect_exhausted" in summary.err and "private-marker" not in summary.err
    assert "Alerts written: 0" in summary.out


def test_interrupted_wait_is_clean(config: Path) -> None:
    device = port(b"", OSError("lost"))
    factory = Mock(return_value=device)
    assert live_cli.run(
        LiveConfig.from_toml(config), open_serial=factory, wait=Mock(side_effect=KeyboardInterrupt)
    ) == 0
    factory.assert_called_once()
    device.close.assert_called_once()


def test_incomplete_log_stops_before_serial(config: Path) -> None:
    settings = LiveConfig.from_toml(config)
    settings.output_path.parent.mkdir()
    settings.output_path.write_bytes(b"unfinished")
    factory = Mock()
    assert live_cli.run(settings, open_serial=factory) == 1
    factory.assert_not_called()
    assert settings.output_path.read_bytes() == b"unfinished"


@pytest.mark.parametrize("failure", [AlertOutputError("write failed"), KeyboardInterrupt()])
def test_publication_failure_closes_serial_without_retry(
    config: Path, monkeypatch: pytest.MonkeyPatch, failure: BaseException, capsys: pytest.CaptureFixture[str]
) -> None:
    write = Mock(side_effect=failure)
    monkeypatch.setattr(LiveAlertWriter, "write", write)
    device = port(WIRE, AssertionError("unexpected extra read"))
    factory = Mock(return_value=device)
    settings = LiveConfig.from_toml(config)
    assert live_cli.run(settings, open_serial=factory) == 1
    factory.assert_called_once()
    device.close.assert_called_once()
    write.assert_called_once()
    settings.output_path.unlink()
    assert "Alerts written: 0" in capsys.readouterr().out
