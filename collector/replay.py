"""Replay telemetry and recorded envelopes from JSONL."""

import argparse
import logging
import sys
import tomllib
from collections.abc import Callable, Iterator, Sequence
from datetime import UTC, datetime
from pathlib import Path

from collector.parser import (
    ParseErrorCode,
    ReceivedEvent,
    TelemetryParseError,
    parse_received_event,
    parse_telemetry,
)

_REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
_LOGGER = logging.getLogger(__name__)


class ReplayLineError(ValueError):
    """Identify an invalid input line without including the record contents."""

    def __init__(self, line_number: int, code: ParseErrorCode) -> None:
        self.line_number = line_number
        self.code = code
        super().__init__(f"line {line_number} ({code})")


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _wrap_telemetry(telemetry: dict[str, object], timestamp: datetime) -> ReceivedEvent:
    if timestamp.utcoffset() is None:
        raise ValueError("Replay clock must return a timezone-aware datetime")
    received_at = timestamp.astimezone(UTC).isoformat(timespec="milliseconds")
    return {
        "schema_version": "1.0",
        "received_at": received_at.removesuffix("+00:00") + "Z",
        "telemetry": telemetry,
    }


def iter_replay(
    path: Path,
    *,
    input_format: str = "telemetry_jsonl",
    clock: Callable[[], datetime] = _utc_now,
    on_invalid_line: Callable[[ReplayLineError], None] | None = None,
) -> Iterator[ReceivedEvent]:
    """Yield valid envelopes in file order and propagate file I/O errors.

    Report and skip invalid records using the callback or the module logger.
    """
    if input_format not in ("telemetry_jsonl", "received_event_jsonl"):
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


def _load_input(config_path: Path) -> tuple[Path, str]:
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

    value = settings.get("input_path")
    if not isinstance(value, str) or not value.strip() or "\0" in value:
        raise ValueError("replay.input_path must be a nonempty file path")
    path = Path(value)
    if path.anchor and not path.is_absolute():
        raise ValueError("replay.input_path must be fully absolute or repository-relative")
    return _REPOSITORY_ROOT / path, input_format


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Replay telemetry or recorded envelopes offline.")
    parser.add_argument("--config", type=Path, required=True, help="Path to the Replay TOML file")
    args = parser.parse_args(argv)

    rejected = 0

    def report_invalid_line(error: ReplayLineError) -> None:
        nonlocal rejected
        rejected += 1
        print(f"Replay skipped {error}.", file=sys.stderr)

    try:
        input_path, input_format = _load_input(args.config)
        events = iter_replay(input_path, input_format=input_format, on_invalid_line=report_invalid_line)
        accepted = sum(1 for _ in events)
    except OSError:
        print("Replay could not open or read the input file.", file=sys.stderr)
        return 1
    except ValueError as error:
        print(f"Replay failed: {error}.", file=sys.stderr)
        return 1

    print(f"Accepted records: {accepted}")
    if rejected:
        print(f"Rejected records: {rejected}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
