# G05 · Offline Python pipeline benchmark design

**Approved design v1 · Balanced · January 1, 2027 · Asia/Saigon.** [G05 remains open](../ACCEPTANCE_CHECKLIST.md#g--tests-ci-and-delivery). No runner or performance results exist in this block. This document defines the future experiment and its acceptance rules. The [TOML profile](../../configs/benchmark.example.toml) holds the agreed values. The design baseline is [main at 7ad550e](https://github.com/congtuan2503/esp32-wireless-ids/commit/7ad550ee900cda7f32f7c834784c406cc40cdf53).

## Question and scope

How quickly can a single Windows 11 host stream valid synthetic JSONL through the existing Python Replay path while preserving every expected burst decision and redacted alert? Measure one process, one ordered stream and one local snapshot at a time. Run as fast as the host can process the file. No sleeps, hardware, RF, serial framing, live Agent log or SIEM. The targets describe this host experiment. They establish neither field detection accuracy nor sustainable sensor capacity.

The threshold of 500 records/s budgets 20 s for 10,000 records at the median. For scale only, 115,200 baud with assumed 8N1 and 200–300 wire bytes per record would carry roughly 38–58 records/s before other overhead. This comparison motivates headroom. It cannot predict losses in the sensor or serial path.

## Production path and clocks

```mermaid
flowchart TD
    A["Prepare synthetic JSONL and expected decisions"] --> B["Fresh detector and unique output"]
    B --> C["Throughput starts at write_alerts entry"]
    C --> D["Read next record, parse, validate and wrap"]
    D --> E["Observe and decide"]
    E -->|Alert| F["Validate and serialize alert, write line"]
    E -->|No alert| G{"More input?"}
    F --> G
    G -->|Yes| D
    G -->|No| H["Close and replace snapshot, stop throughput"]
    H --> I["Verify decisions and snapshot outside timers"]
```

The [Replay reader](../../collector/replay.py) consumes bare `telemetry_jsonl` without a `WIDS:` prefix. It calls the [parser](../../collector/parser.py) and adds an aware host UTC `received_at`. Each event passes through [ManagementFrameBurstDetector.observe](../../detection/burst.py). Stream the resulting decisions into [write_alerts](../../collector/alerts.py) as the Replay CLI does. Reuse these APIs directly. Do not substitute a reduced parser, detector or writer.

- **Sensor time** drives grouping, window expiry and suppression. At uptime `t` the interval is `(t − 10000, t]` ms. Cooldown ends at or after the trigger uptime plus 30,000 ms. A backward step resets that sensor's session. Never concatenate fixtures that restart uptime.
- **Host UTC** describes reception and alert creation. Keep the production UTC clocks. Validate their format separately. UTC values can vary between passes.
- **Elapsed time** uses `time.perf_counter_ns()` only. Never subtract UTC from uptime, use detection window length as latency, or time a complete pytest run as pipeline throughput.

## Deterministic workloads

Treat the [detection table](../../configs/detection.example.toml) as the runtime authority. Before a future run, load it with [BurstConfig](../../detection/config.py) and require its TOML table to match `rule_expectations`. Refuse a mismatch. One synthetic sensor and BSSID keep cardinality fixed. Each logical group in the schedule is a single burst opportunity. A later cycle may reuse the same detector key.

| ID | Cycles | Benign + relevant per cycle | Cycle start spacing | Trigger row within cycle | Total records | Expected alerts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| W01 benign | 1,000 | 10 + 0 | 1,000 ms | none | 10,000 | 0 |
| W02 mixed | 100 | 80 + 20 | 40,000 ms | 100 | 10,000 | 100 |
| W03 alert-heavy | 500 | 0 + 20 | 40,000 ms | 20 | 10,000 | 500 |
| W04 suppression | 100 | 0 + 100 | 40,000 ms | 20 | 10,000 | 100 |
| W05 extended | 1,000 | 80 + 20 | 40,000 ms | 100 | 100,000 | 1,000 |

### Input construction

1. Resolve the two profile paths from the repository root. Use only the first object of the [synthetic positive fixture](../../tests/fixtures/telemetry/management-burst.positive.jsonl) as the template. Preserve its identifiers, schema version and channel. Replace only uptime, subtype and RSSI. Produce compact UTF-8 JSON in template key order with LF after each object. Validate against [telemetry v1](../../schemas/telemetry-v1.schema.json) before timing.
2. Let `B` and `R` be the benign and relevant counts per cycle, `L = B + R`, `c` the zero-based cycle and `j` the zero-based row within it. The global index is `i = c × L + j`. Set `uptime_ms = first_uptime_ms + c × period_ms + j × step_ms` and `rssi = -40 - ((seed + i) mod 20)`. Seed 42 fixes the RSSI phase without a random library. Advance sensor time across gaps without waiting on the host.
3. Each block of ten benign rows consists of seven `beacon` then three `probe_response` rows. W01 gives 7,000 and 3,000 respectively. Append R records of one subtype chosen by `c mod len(relevant_subtypes)` when R is positive. W02 and W05 alternate deauthentication and disassociation by cycle, starting with deauthentication. W03 and W04 use deauthentication throughout. W05 repeats the W02 pattern ten times with increasing uptime.
4. Use a dedicated ignored `.tmp/benchmark-<run-id>/` tree. Prepare the five files once, record their byte sizes and SHA-256 digests, and reuse identical bytes across passes. Use a unique output path per pass. Never share a destination with a fixture, configuration, another pass or an Agent watch path.

### Independent expected results

Build expectations from the schedule before invoking production code. For every cycle with R > 0, the sole trigger is global one-based row `c × L + trigger_position`. Its uptime follows the row formula above. The trigger must be the 20th relevant record. Every other row must return no decision. Compare the ordered sequence of trigger positions and all [decision fields](../../detection/burst.py), including uptime, sensor, subtype, event count 20, configured rule, event type, severity, threshold and window. A missing decision and a duplicate can cancel in a count.

For example, W04 starts at 100 ms, triggers at 2,000 ms, ends at 10,000 ms and remains suppressed until 32,000 ms. All 80 trailing rows fall inside cooldown. The next cycle starts at 40,100 ms, beyond both cooldown and window. Its trigger is at 42,000 ms. Suppression must hold without manually resetting the detector between cycles.

For every pass, require N accepted, zero rejections and exactly the expected decisions. Read the snapshot after timing. Require one LF-terminated [security-alert v1](../../schemas/security-alert-v1.schema.json) line per decision in order, zero bytes for W01, expected project, version, rule, event type, sensor, severity and evidence fields. Check UTC millisecond timestamps for validity separately from deterministic fields. Require null BSSID, no MAC literals, payload, extra fields or raw telemetry output. Retain only counts and safe failure categories in shareable reports.

## Execution contract for the future runner

For each workload in ID order use one isolated worker. Finish environment setup, imports, configuration and dataset preparation before measurement. Within that worker run **one untimed warm-up, five pairs of throughput then latency passes, and one memory pass**. Use a fresh iterator, detector, counters and snapshot for every pass. Keep the sensor session across cycles within a pass. Check correctness even on the warm-up and memory pass. Close iterators on error and release previous pass data before the next pass.

One traversal of all workloads has 140,000 inputs and 1,700 expected alerts. Each timed metric family therefore covers 700,000 inputs in five passes. The complete schedule has 60 passes across the five files, 1,680,000 record visits and 20,400 expected alerts including warm-up and memory. These are planned counts.

| Pass | Boundaries and accounting |
| --- | --- |
| Throughput | Start immediately before calling `write_alerts` with the lazy decision stream. Stop on successful return after snapshot replacement. Include input open, streaming, validation, UTC handling, detection, serialization, output writes, close and replace. Exclude CLI startup, dataset generation, post-checks and report creation. No per-row timers or memory tracing. Rate = N × 1,000,000,000 / elapsed ns. |
| Latency | For each accepted row start immediately before advancing the Replay iterator and stop immediately after `observe` returns. Include the first lazy open. Exclude serialization, writes, sample storage and the final EOF probe. Still publish and verify the snapshot. Store N integer nanosecond deltas in a preallocated buffer. Report mean, p50, p95, p99 and max in ms for each pass. |
| Memory | Use `tracemalloc` with one traceback frame only in this untimed pass. After releasing earlier samples and collecting garbage, start tracing, record initial current bytes and reset peak. Construct the fresh detector and stream, run the complete writer, then read final current and peak before verification and teardown. Stop tracing. Report initial, final, signed growth and absolute traced peak in MiB (2²⁰ bytes). The limit applies to peak, without subtracting baseline. |

Use only standard-library measurement tools. Retain a bounded trace of trigger row numbers and decisions for post-checks, plus accepted and rejected counts. Include that bookkeeping in measured work. Avoid storing parsed input or computing expected answers in the timed path. Record overflow as a failure. Memory tracing covers Python allocations during the specified interval. It excludes prior allocations and cannot establish process RSS or leak freedom. Warm caches, file buffering, background work and clock calls affect measurements. File replacement gives no durable-storage latency guarantee.

## Balanced acceptance rules

Evaluate each workload separately. Compare unrounded values with inclusive bounds. Never pool samples across workloads or passes. Sort latency values ascending and select one-based rank `ceil(p × N / 100)` for each percentile. The median rate is the third of five sorted rates.

| Requirement | Passing condition for each workload |
| --- | --- |
| Throughput | Median ≥ 500 records/s |
| Processing p95 | ≤ 2 ms in at least 4 of 5 latency passes |
| Processing p99 | ≤ 5 ms in at least 4 of 5 latency passes, counted independently |
| Traced memory | Peak ≤ 128 MiB in the dedicated pass |
| Correctness | 100% expected match in every pass. Zero rejected, missing, extra, duplicate or misplaced decisions and alerts. Zero schema or privacy violations. |
| Stability | Report all rates and percentile values, minimum, median, maximum and spread (max − min) for each series. Investigate large swings and document context. No additional numeric gate. |

**Decision.** All five workloads must pass all mandatory requirements. Correctness breaches or missed targets are FAIL. Invalid configuration, an interrupted run, failed I/O, incomplete counts or nonpositive elapsed time cannot establish PASS. Preserve failed and incomplete attempts and label reruns separately. Do not remove slow observations. G05 stays open until a reviewed report supplies valid measurements and evidence. Version any changed target or protocol and obtain agreement before measuring it.

Before execution reject missing or unknown keys, type mismatches (including booleans as counts), invalid paths, nonfinite thresholds and inconsistent counts. Require the approved profile, schedule and rule values. Check that each benign prefix is a multiple of ten, periods exceed the last row offset, active runs reach threshold inside the window, and all remaining relevant rows are suppressed. Verify that the next active group starts after prior observations expire and cooldown ends. Empty subtype lists and zero trigger positions apply only to W01.

## Reporting and review

Record the commit, clean-tree status, UTC run time, profile, rule and input digests, OS build, CPU model, logical cores, RAM, Python and dependency versions, local storage type, power mode, cache handling and relevant background load. Use a Windows 11 reference host and report environment changes between attempts. Keep per-pass rates, latency distributions, memory values, expected versus actual counts, failures and aggregate decisions. Explain limitations and the W02 versus W05 scaling comparison. Keep raw files and traces local. Exclude account names, hostnames, absolute private paths and identifiers from the published summary.

Existing CI covers regression. Hosted CI durations and the historical [F07 timestamp difference](../evidence/live-to-wazuh-f07.md#evidence-chain) do not measure these targets. Future runner tests should use small deterministic cases for schedule errors, clock boundaries, percentile ranks, missed decisions, privacy violations and failed I/O. Full performance runs belong on the reference host.

## Design checks on Windows

From the repository root in PowerShell with Python 3.11 or newer, inspect the agreed profile without starting any workload.

```powershell
@'
from pathlib import Path
import tomllib

def read(path):
    return tomllib.loads(Path(path).read_text(encoding="utf-8"))

p = read("configs/benchmark.example.toml")
b = p["benchmark"]
r = read(b["detection_config_path"])["management_frame_burst"]
assert r == p["rule_expectations"] and Path(b["template_path"]).is_file()
assert b["profile"] == "balanced" and b["design_version"] == 1
assert (b["warmup_runs"], b["measurement_runs"], b["memory_runs"]) == (1, 5, 1)
assert (r["threshold"], r["window_ms"], r["cooldown_ms"]) == (20, 10000, 30000)
assert p["targets"] == dict(min_throughput_rps=500, max_latency_p95_ms=2.0,
    max_latency_p99_ms=5.0, min_passing_runs_per_percentile=4, max_peak_memory_mib=128)
assert p["correctness"] == dict(expected_match_percent=100, max_unexpected_rejections=0,
    max_duplicate_alerts=0, max_schema_violations=0, max_privacy_violations=0)
rows = list(p["workloads"].values())
assert [w["id"] for w in rows] == ["W01", "W02", "W03", "W04", "W05"]
assert [w["expected_alerts"] for w in rows] == [0, 100, 500, 100, 1000]
for w in rows:
    prefix, active = w["benign_per_cycle"], w["relevant_per_cycle"]
    width = prefix + active
    step, period = b["step_ms"], w["period_ms"]
    assert prefix % 10 == 0 and period > (width - 1) * step
    assert w["records"] == width * w["cycles"]
    assert w["expected_alerts"] == (w["cycles"] if active else 0)
    assert bool(active) == bool(w["relevant_subtypes"])
    assert set(w["relevant_subtypes"]) <= set(r["subtypes"])
    assert w["trigger_position"] == (prefix + r["threshold"] if active else 0)
    if active:
        assert active >= r["threshold"]
        assert (r["threshold"] - 1) * step < r["window_ms"]
        assert (active - r["threshold"]) * step < r["cooldown_ms"]
        assert period - (active - 1) * step >= r["window_ms"]
        assert period - (r["threshold"] - 1) * step >= r["cooldown_ms"]
    print(w["id"], w["records"], w["expected_alerts"])
assert sum(w["records"] for w in rows) == 140000
assert sum(w["expected_alerts"] for w in rows) == 1700
'@ | python -I -
if ($LASTEXITCODE -ne 0) { throw 'Review the benchmark design.' }
```

This arithmetic check covers the agreed schedule. It performs no profiling or detection. See the [Vietnamese walkthrough](../learning/32-performance-benchmark-design.md).
