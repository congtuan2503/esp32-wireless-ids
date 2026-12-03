"""Validate the native sensor test program's stdout through the Live adapter."""

import argparse
import subprocess
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import Mock

from collector.live import LiveSerialError, LiveSettings, iter_live


def verify_wire(wire: bytes) -> None:
    if not wire.startswith(b"WIDS:") or not wire.endswith(b"\n") or wire.count(b"\n") != 1 or b"\r" in wire:
        raise ValueError("Expected exactly one LF-terminated firmware record")

    diagnostic = b"wids: queue_drops_total=1 format_drops=0 uart_failures=0\n"
    source = Mock(in_waiting=len(wire) + len(diagnostic))
    source.read.side_effect = [
        diagnostic + wire[:2],
        b"",
        wire[2:-1],
        wire[-1:] + diagnostic,
        OSError("End of simulated serial session"),
    ]
    on_rejected = Mock()
    clock = Mock(return_value=datetime(2026, 12, 3, 5, tzinfo=timezone.utc))
    settings = LiveSettings(port="SIMULATED", baudrate=115200, timeout_seconds=0.5, max_line_bytes=4096)
    with closing(iter_live(settings, clock=clock, open_serial=lambda *_: source, on_rejected=on_rejected)) as records:
        received = next(records)
        try:
            next(records)
        except LiveSerialError as error:
            assert error.code == "serial_read_failed"
        else:
            raise AssertionError("Expected exactly one telemetry event")

    assert received["telemetry"] == {
        "schema_version": "1.0",
        "sensor_id": "lab-sensor-01",
        "uptime_ms": 1200,
        "channel": 11,
        "rssi": -47,
        "frame_subtype": "deauthentication",
        "src_mac": "02:00:00:00:00:ab",
        "dst_mac": "ff:ff:ff:ff:ff:ff",
        "bssid": "02:00:00:00:00:01",
    }
    assert received["received_at"] == "2026-12-03T05:00:00.000Z"
    clock.assert_called_once_with()
    on_rejected.assert_not_called()
    source.close.assert_called_once()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("core_test", type=Path, help="Path to the compiled native C test program")
    core_test = parser.parse_args().core_test.resolve(strict=True)
    verify_wire(subprocess.check_output([str(core_test)]))
    print("PASS: Live adapter accepted one C telemetry record and ignored both diagnostic lines.")
