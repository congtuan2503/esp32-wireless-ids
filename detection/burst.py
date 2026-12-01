"""Stateful burst detection over validated received-event envelopes."""

from collections import Counter, deque
from dataclasses import dataclass, field
from typing import cast

from collector.parser import ReceivedEvent
from detection.config import BurstConfig

_GroupKey = tuple[str, str | None]


@dataclass(frozen=True, slots=True)
class BurstDecision:
    """An in-memory detection decision with the triggering count and uptime."""

    rule_id: str
    event_type: str
    severity: str
    sensor_id: str
    frame_subtype: str
    uptime_ms: int
    event_count: int
    threshold: int
    window_ms: int


@dataclass(slots=True)
class _SensorSession:
    last_uptime_ms: int
    observations: deque[tuple[int, _GroupKey]] = field(default_factory=deque)
    counts: Counter[_GroupKey] = field(default_factory=Counter)
    cooldowns: deque[tuple[int, _GroupKey]] = field(default_factory=deque)
    suppressed_groups: set[_GroupKey] = field(default_factory=set)

    def expire(self, uptime_ms: int, window_ms: int) -> None:
        window_start = uptime_ms - window_ms
        while self.observations and self.observations[0][0] <= window_start:
            _, group = self.observations.popleft()
            self.counts[group] -= 1
            if self.counts[group] == 0:
                del self.counts[group]

        while self.cooldowns and self.cooldowns[0][0] <= uptime_ms:
            _, group = self.cooldowns.popleft()
            self.suppressed_groups.remove(group)


class ManagementFrameBurstDetector:
    """Consume one ordered event stream. Reuse the instance within that stream."""

    def __init__(self, config: BurstConfig) -> None:
        self._config = config
        self._group_by_bssid = "bssid" in config.group_by
        self._sessions: dict[str, _SensorSession] = {}

    def observe(self, event: ReceivedEvent) -> BurstDecision | None:
        """Evaluate an already validated envelope and return a decision if triggered."""
        config = self._config
        if not config.enabled:
            return None

        telemetry = event["telemetry"]
        sensor_id = cast(str, telemetry["sensor_id"])
        uptime_ms = cast(int, telemetry["uptime_ms"])
        frame_subtype = cast(str, telemetry["frame_subtype"])
        bssid = cast(str | None, telemetry["bssid"])

        session = self._sessions.get(sensor_id)
        if session is None or uptime_ms < session.last_uptime_ms:
            session = _SensorSession(uptime_ms)
            self._sessions[sensor_id] = session
        session.last_uptime_ms = uptime_ms
        session.expire(uptime_ms, config.window_ms)

        if frame_subtype not in config.subtypes or (self._group_by_bssid and bssid is None):
            return None

        group = (frame_subtype, bssid if self._group_by_bssid else None)
        session.observations.append((uptime_ms, group))
        session.counts[group] += 1
        count = session.counts[group]
        if count < config.threshold or group in session.suppressed_groups:
            return None

        session.cooldowns.append((uptime_ms + config.cooldown_ms, group))
        session.suppressed_groups.add(group)
        return BurstDecision(
            rule_id=config.rule_id,
            event_type=config.event_type,
            severity=config.severity,
            sensor_id=sensor_id,
            frame_subtype=frame_subtype,
            uptime_ms=uptime_ms,
            event_count=count,
            threshold=config.threshold,
            window_ms=config.window_ms,
        )
