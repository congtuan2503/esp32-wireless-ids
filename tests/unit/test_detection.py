"""Focused tests for the burst detector and its public configuration API."""

import json
from collections.abc import Sequence
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import pytest

from collector.parser import ReceivedEvent, parse_received_event
from collector.replay import ReplayLineError, iter_replay
from detection.burst import BurstDecision, ManagementFrameBurstDetector
from detection.config import BurstConfig, BurstConfigError

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "configs" / "detection.example.toml"
SYNTHETIC_BSSID = "02:00:00:00:00:01"
OTHER_BSSID = "02:00:00:00:00:02"
MAX_SCHEMA_INTEGER = (1 << 53) - 1


def _telemetry(uptime_ms: int, **changes: object) -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "sensor_id": "sensor-x",
        "uptime_ms": uptime_ms,
        "channel": 6,
        "rssi": -47,
        "frame_subtype": "deauthentication",
        "src_mac": SYNTHETIC_BSSID,
        "dst_mac": "ff:ff:ff:ff:ff:ff",
        "bssid": SYNTHETIC_BSSID,
        **changes,
    }


def _envelope(
    uptime_ms: int, *, received_at: str = "2026-12-01T03:00:00.000Z", **changes: object
) -> ReceivedEvent:
    return {
        "schema_version": "1.0",
        "received_at": received_at,
        "telemetry": _telemetry(uptime_ms, **changes),
    }


def _event(uptime_ms: int, **changes: object) -> ReceivedEvent:
    return parse_received_event(json.dumps(_envelope(uptime_ms, **changes)).encode("utf-8"))


def _decision(
    config: BurstConfig,
    uptime_ms: int,
    count: int,
    *,
    sensor_id: str = "sensor-x",
    frame_subtype: str = "deauthentication",
) -> BurstDecision:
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


def _observe_uptimes(config: BurstConfig, uptimes: Sequence[int]) -> list[BurstDecision | None]:
    detector = ManagementFrameBurstDetector(config)
    return [detector.observe(_event(uptime)) for uptime in uptimes]


@pytest.fixture
def config() -> BurstConfig:
    return replace(BurstConfig.from_toml(CONFIG), threshold=3, window_ms=1000, cooldown_ms=500)


def test_load_example_config() -> None:
    settings = BurstConfig.from_toml(CONFIG)

    assert (settings.threshold, settings.window_ms, settings.cooldown_ms) == (20, 10000, 30000)
    assert settings.group_by == ("sensor_id", "bssid", "frame_subtype")
    assert settings.enabled


@pytest.mark.parametrize("second_trigger", [1700, 1701], ids=["at-deadline", "after-deadline"])
def test_replay_supplies_ordered_envelopes_and_cooldown_keeps_counting(tmp_path: Path, second_trigger: int) -> None:
    config_path = tmp_path / "detection.toml"
    settings = CONFIG.read_text(encoding="utf-8")
    settings = settings.replace("threshold = 20", "threshold = 3")
    settings = settings.replace("window_ms = 10000", "window_ms = 1000")
    settings = settings.replace("cooldown_ms = 30000", "cooldown_ms = 500")
    config_path.write_text(settings, encoding="utf-8")

    source = tmp_path / "synthetic.jsonl"
    times = [100, 400, 1100, 1200, 1699, second_trigger, second_trigger + 499, second_trigger + 500]
    source.write_text("\n".join(json.dumps(_telemetry(t)) for t in times), encoding="utf-8")
    detector = ManagementFrameBurstDetector(BurstConfig.from_toml(config_path))
    events = iter_replay(source, input_format="telemetry_jsonl", clock=lambda: datetime(2026, 12, 1, 3, tzinfo=UTC))

    first = BurstDecision(
        rule_id="WIDS-MGMT-BURST",
        event_type="management_frame_burst",
        severity="medium",
        sensor_id="sensor-x",
        frame_subtype="deauthentication",
        uptime_ms=1200,
        event_count=3,
        threshold=3,
        window_ms=1000,
    )
    assert [detector.observe(event) for event in events] == [
        None, None, None, first, None,
        replace(first, uptime_ms=second_trigger, event_count=4),
        None, replace(first, uptime_ms=second_trigger + 500, event_count=4),
    ]


