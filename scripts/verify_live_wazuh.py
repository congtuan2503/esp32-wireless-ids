"""Feed one synthetic Serial session to the real Live runner. No SIEM client."""

import argparse
import json
from collections.abc import Sequence
from pathlib import Path
from time import sleep

from collector import live_cli
from collector.live_config import LiveConfig
from collector.parser import parse_telemetry
from detection.config import BurstConfig
from schemas import validator_for

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures/telemetry"


def inspect_delta(path: Path, before: bytes, positive: bool) -> dict[str, object]:
    current = path.read_bytes()
    if not current.startswith(before):
        raise ValueError("prior bytes changed")
    added = current[len(before):]
    result: dict[str, object] = {
        "baseline_bytes": len(before), "baseline_lines": before.count(b"\n"),
        "added_lines": added.count(b"\n"),
    }
    if not positive:
        if added:
            raise ValueError("unexpected output")
        return result
    if added.count(b"\n") != 1 or not added.endswith(b"\n"):
        raise ValueError("expected one line")
    alert = json.loads(added.decode("utf-8"))
    if not validator_for("security-alert").is_valid(alert) or any((
        alert["rule_id"] != "WIDS-MGMT-BURST",
        alert["sensor_id"] != "lab-sensor-01",
        alert["severity"] != "medium",
        alert["event_type"] != "management_frame_burst",
        alert["evidence"] != dict(frame_subtype="deauthentication", bssid=None,
                                  threshold=20, event_count=20, window_ms=10000),
    )):
        raise ValueError("unexpected alert")
    result.update(source_utc=alert["timestamp"], sensor_id=alert["sensor_id"],
                  rule_id=alert["rule_id"], evidence=alert["evidence"])
    return result


class FixtureSerial:
    """Inspect publication on the read following the final complete wire record."""

    def __init__(self, wire: bytes, path: Path, positive: bool, timeout: int) -> None:
        self.pending = wire
        self.path = path
        self.before = path.read_bytes()
        self.positive = positive
        self.timeout = timeout
        self.closed = False
        self.snapshot: dict[str, object] | None = None

    @property
    def in_waiting(self) -> int:
        return len(self.pending)

    def read(self, size: int) -> bytes:
        if self.pending:
            chunk, self.pending = self.pending[:size], self.pending[size:]
            return chunk
        self.snapshot = inspect_delta(self.path, self.before, self.positive)
        print(json.dumps({"stage": "local_visible", **self.snapshot}), flush=True)
        if self.positive:
            print("Live open for correlation. Ctrl+C to finish.", flush=True)
            sleep(self.timeout)
            print("Observation window elapsed.", flush=True)
        raise KeyboardInterrupt

    def close(self) -> None:
        self.closed = True


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--scenario", choices=("benign", "positive"), required=True)
    parser.add_argument("--timeout", type=int, default=300, help="Positive hold time in seconds")
    args = parser.parse_args(argv)
    if not 1 <= args.timeout <= 1800:
        parser.error("timeout must be between 1 and 1800 seconds")
    positive = args.scenario == "positive"
    try:
        config = LiveConfig.from_toml(args.config)
        if config.rule != BurstConfig.from_toml(ROOT / "configs/detection.example.toml"):
            raise ValueError("use the sample rule")
        fixture = FIXTURES / f"management-burst.{args.scenario}.jsonl"
        records = fixture.read_bytes().splitlines()
        if len(records) != (20 if positive else 19):
            raise ValueError("unexpected fixture size")
        for record in records:
            parse_telemetry(record)
        wire = b"".join(b"WIDS:" + record + b"\n" for record in records)
        if any(len(record) > config.serial.max_line_bytes for record in wire.splitlines()):
            raise ValueError("record exceeds Live line limit")
        serial = FixtureSerial(wire, config.output_path, positive, args.timeout)

        def connect(port: str, baudrate: int, timeout: float) -> FixtureSerial:
            if serial.closed:
                raise ValueError("no second session")
            return serial

        status = live_cli.run(config, open_serial=connect)
        if status or not serial.closed or serial.snapshot is None:
            return 1
        if inspect_delta(serial.path, serial.before, positive) != serial.snapshot:
            raise ValueError("log changed during observation")
    except (OSError, ValueError):
        print("Local verification failed. Check config, fixture and log before retrying.")
        return 1
    print("Local verification passed. Verify Manager and Dashboard separately.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
