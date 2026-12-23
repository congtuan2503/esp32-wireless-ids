"""Offline validation of combined Live settings and path collisions."""

import os
from pathlib import Path

import pytest

from collector import live_config
from collector.live import LiveConfigError, LiveSettings
from collector.live_config import LiveConfig

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = (ROOT / "configs/live.example.toml").read_text(encoding="utf-8")
VALID = TEMPLATE.replace('"CHANGE_ME"', '"COM97"')


@pytest.fixture
def config(tmp_path: Path) -> Path:
    path = tmp_path / "live.toml"
    path.write_text(VALID, encoding="utf-8")
    return path


def test_paths_and_existing_adapter_agree_from_other_directory(
    config: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(config.parent)
    result = LiveConfig.from_toml(Path(config.name))
    assert result.serial == LiveSettings.from_toml(config)
    assert result.rule.rule_id == "WIDS-MGMT-BURST"
    assert result.output_path == ROOT / "logs/security-alerts.jsonl"


@pytest.mark.parametrize(("original", "replacement", "reason"), [
    ('"COM97"', '"CHANGE_ME"', "port"),
    ('"live"', '"replay"', "mode"),
    ("max_line_bytes = 4096", "max_line_bytes = 0", "max_line_bytes"),
    ("[privacy]", "[unrelated]", "privacy"),
    ("persist_identifiers = false", "persist_identifiers = true", "persist_identifiers"),
    ("persist_identifiers = false", "", "persist_identifiers"),
    ("capture_payload = false", 'capture_payload = "false"', "capture_payload"),
    ("capture_payload = false", "capture_payload = 0", "capture_payload"),
    ("[alerts]", "[unrelated]", "alerts"),
    ("[alerts]", "[alerts]\nprotected_paths = 1", "protected_paths"),
    ("configs/detection.example.toml", "missing-private.toml", "detection_config_path"),
    ("detection_config_path =", "wrong_key =", "detection_config_path"),
    ("logs/security-alerts.jsonl", "", "output_path"),
    ("logs/security-alerts.jsonl", "C:private.jsonl", "output_path"),
    ("logs/security-alerts.jsonl", "//example.invalid/share/private", "output_path"),
    ("logs/security-alerts.jsonl", "configs", "output_path"),
    ("logs/security-alerts.jsonl", "README.md/alerts.jsonl", "output_path"),
    ("logs/security-alerts.jsonl", "tests/fixtures/telemetry/management-burst.positive.jsonl", "output_path"),
    ("logs/security-alerts.jsonl", "configs/detection.example.toml", "output_path"),
    ("logs/security-alerts.jsonl", "data/events.jsonl", "output_path"),
    ("logs/security-alerts.jsonl", "logs/../logs/replayed-security-alerts.jsonl", "output_path"),
    ("logs/security-alerts.jsonl", "tests/fixtures/telemetry/telemetry.valid.jsonl", "output_path"),
])
def test_invalid_settings(config: Path, original: str, replacement: str, reason: str) -> None:
    assert original in VALID
    config.write_text(VALID.replace(original, replacement), encoding="utf-8")
    with pytest.raises(LiveConfigError, match=reason) as error:
        LiveConfig.from_toml(config)
    assert "private" not in str(error.value)


def test_rejects_aliases_and_local_snapshots(config: Path) -> None:
    output = config.with_name("live.jsonl")
    local = config.with_name("custom.jsonl")
    text = VALID.replace("logs/security-alerts.jsonl", output.as_posix())
    text = text.replace("[alerts]", f'[alerts]\nprotected_paths = ["{local.as_posix()}"]')
    config.write_text(text, encoding="utf-8")
    assert LiveConfig.from_toml(config).output_path == output
    local.touch()
    for source in (config, local):
        os.link(source, output)
        with pytest.raises(LiveConfigError, match="output_path"):
            LiveConfig.from_toml(config)
        output.unlink()


def test_detector_errors_do_not_echo_toml(config: Path) -> None:
    rule = config.with_name("rule.toml")
    rule.write_text('[management_frame_burst]\nseverity="private-marker"', encoding="utf-8")
    config.write_text(VALID.replace("configs/detection.example.toml", rule.as_posix()), encoding="utf-8")
    with pytest.raises(LiveConfigError, match="detection_config_path") as error:
        LiveConfig.from_toml(config)
    assert "private-marker" not in str(error.value)


def test_comparison_errors_fail_closed(config: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def denied(path: Path) -> None:
        raise PermissionError("private-marker")

    monkeypatch.setattr(live_config, "_stat", denied)
    with pytest.raises(LiveConfigError, match="verify alerts.output_path") as error:
        LiveConfig.from_toml(config)
    assert "private-marker" not in str(error.value)