@pytest.mark.parametrize(
    "records",
    [
        [],
        [_envelope(100, frame_subtype="beacon")] * 3,
        [_envelope(100, bssid=None)] * 3,
        [_envelope(100), _envelope(400)],
    ],
    ids=["empty", "only-excluded-subtype", "only-null-bssid", "below-threshold"],
)
def test_replay_without_a_burst_returns_no_decisions(
    config: BurstConfig, tmp_path: Path, records: list[ReceivedEvent]
) -> None:
    source = tmp_path / "no-burst.jsonl"
    source.write_text("\n".join(json.dumps(record) for record in records), encoding="utf-8")
    detector = ManagementFrameBurstDetector(config)

    events = iter_replay(source, input_format="received_event_jsonl")
    assert [detector.observe(event) for event in events] == [None] * len(records)


@pytest.mark.parametrize("last_uptime", [1099, 1100, 1101], ids=["inside", "edge", "outside"])
def test_window_excludes_events_at_and_beyond_its_older_edge(config: BurstConfig, last_uptime: int) -> None:
    expected = _decision(config, 1099, 3) if last_uptime == 1099 else None

    assert _observe_uptimes(config, [100, 400, last_uptime]) == [None, None, expected]


def test_minimum_window_expires_all_observations_at_the_edge(config: BurstConfig) -> None:
    config = replace(config, threshold=2, window_ms=1, cooldown_ms=0)

    assert _observe_uptimes(config, [0, 0, 1, 1]) == [None, _decision(config, 0, 2), None, _decision(config, 1, 2)]


@pytest.mark.parametrize(
    ("cooldown_ms", "uptimes"),
    [
        (500, [100, 101, 1099, 1599, 1600]),
        (1000, [100, 200, 300, 1200, 1300, 1301]),
        (3000, [100, 200, 300, 1500, 1600, 1700, 3100, 3200, 3300]),
    ],
    ids=["below-threshold-at-deadline", "coincident-window-edge", "window-empty-before-deadline"],
)
def test_window_and_cooldown_must_both_allow_a_repeat(
    config: BurstConfig, cooldown_ms: int, uptimes: list[int]
) -> None:
    config = replace(config, cooldown_ms=cooldown_ms)

    decisions = _observe_uptimes(config, uptimes)

    assert decisions[:3] == [None, None, _decision(config, uptimes[2], 3)]
    assert decisions[3:-1] == [None] * (len(uptimes) - 4)
    assert decisions[-1] == _decision(config, uptimes[-1], 3)


def test_filtered_record_at_cooldown_expiry_emits_no_decision(config: BurstConfig) -> None:
    detector = ManagementFrameBurstDetector(config)
    events = [_event(uptime) for uptime in (100, 400, 1100, 1200, 1699)]
    events.extend([_event(1700, frame_subtype="beacon"), _event(1700)])

    assert [detector.observe(event) for event in events] == [
        None, None, None, _decision(config, 1200, 3), None, None, _decision(config, 1700, 4),
    ]


@pytest.mark.parametrize(
    "different_group",
    [{"sensor_id": "sensor-y"}, {"bssid": OTHER_BSSID}, {"frame_subtype": "disassociation"}],
    ids=["sensor", "bssid", "subtype"],
)
def test_group_counts_and_cooldowns_are_independent(config: BurstConfig, different_group: dict[str, str]) -> None:
    detector = ManagementFrameBurstDetector(config)

    decisions = [detector.observe(event) for event in (
        _event(100), _event(200), _event(250, **different_group), _event(300),
        _event(350, **different_group), _event(400, **different_group),
    )]

    other = _decision(
        config, 400, 3,
        sensor_id=different_group.get("sensor_id", "sensor-x"),
        frame_subtype=different_group.get("frame_subtype", "deauthentication"),
    )
    assert decisions == [None, None, None, _decision(config, 300, 3), None, other]


def test_groups_can_expire_cooldowns_at_the_same_uptime(config: BurstConfig) -> None:
    detector = ManagementFrameBurstDetector(config)
    events = [
        _event(uptime, bssid=bssid)
        for uptime in (100, 200, 300, 799, 800)
        for bssid in (SYNTHETIC_BSSID, OTHER_BSSID)
    ]
    first = _decision(config, 300, 3)
    repeat = _decision(config, 800, 5)

    assert [detector.observe(event) for event in events] == [
        None, None, None, None, first, first, None, None, repeat, repeat,
    ]


