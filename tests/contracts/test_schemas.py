"""Contract tests only: no production serial parser or detection engine."""

import copy
import json
import tomllib
from pathlib import Path
from typing import Any, cast

import pytest
from jsonschema import Draft202012Validator, ValidationError

from schemas import SchemaName, load_schema, validator_for

TESTS = Path(__file__).resolve().parents[1]
ROOT = TESTS.parent
FIXTURES = TESTS / "fixtures"
VALID_TELEMETRY = "telemetry/telemetry.valid.json"
VALID_ALERT = "alerts/alert.valid.json"


def fixture(name: str) -> Any:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def telemetry_validator() -> Draft202012Validator:
    return validator_for("telemetry")


@pytest.fixture(scope="module")
def alert_validator() -> Draft202012Validator:
    return validator_for("security-alert")


@pytest.mark.parametrize("name", ["telemetry", "security-alert", "received-event"])
def test_schema_is_valid_draft_2020_12(name: SchemaName) -> None:
    schema = load_schema(name)
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    Draft202012Validator.check_schema(schema)


@pytest.mark.parametrize("name,filename", [
    ("telemetry", VALID_TELEMETRY),
    ("security-alert", VALID_ALERT),
])
def test_valid_examples(name: SchemaName, filename: str) -> None:
    validator_for(name).validate(fixture(filename))


@pytest.mark.parametrize("name,filename", [
    ("telemetry", "telemetry/telemetry.invalid.json"),
    ("security-alert", "alerts/alert.invalid.json"),
])
def test_invalid_examples(name: SchemaName, filename: str) -> None:
    with pytest.raises(ValidationError):
        validator_for(name).validate(fixture(filename))


@pytest.mark.parametrize("name,filename", [
    ("telemetry", VALID_TELEMETRY),
    ("security-alert", VALID_ALERT),
])
def test_every_contract_field_is_required(name: SchemaName, filename: str) -> None:
    original = fixture(filename)
    validator = validator_for(name)
    for key in original:
        event = copy.deepcopy(original)
        del event[key]
        with pytest.raises(ValidationError, match="required property"):
            validator.validate(event)


@pytest.mark.parametrize("name,filename", [
    ("telemetry", VALID_TELEMETRY),
    ("security-alert", VALID_ALERT),
])
@pytest.mark.parametrize("field", ["payload", "credentials", "raw_frame", "unexpected"])
def test_unknown_fields_are_rejected(name: SchemaName, filename: str, field: str) -> None:
    event = fixture(filename)
    event[field] = "synthetic forbidden extension"
    with pytest.raises(ValidationError):
        validator_for(name).validate(event)


@pytest.mark.parametrize("field,value", [
    ("schema_version", 1), ("schema_version", "2.0"), ("schema_version", None),
    ("sensor_id", ""), ("sensor_id", "a" * 65), ("sensor_id", "lab/sensor"),
    ("sensor_id", 123), ("sensor_id", "lab sensor"), ("sensor_id", "lab\n"),
    ("uptime_ms", -1), ("uptime_ms", 9007199254740992),
    ("uptime_ms", "1200"), ("uptime_ms", True), ("uptime_ms", 1.5),
    ("channel", 0), ("channel", 15), ("channel", "6"), ("channel", True),
    ("channel", 6.5), ("rssi", -128), ("rssi", 1), ("rssi", "-47"),
    ("rssi", False), ("rssi", -47.5), ("frame_subtype", "data"),
    ("frame_subtype", 12), ("frame_subtype", None),
    ("src_mac", None), ("src_mac", "02:00:00:00:00:0A"),
    ("dst_mac", "020000000001"), ("bssid", "invalid"),
])
def test_invalid_telemetry_fields(
    telemetry_validator: Draft202012Validator, field: str, value: Any
) -> None:
    event = fixture(VALID_TELEMETRY)
    event[field] = value
    with pytest.raises(ValidationError):
        telemetry_validator.validate(event)


