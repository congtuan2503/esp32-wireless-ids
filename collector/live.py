"""Read Live serial telemetry and evaluate burst decisions across connections."""

import logging
import tomllib
from collections.abc import Callable, Generator, Iterator
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime
from math import inf
from pathlib import Path
from time import sleep
from typing import Literal, Protocol

from collector.parser import ParseErrorCode, ReceivedEvent, TelemetryParseError, parse_telemetry
from collector.timestamps import format_utc_milliseconds, utc_now
from detection.burst import BurstDecision, ManagementFrameBurstDetector
from detection.config import BurstConfig

_LOGGER = logging.getLogger(__name__)
_PREFIX = b"WIDS:"
_LF = ord("\n")
_CR = ord("\r")
_READ_CHUNK_BYTES = 1024
_DEFAULT_RECONNECT_ATTEMPTS = 3
_DEFAULT_RECONNECT_DELAY_SECONDS = 1.0

LiveRejectionCode = ParseErrorCode | Literal["line_too_long"]


class LiveConfigError(ValueError):
    """Report a Live configuration error without including input values."""


class LiveSerialError(OSError):
    """Report a serial failure using a safe reason code."""

    def __init__(
        self,
        code: Literal[
            "pyserial_unavailable", "serial_open_failed", "serial_read_failed", "serial_reconnect_exhausted"
        ],
    ) -> None:
        self.code = code
        super().__init__(code)


@dataclass(frozen=True, slots=True)
class LiveSettings:
    """Settings for Live serial input and reconnect behavior."""

    port: str
    baudrate: int
    timeout_seconds: float
    max_line_bytes: int
    reconnect_attempts: int = _DEFAULT_RECONNECT_ATTEMPTS
    reconnect_delay_seconds: float = _DEFAULT_RECONNECT_DELAY_SECONDS

    def __post_init__(self) -> None:
        if not isinstance(self.port, str) or self.port.strip() in ("", "CHANGE_ME") or "\0" in self.port:
            raise LiveConfigError("serial.port must name a configured serial port")
        if type(self.baudrate) is not int or self.baudrate <= 0:
            raise LiveConfigError("serial.baudrate must be a positive integer")
        if type(self.timeout_seconds) not in (int, float) or not 0 < self.timeout_seconds < inf:
            raise LiveConfigError("serial.timeout_seconds must be a positive finite number")
        if type(self.max_line_bytes) is not int or self.max_line_bytes <= 0:
            raise LiveConfigError("collector.max_line_bytes must be a positive integer")
        if type(self.reconnect_attempts) is not int or self.reconnect_attempts < 0:
            raise LiveConfigError("serial.reconnect_attempts must be a nonnegative integer")
        delay = self.reconnect_delay_seconds
        if type(delay) not in (int, float) or not 0 <= delay < inf:
            raise LiveConfigError("serial.reconnect_delay_seconds must be a nonnegative finite number")

    @classmethod
    def from_toml(cls, path: Path) -> "LiveSettings":
        """Load and validate the adapter and reconnect settings."""
        try:
            with path.open("rb") as source:
                config = tomllib.load(source)
        except (OSError, ValueError):
            raise LiveConfigError("could not read the Live TOML configuration") from None

        return cls.from_mapping(config)

    @classmethod
    def from_mapping(cls, config: dict[str, object]) -> "LiveSettings":
        """Validate serial settings from an already parsed Live document."""
        serial_settings = config.get("serial")
        collector_settings = config.get("collector")
        if not isinstance(serial_settings, dict) or not isinstance(collector_settings, dict):
            raise LiveConfigError("Live configuration requires serial and collector tables")
        return cls(
            port=serial_settings.get("port"),
            baudrate=serial_settings.get("baudrate"),
            timeout_seconds=serial_settings.get("timeout_seconds"),
            max_line_bytes=collector_settings.get("max_line_bytes"),
            reconnect_attempts=serial_settings.get("reconnect_attempts", _DEFAULT_RECONNECT_ATTEMPTS),
            reconnect_delay_seconds=serial_settings.get(
                "reconnect_delay_seconds", _DEFAULT_RECONNECT_DELAY_SECONDS
            ),
        )


class _SerialPort(Protocol):
    @property
    def in_waiting(self) -> int: ...

    def read(self, size: int) -> bytes: ...

    def close(self) -> None: ...


def _open_serial(port: str, baudrate: int, timeout_seconds: float) -> _SerialPort:
    from serial import Serial

    return Serial(port=port, baudrate=baudrate, timeout=timeout_seconds)


