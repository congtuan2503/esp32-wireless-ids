"""Tests for alert mapping, validation, and JSONL publication."""

import json
from dataclasses import replace
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

import pytest

from collector.alerts import AlertOutputError, serialize_alert, write_alerts
from detection.burst import BurstDecision

DECISION = BurstDecision(
    rule_id="WIDS-MGMT-BURST",
    event_type="management_frame_burst",
    severity="medium",
    sensor_id="lab-sensor-01",
    frame_subtype="deauthentication",
    uptime_ms=2000,
    event_count=20,
    threshold=20,
    window_ms=10000,
)


def _clock() -> datetime:
    return datetime(2026, 12, 1, 9, 5, 0, 123456, tzinfo=timezone(timedelta(hours=7)))


def test_alert_maps_only_schema_fields_and_uses_creation_clock() -> None:
    payload = json.loads(serialize_alert(DECISION, clock=_clock))

    assert payload == {
        "project": "ESP32-WIDS",
        "schema_version": "1.0",
        "rule_id": "WIDS-MGMT-BURST",
        "event_type": "management_frame_burst",
        "severity": "medium",
        "sensor_id": "lab-sensor-01",
        "timestamp": "2026-12-01T02:05:00.123Z",
        "evidence": {
            "frame_subtype": "deauthentication",
            "event_count": 20,
            "threshold": 20,
            "window_ms": 10000,
            "bssid": None,
        },
    }


def test_alert_rejects_a_naive_creation_clock() -> None:
    def naive_clock() -> datetime:
        return datetime(2026, 12, 1, 2)

    with pytest.raises(ValueError, match="Alert clock must return a timezone-aware datetime"):
        serialize_alert(DECISION, clock=naive_clock)


def test_alert_validation_error_omits_the_invalid_payload() -> None:
    invalid = replace(DECISION, sensor_id="private marker")

    with pytest.raises(AlertOutputError, match="security-alert v1") as diagnostic:
        serialize_alert(invalid, clock=_clock)

    assert "private marker" not in str(diagnostic.value)


def test_writer_emits_one_utf8_line_per_alert(tmp_path: Path) -> None:
    destination = tmp_path / "logs" / "alerts.jsonl"
    decisions = [DECISION, replace(DECISION, event_count=25)]
    timestamps = iter([_clock(), datetime(2026, 12, 1, 2, 5, 0, 125000, tzinfo=UTC)])

    assert write_alerts(destination, decisions, clock=lambda: next(timestamps)) == 2

    lines = destination.read_bytes().split(b"\n")
    assert len(lines) == 3 and lines[-1] == b""
    assert all(b"\r" not in line for line in lines)
    alerts = [json.loads(line.decode("utf-8")) for line in lines[:-1]]
    assert [alert["evidence"]["event_count"] for alert in alerts] == [20, 25]
    assert [alert["timestamp"] for alert in alerts] == ["2026-12-01T02:05:00.123Z", "2026-12-01T02:05:00.125Z"]
    assert list(destination.parent.glob(".wids-alerts-*.tmp")) == []


def test_writer_does_not_publish_partial_output_after_validation_failure(tmp_path: Path) -> None:
    destination = tmp_path / "alerts.jsonl"
    destination.write_bytes(b"previous snapshot\n")

    with pytest.raises(AlertOutputError, match="security-alert v1"):
        write_alerts(destination, [DECISION, replace(DECISION, threshold=0)], clock=_clock)

    assert destination.read_bytes() == b"previous snapshot\n"
    assert list(tmp_path.glob(".wids-alerts-*.tmp")) == []
