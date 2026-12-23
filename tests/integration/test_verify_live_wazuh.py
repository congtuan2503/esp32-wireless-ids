"""Check the lab utility without accessing an Agent, physical port or SIEM."""

import json
from pathlib import Path

import pytest

from scripts import verify_live_wazuh as lab


@pytest.fixture
def config(tmp_path: Path) -> Path:
    path = tmp_path / "live.toml"
    log = tmp_path / "watched.jsonl"
    log.write_bytes(b'{"previous":true}\n')
    template = (lab.ROOT / "configs/live.example.toml").read_text(encoding="utf-8")
    path.write_text(template.replace("CHANGE_ME", "COM97").replace(
        "logs/security-alerts.jsonl", log.as_posix()), encoding="utf-8")
    return path


def test_benign(config: Path, capsys: pytest.CaptureFixture[str]) -> None:
    log = config.with_name("watched.jsonl")
    before = log.read_bytes()
    assert lab.main(["--config", str(config), "--scenario", "benign"]) == 0
    assert log.read_bytes() == before
    assert '"added_lines": 0' in capsys.readouterr().out


@pytest.mark.parametrize("stop", ["elapsed", "interrupt", "other_writer"])
def test_positive(config: Path, monkeypatch: pytest.MonkeyPatch,
                  capsys: pytest.CaptureFixture[str], stop: str) -> None:
    log = config.with_name("watched.jsonl")
    before = log.read_bytes()
    observed: list[str] = []

    def hold(seconds: int) -> None:
        assert seconds == 45
        data = log.read_bytes()
        assert data.startswith(before) and data.count(b"\n") == 2
        alert = json.loads(data[len(before):])
        assert alert["evidence"]["bssid"] is None
        observed.append(alert["timestamp"])
        if stop == "interrupt":
            raise KeyboardInterrupt
        if stop == "other_writer":
            with log.open("ab") as stream:
                stream.write(b"{}\n")

    monkeypatch.setattr(lab, "sleep", hold)
    result = lab.main(["--config", str(config), "--scenario", "positive", "--timeout", "45"])
    assert result == int(stop == "other_writer")
    output = capsys.readouterr().out
    assert len(observed) == 1 and observed[0] in output
    assert "02:00:" not in output and "previous" not in output


@pytest.mark.parametrize("tail", [None, b"private-incomplete"])
def test_requires_ready_file(config: Path, tail: bytes | None, capsys: pytest.CaptureFixture[str]) -> None:
    log = config.with_name("watched.jsonl")
    if tail is None:
        log.unlink()
    else:
        log.write_bytes(tail)
    assert lab.main(["--config", str(config), "--scenario", "positive"]) == 1
    assert (log.read_bytes() if log.exists() else None) == tail
    output = capsys.readouterr()
    assert "private-incomplete" not in output.out + output.err


def test_invalid_timeout(config: Path) -> None:
    with pytest.raises(SystemExit) as error:
        lab.main(["--config", str(config), "--scenario", "positive", "--timeout", "0"])
    assert error.value.code == 2


def test_replaced_prefix(config: Path) -> None:
    with pytest.raises(ValueError, match="prior bytes"):
        lab.inspect_delta(config.with_name("watched.jsonl"), b"other\n", False)
