# Detection engine

This Python package evaluates validated events and owns sensor session state, time windows, and suppression. The offline prototype returns structured burst decisions in memory.

Rules consume validated events and use the sensor's `uptime_ms` within its session. Put configurable thresholds and cooldowns in the [detection template](../configs/detection.example.toml), and use the [security alert schema](../schemas/security-alert-v1.schema.json) for output. Coordinate field or timing changes with the [collector](../collector/README.md) and alert mapping changes with the [Wazuh rules area](../wazuh/rules/README.md).

Use [synthetic fixtures](../tests/fixtures/README.md) for rule tests. Record the expected outcomes for benign inputs, threshold boundaries, and suppressed events.

## Offline prototype

Load the TOML settings once. Use one detector instance per ordered stream and pass each validated envelope to `observe`. It returns a `BurstDecision` at a trigger and `None` otherwise. The decision includes rule identity, sensor ID, subtype, triggering sensor uptime, and window evidence. BSSID stays in the detector's in-memory grouping state. The standalone Replay CLI continues to report record counts. [Configuration reference](../configs/README.md#day-3-detection-configuration)

Run this Python example from the repository root with the project environment. The stock two-record fixture is below the configured threshold, so the example prints `Triggered decisions: 0`.

```python
from pathlib import Path

from collector.replay import iter_replay
from detection.burst import ManagementFrameBurstDetector
from detection.config import BurstConfig

config_path = Path("configs/detection.example.toml")
input_path = Path("tests/fixtures/telemetry/telemetry.valid.jsonl")
detector = ManagementFrameBurstDetector(BurstConfig.from_toml(config_path))
decision_count = 0
for event in iter_replay(input_path, input_format="telemetry_jsonl"):
    if detector.observe(event) is not None:
        decision_count += 1
print(f"Triggered decisions: {decision_count}")
```

Each sensor session keeps a FIFO queue for observations and another for cooldown deadlines. The current `telemetry.uptime_ms` expires older entries. Per-group counters track the observations that remain. A decreasing uptime discards the session and its queues. The prototype keeps one session per observed sensor for the lifetime of the detector.

## management_frame_burst contract

Process validated received-event envelopes in input order. Observe each sensor's `telemetry.uptime_ms` before filtering by subtype or BSSID. If that uptime is lower than the previous value for the sensor, start a new session and clear every window and cooldown for that sensor. Evaluate the current record in the new session. Equal uptimes count as separate observations when the records are eligible. A late record with lower uptime can also trigger a reset because telemetry v1 has no boot ID or sequence number.

Filter against the configured subtypes and partition eligible records using [`group_by`](../configs/README.md#day-3-detection-configuration). The default key is `(sensor_id, bssid, frame_subtype)`. With BSSID in the key, an input `bssid` of `null` leaves the record outside the count. With the sensor-and-subtype key, the rule counts an eligible record even if its BSSID is `null`.

For an eligible event at sensor uptime `t`, retain observations in `(t - window_ms, t]` and include the current event. Expire observations whose age is at least `window_ms`. Update this count during cooldown and evaluate an alert when the count is at least `threshold`. The first alert for a group is eligible immediately at threshold. Each emitted alert starts that group's cooldown at its triggering `uptime_ms`. Later alerts are eligible when `t - last_alert_uptime_ms >= cooldown_ms`. At expiry, the next eligible event can trigger an alert with the current count even if the burst has stayed above threshold. Passage of time alone triggers no alert. With `cooldown_ms = 0`, each eligible event at or above threshold can emit an alert.

Alert evidence records the triggering group's `frame_subtype`, current `event_count`, configured `threshold`, and `window_ms`. Alert `timestamp` is host UTC creation time. Under default privacy, the writer sets `evidence.bssid` to `null` before serialization. A burst is a signal for triage. Legitimate management activity can also reach the configured threshold. [Alert schema](../schemas/security-alert-v1.schema.json)

### Expected decisions for synthetic input

Each row starts with fresh state. The threshold is 3, the window is 1,000 ms and the cooldown is 500 ms unless specified. `X` is an eligible group with a known BSSID. `Y` is a distinct eligible group. `N` matches `X` except for `bssid = null`. `F` is a `beacon` record from X's sensor and is outside the configured subtypes. `X@100` denotes an event at sensor uptime 100 ms. Counts are in input order. A dash marks a filtered event.

| Case | Input in file order | Counts | Alert uptime and count |
| --- | --- | --- | --- |
| Below threshold | `X@100, X@400` | `1, 2` | None |
| Just inside the window | `X@100, X@400, X@1099` | `1, 2, 3` | X at 1099 with 3 |
| Exact window edge and cooldown expiry | `X@100, X@400, X@1100, X@1200, X@1699, X@1700` | `1, 2, 2, 3, 3, 4` | X at 1200 with 3 and at 1700 with 4 |
| Group isolation | `X@100, X@200, Y@300, X@400`. Run once each with Y differing only by sensor, BSSID or subtype. | `1, 2, 1, 3` | X at 400 with 3 |
| Independent cooldowns | `X@100, X@200, X@300, Y@301, Y@302, Y@303`. X and Y differ only by BSSID. | `1, 2, 3, 1, 2, 3` | X at 300 with 3 and Y at 303 with 3 |
| Null BSSID with the default key | `X@100, X@200, N@250, X@300` | `1, 2, –, 3` | X at 300 with 3 |
| Null BSSID with the sensor-and-subtype key | `N@100, X@200, N@300` | `1, 2, 3` | The shared group at 300 with 3 |
| Equal uptimes | `X@100, X@100, X@100` | `1, 2, 3` | X at 100 with 3 on the third record |
| Filtered event resets only its sensor | `X@100, X@200, X@300, Y@10, Y@20, F@50, X@350, X@400, X@450, Y@30`. X and Y differ only by sensor. | `1, 2, 3, 1, 2, –, 1, 2, 3, 3` | X at 300 with 3, X at 450 with 3, and Y at 30 with 3 |
| Cooldown disabled | `X@100, X@200, X@300, X@301` with `cooldown_ms = 0` | `1, 2, 3, 4` | X at 300 with 3 and at 301 with 4 |

In the reset example, the next eligible X uptime of 350 ms exceeds the previous eligible X uptime of 300 ms. The filtered observation at 50 ms is the record that triggers the reset. The [detector tests](../tests/unit/test_detection.py) also verify two affected X groups and a Y group with its own cooldown.
