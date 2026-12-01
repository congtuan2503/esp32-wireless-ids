"""Replay telemetry and recorded envelopes from JSONL."""

import argparse
import logging
import sys
import tomllib
from collections.abc import Callable, Generator, Iterator, Sequence
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from collector.alerts import write_alerts
from collector.parser import (
    ParseErrorCode,
    ReceivedEvent,
    TelemetryParseError,
    parse_received_event,
    parse_telemetry,
)
from collector.timestamps import format_utc_milliseconds, utc_now
from detection.burst import BurstDecision, ManagementFrameBurstDetector
from detection.config import BurstConfig

_REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
_LOGGER = logging.getLogger(__name__)
_INPUT_FORMATS = ("telemetry_jsonl", "received_event_jsonl")


@dataclass(frozen=True, slots=True)
class _AlertSettings:
    rule: BurstConfig
    output_path: Path


class ReplayLineError(ValueError):
    """Identify an invalid input line without including the record contents."""

    def __init__(self, line_number: int, code: ParseErrorCode) -> None:
        self.line_number = line_number
        self.code = code
        super().__init__(f"line {line_number} ({code})")


def _wrap_telemetry(telemetry: dict[str, object], timestamp: datetime) -> ReceivedEvent:
    return {
        "schema_version": "1.0",
        "received_at": format_utc_milliseconds(timestamp, clock_name="Replay"),
        "telemetry": telemetry,
    }


def iter_replay(
    path: Path,
    *,
    input_format: str = "telemetry_jsonl",
    clock: Callable[[], datetime] = utc_now,
    on_invalid_line: Callable[[ReplayLineError], None] | None = None,
) -> Generator[ReceivedEvent, None, None]:
    """Yield valid envelopes in file order and propagate file I/O errors.

    Report and skip invalid records using the callback or the module logger.
    """
    if input_format not in _INPUT_FORMATS:
        raise ValueError("replay.input_format must be telemetry_jsonl or received_event_jsonl")

    with path.open("rb") as source:
        for line_number, record in enumerate(source, start=1):
            try:
                if input_format == "received_event_jsonl":
                    event = parse_received_event(record)
                else:
                    event = _wrap_telemetry(parse_telemetry(record), clock())
            except TelemetryParseError as error:
                diagnostic = ReplayLineError(line_number, error.code)
                if on_invalid_line is None:
                    _LOGGER.warning("Replay skipped %s.", diagnostic)
                else:
                    on_invalid_line(diagnostic)
                continue
            yield event


def _configured_path(value: object, field: str) -> Path:
    if not isinstance(value, str) or not value.strip() or "\0" in value:
        raise ValueError(f"{field} must be a nonempty file path")
    path = Path(value)
    if path.anchor and not path.is_absolute():
        raise ValueError(f"{field} must be fully absolute or repository-relative")
    return _REPOSITORY_ROOT / path


def _require_distinct_output(destination: Path, sources: tuple[Path, ...]) -> None:
    message = "alerts.output_path must differ from the input and configuration files"
    try:
        resolved_destination = destination.resolve()
        for source in sources:
            if resolved_destination == source.resolve():
                raise ValueError(message)
            try:
                same_file = destination.samefile(source)
            except FileNotFoundError:
                continue
            if same_file:
                raise ValueError(message)
    except (OSError, RuntimeError):
        raise ValueError("could not compare alert output and input paths") from None


def _load_settings(config_path: Path) -> tuple[Path, str, _AlertSettings | None]:
    try:
        with config_path.open("rb") as source:
            config = tomllib.load(source)
    except OSError:
        raise ValueError("could not read the Replay configuration") from None
    except (tomllib.TOMLDecodeError, UnicodeDecodeError):
        raise ValueError("Replay configuration must be valid UTF-8 TOML") from None

    settings = config.get("replay")
    if not isinstance(settings, dict):
        raise ValueError("Replay configuration requires a [replay] table")
    input_format = settings.get("input_format")
    if not isinstance(input_format, str):
        raise ValueError("replay.input_format must be set to a supported format")
    if input_format not in _INPUT_FORMATS:
        raise ValueError("replay.input_format must be telemetry_jsonl or received_event_jsonl")
    input_path = _configured_path(settings.get("input_path"), "replay.input_path")
    if "detection_config_path" not in settings:
        return input_path, input_format, None

    rule_path = _configured_path(settings["detection_config_path"], "replay.detection_config_path")
    alert_settings = config.get("alerts")
    if not isinstance(alert_settings, dict):
        raise ValueError("Replay detection requires an [alerts] table")
    output_path = _configured_path(alert_settings.get("output_path"), "alerts.output_path")

    privacy = config.get("privacy", {})
    if not isinstance(privacy, dict):
        raise ValueError("privacy must be a table")
    for flag in ("persist_identifiers", "capture_payload"):
        if privacy.get(flag, False) is not False:
            raise ValueError(f"privacy.{flag} must be false for Replay alert output")

    _require_distinct_output(output_path, (input_path, config_path, rule_path))
    return input_path, input_format, _AlertSettings(BurstConfig.from_toml(rule_path), output_path)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Replay telemetry and optionally write local security alerts.")
    parser.add_argument("--config", type=Path, required=True, help="Path to the Replay TOML file")
    args = parser.parse_args(argv)

    rejected = 0
    accepted = 0
    alerts_written: int | None = None

    def report_invalid_line(error: ReplayLineError) -> None:
        nonlocal rejected
        rejected += 1
        print(f"Replay skipped {error}.", file=sys.stderr)

    try:
        input_path, input_format, alert_settings = _load_settings(args.config)
        with closing(iter_replay(input_path, input_format=input_format, on_invalid_line=report_invalid_line)) as events:
            if alert_settings is None:
                accepted = sum(1 for _ in events)
            else:
                detector = ManagementFrameBurstDetector(alert_settings.rule)

                def decisions() -> Iterator[BurstDecision]:
                    nonlocal accepted
                    try:
                        for event in events:
                            accepted += 1
                            decision = detector.observe(event)
                            if decision is not None:
                                yield decision
                    except OSError:
                        raise ValueError("could not open or read the input file") from None

                alerts_written = write_alerts(alert_settings.output_path, decisions())
    except OSError:
        print("Replay could not open or read the input file.", file=sys.stderr)
        return 1
    except ValueError as error:
        print(f"Replay failed: {error}.", file=sys.stderr)
        return 1

    print(f"Accepted records: {accepted}")
    if rejected:
        print(f"Rejected records: {rejected}")
    if alerts_written is not None:
        print(f"Alerts written: {alerts_written}")
    return 1 if rejected else 0


if __name__ == "__main__":
    raise SystemExit(main())
