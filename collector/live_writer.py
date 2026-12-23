"""Append validated Live alerts to a local JSONL log owned by one writer."""

import logging
import os
from collections.abc import Callable
from datetime import datetime
from io import FileIO
from pathlib import Path
from types import TracebackType
from typing import Self

from collector.alerts import AlertOutputError, serialize_alert
from collector.timestamps import utc_now
from detection.burst import BurstDecision

_LOGGER = logging.getLogger(__name__)


class LiveAlertWriter:
    """Publish one alert at a time. The caller provides exclusive write access."""

    def __init__(self, destination: Path, *, clock: Callable[[], datetime] = utc_now) -> None:
        self._destination = destination
        self._clock = clock
        self._stream: FileIO | None = None
        self._failed = False

    def __enter__(self) -> Self:
        if self._stream is not None or self._failed:
            raise AlertOutputError("Live writer is already open or failed")
        try:
            self._destination.parent.mkdir(parents=True, exist_ok=True)
            # Unbuffered append avoids newline translation and a buffered retry on close.
            stream = self._destination.open("a+b", buffering=0)
        except (OSError, ValueError):
            raise AlertOutputError("could not open the Live alert log") from None

        try:
            if stream.seek(0, os.SEEK_END):
                stream.seek(-1, os.SEEK_END)
                if stream.read(1) != b"\n":
                    raise AlertOutputError("Live alert log has an incomplete final line")
            self._stream = stream
        except OSError:
            raise AlertOutputError("could not check the Live alert log tail") from None
        finally:
            if self._stream is None:
                self._close(stream, preserve_error=True)
        return self

    def write(self, decision: BurstDecision) -> None:
        """Return after a complete line is visible, without claiming SIEM delivery."""
        stream = self._stream
        if self._failed:
            raise AlertOutputError("Live writer failed, inspect the log before restarting")
        if stream is None:
            raise AlertOutputError("Live writer is not open")

        line = (serialize_alert(decision, clock=self._clock) + "\n").encode("utf-8")
        # Stay failed on interruption or an uncertain write. Never retry a prefix.
        self._failed = True
        try:
            if stream.write(line) != len(line):
                raise AlertOutputError("incomplete Live alert write, inspect the log")
            stream.flush()
        except OSError:
            raise AlertOutputError("Live alert write or flush failed, delivery uncertain") from None
        self._failed = False

    @staticmethod
    def _close(stream: FileIO, *, preserve_error: bool) -> None:
        try:
            stream.close()
        except OSError:
            if not preserve_error:
                raise AlertOutputError("could not close the Live alert log") from None
            _LOGGER.error("Could not close the Live alert log during error recovery.")

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        stream, self._stream = self._stream, None
        if stream is not None:
            self._close(stream, preserve_error=exc_type is not None)
