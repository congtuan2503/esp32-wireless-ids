"""Read and validate a Live runner configuration without opening Serial or a log."""

import os
import stat
import tomllib
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath

from collector.live import LiveConfigError, LiveSettings
from detection.config import BurstConfig

_ROOT = Path(__file__).resolve().parents[1]


def _local_path(value: object, field: str) -> Path:
    if not isinstance(value, str) or not value.strip() or "\0" in value:
        raise LiveConfigError(f"{field} requires a nonempty local path")
    path = Path(value)
    windows = PureWindowsPath(value)
    if (
        windows.drive.startswith("\\")
        or (windows.anchor and not path.is_absolute())
        or value.startswith("//")
        or ":" in value[len(windows.drive):]
        or (os.name == "nt" and any(part.endswith((" ", ".")) and part != ".." for part in path.parts))
    ):
        raise LiveConfigError(f"{field} must be fully local or repository-relative")
    return _ROOT / path


def _stat(path: Path) -> os.stat_result | None:
    try:
        return path.stat()
    except FileNotFoundError:
        return None


def _check_destination(destination: Path, protected: list[Path]) -> None:
    """Detect normalized aliases and existing hard links without creating files."""
    try:
        resolved = destination.resolve()
        if resolved.is_relative_to((_ROOT / "tests/fixtures").resolve()):
            raise LiveConfigError("alerts.output_path conflicts with test fixtures")
        for parent in destination.parents:
            parent_info = _stat(parent)
            if parent_info is not None:
                if not stat.S_ISDIR(parent_info.st_mode):
                    raise LiveConfigError("alerts.output_path has a non-directory parent")
                break
        info = _stat(destination)
        if info is not None and not stat.S_ISREG(info.st_mode):
            raise LiveConfigError("alerts.output_path must name a regular file")
        # Also compare existing hard links outside the fixtures directory.
        fixtures = _ROOT / "tests/fixtures"
        if info is not None and _stat(fixtures) is not None:
            for group in fixtures.iterdir():
                if group.is_dir():
                    protected.extend(p for p in group.iterdir() if p.suffix.lower() == ".jsonl")
        for source in protected:
            if resolved == source.resolve():
                raise LiveConfigError("alerts.output_path conflicts with a protected path")
            if info is not None:
                other = _stat(source)
                if other is not None and os.path.samestat(info, other):
                    raise LiveConfigError("alerts.output_path aliases a protected file")
    except (OSError, RuntimeError):
        raise LiveConfigError("could not verify alerts.output_path") from None


@dataclass(frozen=True, slots=True)
class LiveConfig:
    serial: LiveSettings
    rule: BurstConfig
    output_path: Path

    @classmethod
    def from_toml(cls, path: Path) -> "LiveConfig":
        try:
            with path.open("rb") as source:
                config = tomllib.load(source)
        except (OSError, ValueError, RecursionError):
            raise LiveConfigError("could not read the Live TOML configuration") from None

        serial = LiveSettings.from_mapping(config)
        collector = config["collector"]
        if collector.get("mode") != "live":
            raise LiveConfigError("collector.mode must be live")
        privacy = config.get("privacy")
        for key in ("persist_identifiers", "capture_payload"):
            if not isinstance(privacy, dict) or privacy.get(key) is not False:
                raise LiveConfigError(f"privacy.{key} must be false")
        alerts = config.get("alerts")
        if not isinstance(alerts, dict):
            raise LiveConfigError("missing alerts table")
        destination = _local_path(alerts.get("output_path"), "alerts.output_path")
        rule_path = _local_path(collector.get("detection_config_path"), "collector.detection_config_path")
        try:
            rule = BurstConfig.from_toml(rule_path)
        except (ValueError, RecursionError):
            raise LiveConfigError("could not load a valid collector.detection_config_path") from None

        # Protect the stock Replay paths and any explicitly declared local paths.
        protected = [path, rule_path, _ROOT / "logs/replayed-security-alerts.jsonl"]
        if "output_path" in collector:
            protected.append(_local_path(collector["output_path"], "collector.output_path"))
        extra = alerts.get("protected_paths", [])
        if not isinstance(extra, list):
            raise LiveConfigError("alerts.protected_paths must be an array of local paths")
        for value in extra:
            protected.append(_local_path(value, "alerts.protected_paths"))
        _check_destination(destination, protected)
        return cls(serial, rule, destination)
