"""Parse one bare telemetry or received-event v1 record."""

import json
from decimal import Decimal, InvalidOperation
from typing import Literal, Never, TypedDict, cast

from schemas import validator_for

ParseErrorCode = Literal[
    "invalid_utf8",
    "invalid_json",
    "duplicate_key",
    "non_finite_number",
    "schema_invalid",
]

_TELEMETRY_VALIDATOR = validator_for("telemetry")
_RECEIVED_EVENT_VALIDATOR = validator_for("received-event")
_MAX_SAFE_INTEGER = (1 << 53) - 1


class ReceivedEvent(TypedDict):
    schema_version: Literal["1.0"]
    received_at: str
    telemetry: dict[str, object]


class TelemetryParseError(ValueError):
    """Report a safe reason code for an invalid input record."""

    def __init__(self, code: ParseErrorCode) -> None:
        self.code = code
        super().__init__(code)


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    event: dict[str, object] = {}
    for key, value in pairs:
        if key in event:
            raise TelemetryParseError("duplicate_key")
        event[key] = value
    return event


def _reject_constant(_token: str) -> Never:
    raise TelemetryParseError("non_finite_number")


def _parse_decimal(token: str) -> int | Decimal:
    # Telemetry v1 requires integers. Preserve exact values so float rounding
    # cannot turn a fraction into an integer before schema validation.
    number = Decimal(token)
    if -_MAX_SAFE_INTEGER <= number <= _MAX_SAFE_INTEGER and number == number.to_integral_value():
        return int(number)
    return number


def _decode_json(record: bytes) -> object:
    code: ParseErrorCode
    try:
        text = record.decode("utf-8")
        return json.loads(
            text,
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
            parse_float=_parse_decimal,
        )
    except TelemetryParseError:
        raise
    except UnicodeDecodeError:
        code = "invalid_utf8"
    except (ValueError, InvalidOperation, RecursionError):
        code = "invalid_json"

    # Raise after the handler so decoder exceptions cannot carry raw input.
    raise TelemetryParseError(code)


def parse_telemetry(record: bytes) -> dict[str, object]:
    """Return a validated telemetry dict or raise ``TelemetryParseError``."""
    event = _decode_json(record)
    if not _TELEMETRY_VALIDATOR.is_valid(event):
        raise TelemetryParseError("schema_invalid")
    return cast(dict[str, object], event)


def parse_received_event(record: bytes) -> ReceivedEvent:
    """Validate a recorded envelope and preserve its reception timestamp."""
    event = _decode_json(record)
    if not _RECEIVED_EVENT_VALIDATOR.is_valid(event):
        raise TelemetryParseError("schema_invalid")
    return cast(ReceivedEvent, event)