def _log_rejection(code: LiveRejectionCode) -> None:
    _LOGGER.warning("Live skipped a serial record (%s).", code)


def _iter_payloads(
    source: _SerialPort, max_line_bytes: int, on_rejected: Callable[[LiveRejectionCode], None]
) -> Iterator[bytes]:
    line = bytearray()
    discarding = False
    while True:
        try:
            # With no queued bytes, wait for one byte instead of filling a chunk.
            size = max(1, min(source.in_waiting, _READ_CHUNK_BYTES))
            chunk = source.read(size)
        except OSError:
            raise LiveSerialError("serial_read_failed") from None

        for byte in chunk:
            if byte == _LF:
                if not discarding and line.startswith(_PREFIX):
                    if line.endswith(b"\r"):
                        line.pop()
                    yield bytes(line[len(_PREFIX):])
                line.clear()
                discarding = False
                continue
            if discarding:
                continue

            line.append(byte)
            # A final CR counts only if the next byte is not LF.
            line_bytes = len(line) - (byte == _CR)
            if line_bytes <= max_line_bytes:
                continue
            # Even a limit shorter than WIDS: must distinguish telemetry from debug output.
            if len(line) < len(_PREFIX) and _PREFIX.startswith(line):
                continue
            if line.startswith(_PREFIX):
                on_rejected("line_too_long")
            line.clear()
            discarding = True


def iter_live(
    settings: LiveSettings,
    *,
    clock: Callable[[], datetime] = utc_now,
    open_serial: Callable[[str, int, float], _SerialPort] = _open_serial,
    on_rejected: Callable[[LiveRejectionCode], None] = _log_rejection,
) -> Generator[ReceivedEvent, None, None]:
    """Yield valid events in receive order. Close the iterator when consumption ends."""
    try:
        source = open_serial(settings.port, settings.baudrate, settings.timeout_seconds)
    except ImportError:
        raise LiveSerialError("pyserial_unavailable") from None
    except (OSError, ValueError, OverflowError):
        raise LiveSerialError("serial_open_failed") from None

    try:
        for payload in _iter_payloads(source, settings.max_line_bytes, on_rejected):
            received = clock()
            try:
                telemetry = parse_telemetry(payload)
            except TelemetryParseError as error:
                on_rejected(error.code)
                continue
            yield {
                "schema_version": "1.0",
                "received_at": format_utc_milliseconds(received, clock_name="Live"),
                "telemetry": telemetry,
            }
    finally:
        try:
            source.close()
        except OSError:
            _LOGGER.error("Live could not close the serial port (serial_close_failed).")


def _connection_decisions(
    events: Generator[ReceivedEvent, None, None], rule: BurstConfig
) -> Generator[BurstDecision, None, None]:
    detector = ManagementFrameBurstDetector(rule)
    with closing(events):
        for event in events:
            decision = detector.observe(event)
            if decision is not None:
                yield decision


def iter_live_decisions(
    settings: LiveSettings,
    rule: BurstConfig,
    *,
    clock: Callable[[], datetime] = utc_now,
    open_serial: Callable[[str, int, float], _SerialPort] = _open_serial,
    on_rejected: Callable[[LiveRejectionCode], None] = _log_rejection,
    wait: Callable[[float], None] = sleep,
) -> Generator[BurstDecision, None, None]:
    """Yield burst decisions with a fresh detector for each serial connection."""
    remaining_attempts: int | None = None
    try:
        while True:
            if remaining_attempts is not None:
                wait(settings.reconnect_delay_seconds)
                remaining_attempts -= 1

            try:
                events = iter_live(settings, clock=clock, open_serial=open_serial, on_rejected=on_rejected)
                yield from _connection_decisions(events, rule)
            except LiveSerialError as error:
                if error.code == "serial_read_failed" and settings.reconnect_attempts:
                    # A read failure follows a successful open, so it starts a new retry budget.
                    remaining_attempts = settings.reconnect_attempts
                    _LOGGER.warning("Live serial connection lost (%s).", error.code)
                elif error.code == "serial_open_failed" and remaining_attempts is not None:
                    _LOGGER.warning("Live could not reopen the serial port (%s).", error.code)
                    if remaining_attempts == 0:
                        raise LiveSerialError("serial_reconnect_exhausted") from None
                else:
                    raise
            else:
                return
    except KeyboardInterrupt:
        return