@pytest.mark.parametrize("field,value", [
    ("uptime_ms", 0), ("uptime_ms", 9007199254740991),
    ("channel", 1), ("channel", 14), ("rssi", -127), ("rssi", 0),
    ("bssid", None), ("sensor_id", "a"), ("sensor_id", "a" * 64),
    ("sensor_id", "LAB_01-test"),
])
def test_valid_telemetry_boundaries(
    telemetry_validator: Draft202012Validator, field: str, value: Any
) -> None:
    event = fixture(VALID_TELEMETRY)
    event[field] = value
    telemetry_validator.validate(event)


@pytest.mark.parametrize("field", ["src_mac", "dst_mac", "bssid"])
@pytest.mark.parametrize("value", ["", "02:00:00:00:00", "02:00:00:00:00:gg", "02:00:00:00:00:01\n", 12, []])
def test_mac_validation(
    telemetry_validator: Draft202012Validator, field: str, value: Any
) -> None:
    event = fixture(VALID_TELEMETRY)
    event[field] = value
    with pytest.raises(ValidationError):
        telemetry_validator.validate(event)


@pytest.mark.parametrize("subtype", load_schema("telemetry")["properties"]["frame_subtype"]["enum"])
def test_all_supported_management_subtypes(
    telemetry_validator: Draft202012Validator, subtype: str
) -> None:
    event = fixture(VALID_TELEMETRY)
    event["frame_subtype"] = subtype
    telemetry_validator.validate(event)


@pytest.mark.parametrize("field,value", [
    ("project", "other-project"), ("schema_version", "2.0"),
    ("schema_version", 1), ("rule_id", ""), ("rule_id", "bad rule"),
    ("rule_id", "WIDS-MGMT-BURST\n"), ("rule_id", "WIDS-" + "A" * 49),
    ("event_type", "confirmed_compromise"), ("sensor_id", ""), ("sensor_id", "lab\n"),
    ("severity", "urgent"), ("severity", 5), ("evidence", {}),
    ("evidence", "unstructured"), ("timestamp", 1200),
])
def test_invalid_alert_fields(
    alert_validator: Draft202012Validator, field: str, value: Any
) -> None:
    alert = fixture(VALID_ALERT)
    alert[field] = value
    with pytest.raises(ValidationError):
        alert_validator.validate(alert)


@pytest.mark.parametrize("severity", ["low", "medium", "high", "critical"])
def test_known_severities(alert_validator: Draft202012Validator, severity: str) -> None:
    alert = fixture(VALID_ALERT)
    alert["severity"] = severity
    alert_validator.validate(alert)


@pytest.mark.parametrize("field,value", [
    ("event_count", 0), ("event_count", "25"), ("event_count", True),
    ("threshold", 0), ("threshold", False), ("window_ms", 0),
    ("window_ms", -1), ("window_ms", 1.2),
    ("frame_subtype", "beacon"), ("bssid", "bad"),
    ("payload", "synthetic forbidden extension"),
])
def test_evidence_is_bounded_metadata(
    alert_validator: Draft202012Validator, field: str, value: Any
) -> None:
    alert = fixture(VALID_ALERT)
    alert["evidence"][field] = value
    with pytest.raises(ValidationError):
        alert_validator.validate(alert)


def test_all_evidence_fields_are_required(alert_validator: Draft202012Validator) -> None:
    original = fixture(VALID_ALERT)
    for key in original["evidence"]:
        alert = copy.deepcopy(original)
        del alert["evidence"][key]
        with pytest.raises(ValidationError):
            alert_validator.validate(alert)


