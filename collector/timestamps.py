"""Format timestamps for the versioned telemetry and alert contracts."""

from datetime import UTC, datetime


def utc_now() -> datetime:
    return datetime.now(UTC)


def format_utc_milliseconds(timestamp: datetime, *, clock_name: str) -> str:
    if timestamp.utcoffset() is None:
        raise ValueError(f"{clock_name} clock must return a timezone-aware datetime")
    return timestamp.astimezone(UTC).isoformat(timespec="milliseconds").removesuffix("+00:00") + "Z"