def test_observations_expire_across_groups_of_one_sensor(config: BurstConfig) -> None:
    detector = ManagementFrameBurstDetector(config)
    events = [
        _event(100), _event(200),
        _event(1000, bssid=OTHER_BSSID), _event(1100, bssid=OTHER_BSSID), _event(1200, bssid=OTHER_BSSID),
        _event(1200), _event(1201), _event(1202),
    ]

    assert [detector.observe(event) for event in events] == [
        None, None, None, None, _decision(config, 1200, 3), None, None, _decision(config, 1202, 3),
    ]


def test_null_bssid_is_excluded_when_grouping_by_bssid(config: BurstConfig) -> None:
    detector = ManagementFrameBurstDetector(config)
    events = [_event(100), _event(200), _event(250, bssid=None), _event(300)]

    assert [detector.observe(event) for event in events] == [None, None, None, _decision(config, 300, 3)]


def test_without_bssid_key_known_and_null_bssids_count_together(config: BurstConfig) -> None:
    config = replace(config, group_by=("sensor_id", "frame_subtype"))
    detector = ManagementFrameBurstDetector(config)
    events = [_event(100, bssid=None), _event(200), _event(300, bssid=OTHER_BSSID)]

    assert [detector.observe(event) for event in events] == [None, None, _decision(config, 300, 3)]


def test_configured_subtypes_and_key_fields_control_counting(config: BurstConfig) -> None:
    config = replace(config, subtypes=("deauthentication",), rule_id="WIDS-LAB-BURST", severity="high")
    detector = ManagementFrameBurstDetector(config)
    events = [
        _event(100, frame_subtype="disassociation"),
        _event(200, frame_subtype="disassociation"),
        _event(300, frame_subtype="disassociation"),
        _event(400, channel=1, rssi=-30, src_mac=OTHER_BSSID),
        _event(500, channel=6, rssi=-55, dst_mac=OTHER_BSSID),
        _event(600, channel=11, rssi=-70),
    ]

    assert [detector.observe(event) for event in events] == [None, None, None, None, None, _decision(config, 600, 3)]


def test_minimum_threshold_can_trigger_on_first_observation_at_zero(config: BurstConfig) -> None:
    config = replace(config, threshold=1)

    assert _observe_uptimes(config, [0]) == [_decision(config, 0, 1)]


def test_eligible_record_that_resets_uptime_counts_in_new_session(config: BurstConfig) -> None:
    config = replace(config, threshold=1)

    assert _observe_uptimes(config, [500, 0, 0]) == [_decision(config, 500, 1), _decision(config, 0, 1), None]


@pytest.mark.parametrize(
    "filtered_fields", [{"frame_subtype": "beacon"}, {"bssid": None}], ids=["subtype", "null-bssid"]
)
def test_filtered_record_resets_all_groups_of_only_its_sensor(
    config: BurstConfig, filtered_fields: dict[str, object]
) -> None:
    detector = ManagementFrameBurstDetector(config)
    events = [
        _event(100), _event(200), _event(300),
        _event(310, bssid=OTHER_BSSID), _event(320, bssid=OTHER_BSSID), _event(330, bssid=OTHER_BSSID),
        _event(100, sensor_id="sensor-y"), _event(200, sensor_id="sensor-y"), _event(300, sensor_id="sensor-y"),
        _event(50, **filtered_fields),
        _event(350), _event(400), _event(450),
        _event(460, bssid=OTHER_BSSID), _event(470, bssid=OTHER_BSSID), _event(480, bssid=OTHER_BSSID),
        _event(350, sensor_id="sensor-y"), _event(400, sensor_id="sensor-y"),
        _event(450, sensor_id="sensor-y"), _event(800, sensor_id="sensor-y"),
    ]

    # X's next eligible uptime exceeds its previous uptime of 330 ms.
    assert [detector.observe(event) for event in events] == [
        None, None, _decision(config, 300, 3),
        None, None, _decision(config, 330, 3),
        None, None, _decision(config, 300, 3, sensor_id="sensor-y"),
        None,
        None, None, _decision(config, 450, 3),
        None, None, _decision(config, 480, 3),
        None, None, None, _decision(config, 800, 7, sensor_id="sensor-y"),
    ]


