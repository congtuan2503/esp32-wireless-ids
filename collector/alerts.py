"""Build privacy-filtered security alerts and publish local JSONL output."""

import json
import logging
from collections.abc import Callable, Iterable
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

from collector.timestamps import format_utc_milliseconds, utc_now
from detection.burst import BurstDecision
from schemas import validator_for

_VALIDATOR = validator_for("security-alert")
_LOGGER = logging.getLogger(__name__)


class AlertOutputError(ValueError):
    """Report an alert validation or publication failure without record contents."""


def serialize_alert(decision: BurstDecision, *, clock: Callable[[], datetime] = utc_now) -> str:
    """Create one validated alert using the default privacy policy."""
    alert = {
        "project": "ESP32-WIDS",
        "schema_version": "1.0",
        "rule_id": decision.rule_id,
        "event_type": decision.event_type,
        "sensor_id": decision.sensor_id,
        "severity": decision.severity,
        "timestamp": format_utc_milliseconds(clock(), clock_name="Alert"),
        "evidence": {
            "frame_subtype": decision.frame_subtype,
            "event_count": decision.event_count,
            "threshold": decision.threshold,
            "window_ms": decision.window_ms,
            "bssid": None,
        },
    }
    if not _VALIDATOR.is_valid(alert):
        raise AlertOutputError("generated alert does not satisfy security-alert v1")
    return json.dumps(alert, allow_nan=False, separators=(",", ":"))


def write_alerts(
    destination: Path, decisions: Iterable[BurstDecision], *, clock: Callable[[], datetime] = utc_now
) -> int:
    """Stream alert lines to a temporary file and replace the prior snapshot on completion."""
    temporary_path: Path | None = None
    written = 0
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=destination.parent,
            prefix=".wids-alerts-", suffix=".tmp", delete=False,
        ) as stream:
            temporary_path = Path(stream.name)
            for decision in decisions:
                stream.write(serialize_alert(decision, clock=clock) + "\n")
                written += 1
        temporary_path.replace(destination)
        temporary_path = None
    except OSError:
        raise AlertOutputError("could not write or publish the alert output") from None
    finally:
        if temporary_path is not None:
            try:
                temporary_path.unlink(missing_ok=True)
            except OSError:
                _LOGGER.warning("Could not remove temporary alert output.")
    return written