@pytest.mark.parametrize("timestamp", [
    "2026-10-27T02:00:00.000", "2026-10-27T09:00:00.000+07:00",
    "2026-10-27T02:00:00.000+00:00", "2026-10-27T02:00:00Z",
    "2026-10-27T02:00:00.000000Z", "not-a-date",
    "2026-02-30T02:00:00.000Z", "2026-13-27T02:00:00.000Z",
    "2026-10-27T25:00:00.000Z", "2026-10-27T02:00:00.000Z\n",
])
@pytest.mark.parametrize("name", ["security-alert", "received-event"])
def test_utc_timestamp_requires_shape_and_real_calendar(name: SchemaName, timestamp: str) -> None:
    if name == "security-alert":
        event = fixture(VALID_ALERT)
        event["timestamp"] = timestamp
    else:
        event = {"schema_version": "1.0", "received_at": timestamp, "telemetry": fixture(VALID_TELEMETRY)}
    with pytest.raises(ValidationError):
        validator_for(name).validate(event)


@pytest.mark.parametrize("name,filename", [
    ("telemetry", "telemetry/telemetry.valid.jsonl"),
    ("received-event", "envelopes/received-event.valid.jsonl"),
])
def test_jsonl_examples(name: SchemaName, filename: str) -> None:
    validator = validator_for(name)
    lines = (FIXTURES / filename).read_text(encoding="utf-8").splitlines()
    assert lines
    for line in lines:
        validator.validate(json.loads(line))


def test_received_event_requires_host_envelope_and_valid_nested_telemetry() -> None:
    validator = validator_for("received-event")
    original = fixture("envelopes/received-event.valid.jsonl")
    for key in original:
        event = copy.deepcopy(original)
        del event[key]
        with pytest.raises(ValidationError):
            validator.validate(event)
    event = copy.deepcopy(original)
    event["telemetry"]["channel"] = 99
    with pytest.raises(ValidationError):
        validator.validate(event)
    event = copy.deepcopy(original)
    event["payload"] = "synthetic forbidden extension"
    with pytest.raises(ValidationError):
        validator.validate(event)


def test_firmware_does_not_supply_a_reception_timestamp(
    telemetry_validator: Draft202012Validator,
) -> None:
    event = fixture(VALID_TELEMETRY)
    event["received_at"] = "2026-10-27T02:00:00.000Z"
    with pytest.raises(ValidationError):
        telemetry_validator.validate(event)


def test_serial_fixture_contains_valid_embedded_json_only() -> None:
    lines = (FIXTURES / "serial/serial.valid.txt").read_text(encoding="utf-8").splitlines()
    assert any(not line.startswith("WIDS:") for line in lines)
    records = [line.removeprefix("WIDS:") for line in lines if line.startswith("WIDS:")]
    assert len(records) == 1
    validator_for("telemetry").validate(json.loads(records[0]))
    with pytest.raises(json.JSONDecodeError):
        json.loads("WIDS:" + records[0])


@pytest.mark.parametrize("name", ["telemetry", "security-alert", "received-event"])
@pytest.mark.parametrize("value", [None, [], "event", 1, True])
def test_contract_requires_an_object(name: SchemaName, value: Any) -> None:
    with pytest.raises(ValidationError):
        validator_for(name).validate(value)


def test_unknown_schema_name_is_rejected() -> None:
    with pytest.raises(ValueError, match="Unknown bundled schema"):
        validator_for(cast(SchemaName, "../../outside"))


@pytest.mark.parametrize("filename", ["live.example.toml", "replay.example.toml", "detection.example.toml"])
def test_config_templates_are_valid_toml(filename: str) -> None:
    with (ROOT / "configs" / filename).open("rb") as handle:
        config = tomllib.load(handle)
    assert config
    if "privacy" in config:
        assert config["privacy"]["capture_payload"] is False
        assert config["privacy"]["persist_identifiers"] is False


def test_replay_config_template_references_existing_fixture() -> None:
    with (ROOT / "configs" / "replay.example.toml").open("rb") as handle:
        config = tomllib.load(handle)
    assert (ROOT / config["replay"]["input_path"]).is_file()