def test_filtered_record_advances_last_observed_uptime(config: BurstConfig) -> None:
    detector = ManagementFrameBurstDetector(config)
    events = [_event(100), _event(200), _event(400, frame_subtype="beacon"), _event(300), _event(350), _event(400)]

    assert [detector.observe(event) for event in events] == [None, None, None, None, None, _decision(config, 400, 3)]


@pytest.mark.parametrize(
    "uptimes", [[100, 250, 200, 300], [10000, 10, 20, 9950, 30, 40]],
    ids=["late-in-session", "late-from-previous-session"],
)
def test_late_frames_follow_the_uptime_reset_policy(config: BurstConfig, uptimes: list[int]) -> None:
    assert _observe_uptimes(config, uptimes) == [None] * len(uptimes)


@pytest.mark.parametrize("cooldown_ms", [0, 500], ids=["no-cooldown", "positive-cooldown"])
def test_equal_uptimes_count_separately(config: BurstConfig, cooldown_ms: int) -> None:
    config = replace(config, cooldown_ms=cooldown_ms)
    fourth = _decision(config, 100, 4) if cooldown_ms == 0 else None

    assert _observe_uptimes(config, [100, 100, 100, 100]) == [None, None, _decision(config, 100, 3), fourth]


def test_disabled_rule_emits_no_decision(config: BurstConfig) -> None:
    detector = ManagementFrameBurstDetector(replace(config, enabled=False, threshold=1))

    assert detector.observe(_event(100)) is None


def test_replay_formats_return_identical_decisions_with_different_host_timestamps(
    config: BurstConfig, tmp_path: Path
) -> None:
    uptimes = [100, 400, 1100, 1200, 1699, 1700]
    host_seconds = [51, 52, 52, 30, 15, 0]
    bare_path = tmp_path / "telemetry.jsonl"
    recorded_path = tmp_path / "recorded.jsonl"
    bare_path.write_text("\n".join(json.dumps(_telemetry(uptime)) for uptime in uptimes), encoding="utf-8")
    records = [
        _envelope(uptime, received_at=f"2026-12-01T03:00:{seconds:02}.000Z")
        for uptime, seconds in zip(uptimes, host_seconds, strict=True)
    ]
    recorded_path.write_text("\n".join(json.dumps(record) for record in records), encoding="utf-8")

    bare_events = iter_replay(
        bare_path, input_format="telemetry_jsonl", clock=lambda: datetime(2026, 12, 2, 1, tzinfo=UTC)
    )
    recorded_events = iter_replay(recorded_path, input_format="received_event_jsonl")
    bare_detector = ManagementFrameBurstDetector(config)
    recorded_detector = ManagementFrameBurstDetector(config)
    expected = [None, None, None, _decision(config, 1200, 3), None, _decision(config, 1700, 4)]

    assert [bare_detector.observe(event) for event in bare_events] == expected
    assert [recorded_detector.observe(event) for event in recorded_events] == expected


def test_replay_schema_error_cannot_reset_detector_session(config: BurstConfig, tmp_path: Path) -> None:
    source = tmp_path / "mixed.jsonl"
    records = [_telemetry(100), _telemetry(200), _telemetry(50, channel=0), _telemetry(300)]
    source.write_text("\n".join(json.dumps(record) for record in records), encoding="utf-8")
    errors: list[ReplayLineError] = []
    detector = ManagementFrameBurstDetector(config)
    events = iter_replay(source, input_format="telemetry_jsonl", on_invalid_line=errors.append)

    assert [detector.observe(event) for event in events] == [None, None, _decision(config, 300, 3)]
    assert [(error.line_number, error.code) for error in errors] == [(3, "schema_invalid")]


def test_instances_keep_separate_state_for_the_same_sensor(config: BurstConfig) -> None:
    first = ManagementFrameBurstDetector(config)
    second = ManagementFrameBurstDetector(config)

    assert first.observe(_event(100)) is None
    assert first.observe(_event(200)) is None
    assert second.observe(_event(300)) is None
    assert first.observe(_event(300)) == _decision(config, 300, 3)


