"""Tests for the shared telemetry parser's public interface."""

import json
import traceback
from pathlib import Path

import pytest

from collector.parser import ParseErrorCode, TelemetryParseError, parse_telemetry

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "telemetry"


@pytest.fixture
def valid_record() -> bytes:
    return (FIXTURES / "telemetry.valid.json").read_bytes()


def _with_raw_number(record: bytes, field: str, number: bytes) -> bytes:
    event = json.loads(record)
    del event[field]
    key = json.dumps(field).encode("utf-8")
    return json.dumps(event).encode("utf-8")[:-1] + b", " + key + b": " + number + b"}"


def test_parses_valid_utf8_telemetry(valid_record: bytes) -> None:
    assert parse_telemetry(b" \t" + valid_record + b"\r\n") == json.loads(valid_record)


@pytest.mark.parametrize(
    ("field", "number", "expected"),
    [("channel", b"6.0", 6), ("channel", b"6e0", 6), ("uptime_ms", b"9007199254740991.0", 9007199254740991)],
)
def test_accepts_integer_valued_numbers(
    valid_record: bytes, field: str, number: bytes, expected: int
) -> None:
    event = parse_telemetry(_with_raw_number(valid_record, field, number))
    assert type(event[field]) is int
    assert event[field] == expected


@pytest.mark.parametrize("number", [b"6.5", b"6.0000000000000001", b"1e400"])
def test_rejects_fractional_or_out_of_range_channel(valid_record: bytes, number: bytes) -> None:
    with pytest.raises(TelemetryParseError, match="^schema_invalid$"):
        parse_telemetry(_with_raw_number(valid_record, "channel", number))


def test_accepts_explicit_null_bssid(valid_record: bytes) -> None:
    event = json.loads(valid_record)
    event["bssid"] = None
    assert parse_telemetry(json.dumps(event).encode("utf-8"))["bssid"] is None


@pytest.mark.parametrize(
    ("record", "expected"),
    [
        (b'{"sensor_id":"\xff"}', "invalid_utf8"),
        (b"", "invalid_json"),
        (b" \t\r\n", "invalid_json"),
        (b'{"channel":6', "invalid_json"),
        (b'{"channel":}', "invalid_json"),
        (b"{} {}", "invalid_json"),
        (b"{} trailing", "invalid_json"),
        (b"WIDS:{}", "invalid_json"),
        (b'{"channel":6,"channel":11}', "duplicate_key"),
        (b'{"nested":{"channel":6,"ch\\u0061nnel":11}}', "duplicate_key"),
        (b'{"rssi":NaN}', "non_finite_number"),
        (b'{"rssi":Infinity}', "non_finite_number"),
        (b'{"rssi":-Infinity}', "non_finite_number"),
        (b"[]", "schema_invalid"),
        (b"null", "schema_invalid"),
        (b'"hello"', "schema_invalid"),
    ],
)
def test_reports_safe_parse_error(record: bytes, expected: ParseErrorCode) -> None:
    with pytest.raises(TelemetryParseError) as caught:
        parse_telemetry(record)
    assert caught.value.code == expected
    assert str(caught.value) == expected


@pytest.mark.parametrize(
    "updates",
    [
        {"schema_version": "2.0"},
        {"channel": "6"},
        {"channel": True},
        {"payload": "synthetic extension"},
        {"received_at": "2026-11-29T00:00:00.000Z"},
    ],
)
def test_rejects_schema_violations(valid_record: bytes, updates: dict[str, object]) -> None:
    event = json.loads(valid_record)
    event.update(updates)
    with pytest.raises(TelemetryParseError, match="^schema_invalid$"):
        parse_telemetry(json.dumps(event).encode("utf-8"))


def test_rejects_missing_field(valid_record: bytes) -> None:
    event = json.loads(valid_record)
    del event["channel"]
    with pytest.raises(TelemetryParseError, match="^schema_invalid$"):
        parse_telemetry(json.dumps(event).encode("utf-8"))


def test_rejects_invalid_fixture() -> None:
    with pytest.raises(TelemetryParseError, match="^schema_invalid$"):
        parse_telemetry((FIXTURES / "telemetry.invalid.json").read_bytes())


@pytest.mark.parametrize(
    "record",
    [b'{"secret-fixture-marker":"\xff"}', b'{"secret-fixture-marker":', b'{"secret-fixture-marker":true}'],
)
def test_error_and_logs_do_not_include_record(
    record: bytes,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(TelemetryParseError) as caught:
        parse_telemetry(record)
    assert caught.value.__context__ is None
    assert "secret-fixture-marker" not in "".join(traceback.format_exception(caught.value))
    assert not caplog.records
    assert capsys.readouterr() == ("", "")
