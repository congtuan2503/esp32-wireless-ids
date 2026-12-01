"""Load and validate management frame burst settings."""

import tomllib
from dataclasses import dataclass, fields
from pathlib import Path

from schemas import validator_for

_SECTION = "management_frame_burst"
_ALERT_VALIDATOR = validator_for("security-alert")
_ALERT_FIELDS = _ALERT_VALIDATOR.schema["properties"]
_EVIDENCE_FIELDS = _ALERT_FIELDS["evidence"]["properties"]
_GROUP_FIELDS = (
    ("frame_subtype", "sensor_id"),
    ("bssid", "frame_subtype", "sensor_id"),
)


class BurstConfigError(ValueError):
    """Report a configuration error without including the input value."""


@dataclass(frozen=True, slots=True)
class BurstConfig:
    """Validated settings for one management frame burst rule."""

    enabled: bool
    rule_id: str
    event_type: str
    subtypes: tuple[str, ...]
    threshold: int
    window_ms: int
    cooldown_ms: int
    group_by: tuple[str, ...]
    severity: str

    def __post_init__(self) -> None:
        if type(self.enabled) is not bool:
            raise BurstConfigError("management_frame_burst.enabled must be a boolean")

        for name in ("rule_id", "event_type", "severity"):
            validator = _ALERT_VALIDATOR.evolve(schema=_ALERT_FIELDS[name])
            if not validator.is_valid(getattr(self, name)):
                raise BurstConfigError(f"management_frame_burst.{name} must conform to the alert schema")

        subtype_validator = _ALERT_VALIDATOR.evolve(schema=_EVIDENCE_FIELDS["frame_subtype"])
        if (
            not isinstance(self.subtypes, tuple)
            or not self.subtypes
            or not all(subtype_validator.is_valid(subtype) for subtype in self.subtypes)
        ):
            raise BurstConfigError("management_frame_burst.subtypes must select at least one supported subtype")

        for name in ("threshold", "window_ms"):
            value = getattr(self, name)
            validator = _ALERT_VALIDATOR.evolve(schema=_EVIDENCE_FIELDS[name])
            if type(value) is not int or not validator.is_valid(value):
                maximum = _EVIDENCE_FIELDS[name]["maximum"]
                raise BurstConfigError(f"management_frame_burst.{name} must be an integer from 1 to {maximum}")

        if type(self.cooldown_ms) is not int or self.cooldown_ms < 0:
            raise BurstConfigError("management_frame_burst.cooldown_ms must be a nonnegative integer")

        if (
            not isinstance(self.group_by, tuple)
            or not all(isinstance(name, str) for name in self.group_by)
            or tuple(sorted(self.group_by)) not in _GROUP_FIELDS
        ):
            raise BurstConfigError(
                "management_frame_burst.group_by must include sensor_id and frame_subtype, "
                "with optional bssid and no duplicates"
            )

    @classmethod
    def from_toml(cls, path: Path) -> "BurstConfig":
        """Read a rule table and validate it before any input is processed."""
        try:
            with path.open("rb") as source:
                document = tomllib.load(source)
        except OSError:
            raise BurstConfigError("could not read the detection configuration") from None
        except (tomllib.TOMLDecodeError, UnicodeDecodeError):
            raise BurstConfigError("detection configuration must be valid UTF-8 TOML") from None

        settings = document.get(_SECTION)
        if not isinstance(settings, dict):
            raise BurstConfigError("detection configuration requires a [management_frame_burst] table")

        required = {item.name for item in fields(cls)}
        missing = sorted(required - settings.keys())
        if missing:
            raise BurstConfigError(f"management_frame_burst is missing required settings: {', '.join(missing)}")
        if settings.keys() - required:
            raise BurstConfigError("management_frame_burst contains unknown settings")

        for name in ("subtypes", "group_by"):
            items = settings[name]
            if not isinstance(items, list):
                raise BurstConfigError(f"management_frame_burst.{name} must be an array")
            settings[name] = tuple(items)
        return cls(**settings)