def test_maximum_uptime_remains_inside_positive_cooldown(config: BurstConfig) -> None:
    maximum = MAX_SCHEMA_INTEGER

    assert _observe_uptimes(config, [maximum - 1, maximum, maximum, maximum]) == [
        None, None, _decision(config, maximum, 3), None,
    ]


def test_toml_accepts_schema_upper_bounds_for_threshold_and_window(tmp_path: Path) -> None:
    path = tmp_path / "max-settings.toml"
    settings = CONFIG.read_text(encoding="utf-8")
    settings = settings.replace("threshold = 20", f"threshold = {MAX_SCHEMA_INTEGER}")
    settings = settings.replace("window_ms = 10000", f"window_ms = {MAX_SCHEMA_INTEGER}")
    path.write_text(settings, encoding="utf-8")

    config = BurstConfig.from_toml(path)

    assert (config.threshold, config.window_ms) == (MAX_SCHEMA_INTEGER, MAX_SCHEMA_INTEGER)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("subtypes", ["deauthentication"]),
        ("group_by", ["sensor_id", "bssid", "frame_subtype"]),
    ],
    ids=["subtypes", "group-by"],
)
def test_config_constructor_rejects_mutable_lists(config: BurstConfig, field: str, value: list[str]) -> None:
    with pytest.raises(BurstConfigError, match=rf"\.{field}\b"):
        replace(config, **{field: value})


@pytest.mark.parametrize(
    ("field", "before", "after"),
    [
        ("enabled", "true", "1"),
        ("threshold", "20", "0"),
        ("threshold", "20", "20.0"),
        ("threshold", "20", str(MAX_SCHEMA_INTEGER + 1)),
        ("window_ms", "10000", "0"),
        ("window_ms", "10000", str(MAX_SCHEMA_INTEGER + 1)),
        ("cooldown_ms", "30000", "-1"),
        ("cooldown_ms", "30000", "true"),
        ("cooldown_ms", "30000", "0.5"),
        ("group_by", '["sensor_id", "bssid", "frame_subtype"]', '["bssid", "frame_subtype"]'),
        ("group_by", '["sensor_id", "bssid", "frame_subtype"]', '["sensor_id", "frame_subtype", "sensor_id"]'),
        ("group_by", '["sensor_id", "bssid", "frame_subtype"]', '["sensor_id", "frame_subtype", "channel"]'),
        ("group_by", '["sensor_id", "bssid", "frame_subtype"]', '["sensor_id", "frame_subtype", 1]'),
        ("group_by", '["sensor_id", "bssid", "frame_subtype"]', '"sensor_id"'),
        ("subtypes", '["deauthentication", "disassociation"]', '["beacon"]'),
        ("subtypes", '["deauthentication", "disassociation"]', "[]"),
        ("subtypes", '["deauthentication", "disassociation"]', '"deauthentication"'),
        ("rule_id", '"WIDS-MGMT-BURST"', '"invalid-secret-value"'),
        ("event_type", '"management_frame_burst"', '"unsupported"'),
        ("severity", '"medium"', '"unknown"'),
    ],
)
def test_invalid_config_identifies_field_without_value(tmp_path: Path, field: str, before: str, after: str) -> None:
    path = tmp_path / "invalid.toml"
    text = CONFIG.read_text(encoding="utf-8")
    path.write_text(text.replace(f"{field} = {before}", f"{field} = {after}"), encoding="utf-8")

    with pytest.raises(BurstConfigError, match=rf"\.{field}\b") as caught:
        BurstConfig.from_toml(path)

    assert "invalid-secret-value" not in str(caught.value)


@pytest.mark.parametrize(
    ("content", "diagnostic"),
    [
        (None, "could not read"),
        (b"\xff", "valid UTF-8 TOML"),
        (b"[management_frame_burst", "valid UTF-8 TOML"),
        (b"[replay]", "requires a"),
        (b"[management_frame_burst]", "missing required settings"),
        (CONFIG.read_bytes() + b"\nunknown_value = 1\n", "unknown settings"),
    ],
)
def test_config_load_failures_are_explicit(tmp_path: Path, content: bytes | None, diagnostic: str) -> None:
    path = tmp_path / "detection.toml"
    if content is not None:
        path.write_bytes(content)

    with pytest.raises(BurstConfigError, match=diagnostic):
        BurstConfig.from_toml(path)
