"""Foreground Live collector. Use --check-config for offline validation."""

import argparse
import sys
from collections.abc import Callable, Sequence
from contextlib import closing
from pathlib import Path
from typing import NoReturn
from time import sleep

from collector.alerts import AlertOutputError
from collector.live import (
    LiveConfigError, LiveRejectionCode, LiveSerialError, _open_serial, _SerialPort,
    iter_live_decisions,
)
from collector.live_config import LiveConfig
from collector.live_writer import LiveAlertWriter


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        # argparse may echo unknown arguments, including private paths.
        super().error("expected --config PATH and optional --check-config")


def run(
    config: LiveConfig,
    *,
    open_serial: Callable[[str, int, float], _SerialPort] = _open_serial,
    wait: Callable[[float], None] = sleep,
) -> int:
    """Consume the same Live stream for physical and simulated serial sources."""
    written = rejected = 0

    def reject(code: LiveRejectionCode) -> None:
        nonlocal rejected
        rejected += 1
        print(f"Live skipped a serial record ({code}).", file=sys.stderr)

    try:
        with LiveAlertWriter(config.output_path) as writer:
            decisions = iter_live_decisions(
                config.serial, config.rule, open_serial=open_serial, wait=wait, on_rejected=reject
            )
            with closing(decisions):
                for decision in decisions:
                    writer.write(decision)
                    written += 1
    except LiveSerialError as error:
        print(f"Live failed: {error.code}", file=sys.stderr)
        return 1
    except AlertOutputError as error:
        print(f"Live failed: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        # Normal read/wait interrupts are handled by iter_live_decisions.
        print("Live publication interrupted. Inspect the log before restarting.", file=sys.stderr)
        return 1
    except (OSError, ValueError, OverflowError):
        print("Live operation failed. Check serial settings and output.", file=sys.stderr)
        return 1
    finally:
        print(f"Alerts written: {written}")
        print(f"Rejected records: {rejected}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = _Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--config", required=True, type=Path, help="Live TOML file")
    parser.add_argument("--check-config", action="store_true", help="Validate only, without Serial or log I/O")
    args = parser.parse_args(argv)
    try:
        config = LiveConfig.from_toml(args.config)
    except LiveConfigError as error:
        print(f"Live configuration error: {error}", file=sys.stderr)
        return 2
    if not config.rule.enabled:
        print("Warning: detection is disabled. No alerts will be generated.", file=sys.stderr)
    if args.check_config:
        print("Live configuration valid.")
        return 0
    return run(config)


if __name__ == "__main__":
    raise SystemExit(main())
