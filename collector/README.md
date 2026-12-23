# Telemetry collector

The Python collector owns input framing, shared parsing and validation, and the host reception envelope. Offline Replay supports both telemetry and received-event JSONL.

`collector.parser.parse_telemetry(record: bytes)` returns a validated telemetry v1 dictionary. `parse_received_event(record: bytes)` validates a received-event v1 envelope, including nested telemetry. Supply one complete UTF-8 JSON object after the input adapter handles framing. On failure, catch `TelemetryParseError` and use its `code` for diagnostics.

| Code | Reason |
| --- | --- |
| `invalid_utf8` | The bytes cannot be decoded as UTF-8. |
| `invalid_json` | A single JSON value could not be decoded. Examples include empty input, truncated JSON, and extra content. |
| `duplicate_key` | A JSON object repeats a key. |
| `non_finite_number` | The input contains `NaN`, `Infinity`, or `-Infinity`. |
| `schema_invalid` | The JSON value fails the selected v1 schema. This includes an unsupported version or a non-object root. |

The parser validates numeric literals exactly before returning integer fields. For example, `6.0` is accepted as `6`, while `6.0000000000000001` is rejected for an integer field. The error exposes only the safe code. See the [parser tests](../tests/unit/README.md) for examples.

Put adapter-specific behavior in the collector and route both inputs through the same validation path. Keep rule thresholds and detection state with the [detection engine](../detection/README.md). Ports, paths, and input format belong in [configuration templates](../configs/README.md).

Start input changes with the [data flow and framing contract](../docs/ARCHITECTURE.md). Use the [telemetry](../tests/fixtures/telemetry/README.md), [envelope](../tests/fixtures/envelopes/README.md), or [serial](../tests/fixtures/serial/README.md) fixture group that matches the input being tested.

## Live CLI

[collector.live_cli](live_cli.py) runs in the foreground. Use the project virtual environment from the repository root on Windows. To validate an example offline, create a disposable configuration with a simulated port name. The check reads TOML and path metadata without opening a port or creating an alert log.

```powershell
$demo = ".tmp/live-check-$(New-Guid)"
New-Item -ItemType Directory -Path $demo -Force | Out-Null
$sample = Get-Content -Raw -LiteralPath .\configs\live.example.toml
$sample.Replace('"CHANGE_ME"', '"COM97"') | Set-Content -Encoding ascii -LiteralPath "$demo/live.toml"
& .\.venv\Scripts\python.exe -B -m collector.live_cli --config "$demo/live.toml" --check-config
$LASTEXITCODE
```

Expect `Live configuration valid.` and code `0`. The tracked example deliberately fails with code `2` until the placeholder is replaced. Keep the simulated example for offline checks only. The check does not test port availability, file permissions, the last line of an existing log or Agent access.

For an authorized deployment, use a separate ignored `configs/live.local.toml` with the verified port, rule file and [watched log](../wazuh/deployment/README.md#live-log-alignment). The runtime entry point is `python -m collector.live_cli --config configs/live.local.toml` using the project interpreter. Only one process may write the Live log. The runner opens the writer before connecting to Serial, so a failed serial open can leave an empty log. Never share the log with the Replay snapshot writer.

| Exit | Meaning |
| --- | --- |
| `0` | Configuration passed, or the session stopped cleanly (including Ctrl+C during serial read or reconnect wait). |
| `1` | Operational failure such as initial open failure, exhausted retries, incomplete log tail or uncertain publication. Inspect the log before restarting after a write interruption. |
| `2` | Invalid arguments or configuration. Check mode, serial settings, detector path, both privacy flags and output conflicts in the [contract](../configs/README.md#live-to-wazuh-configuration-contract). |

The runner reports rejection codes to stderr and prints counts of successful alert writes and rejected records on exit. Debug lines do not count. The detector stays inactive when disabled in its TOML and the CLI warns at startup. Local counts do not confirm Wazuh delivery. [Runner tests](../tests/unit/test_live_cli.py) inject simulated Serial and wait functions.

## Live serial adapter

`LiveSettings.from_toml(Path(...))` validates the serial, framing, and reconnect settings before a connection is opened. `iter_live(settings)` opens one connection when iteration begins and yields valid `ReceivedEvent` values in receive order. Use `contextlib.closing` to release the port if the consumer stops before a read fails. The default port factory uses the optional `live` dependency, PySerial. [Live configuration](../configs/README.md#day-4-live-serial-configuration)

The adapter accepts LF and CRLF, requires `WIDS:` at byte zero, and keeps a partial line across read timeouts. It discards oversized lines through their LF before resuming. Each complete candidate line is stamped with host UTC before parsing. The accepted event keeps the original `uptime_ms`. The rejection callback gets a safe parser code or `line_too_long`. If omitted, the adapter logs those codes. Open and read failures raise `LiveSerialError` with a safe `code`. [Serial contract](../docs/ARCHITECTURE.md#live-serial-adapter-contract)

From the repository root in Windows PowerShell, run this smoke example with a simulated connection and a synthetic fixture.

```powershell
@'
from contextlib import closing
from pathlib import Path
from unittest.mock import Mock

from collector.live import LiveSettings, iter_live

fixture = Path("tests/fixtures/serial/serial.valid.txt")
record = next(line for line in fixture.read_bytes().splitlines() if line.startswith(b"WIDS:"))
wire = record + b"\n"
source = Mock(in_waiting=len(wire))
source.read.side_effect = [wire]
settings = LiveSettings(port="SIMULATED", baudrate=115200, timeout_seconds=1.0, max_line_bytes=4096)

with closing(iter_live(settings, open_serial=lambda *_: source)) as events:
    assert next(events)["telemetry"]["uptime_ms"] == 1200
source.close.assert_called_once()
print("Accepted one synthetic telemetry record.")
'@ | & .\.venv\Scripts\python.exe -B -
```

To run the [focused Live tests](../tests/unit/test_live.py), use `& .\.venv\Scripts\python.exe -B -m pytest tests/unit/test_live.py -q -p no:cacheprovider` from the repository root.

## Live reconnect and detection

Use `iter_live_decisions(settings, rule)` to feed validated events to the existing burst detector and yield `BurstDecision` values. Load `rule` with `BurstConfig.from_toml(Path(...))`. The iterator accepts the same `open_serial`, `clock`, and `on_rejected` arguments as `iter_live`, plus `wait` to substitute a fake delay in tests. Wrap the iterator in `contextlib.closing` when the consumer stops early.

An initial open failure raises `LiveSerialError` immediately. After a read failure, the iterator closes the connection and waits before reopening the same port. Defaults are three attempts per disconnect and a one-second wait before each attempt. `reconnect_attempts = 0` propagates the read failure. Exhausting the attempts raises `LiveSerialError` with code `serial_reconnect_exhausted`. Each reopened connection gets a new framing buffer and detector, clearing the prior window and cooldown even when uptime keeps increasing. Ctrl+C while reading or waiting ends iteration and closes any active connection. [Connection lifecycle](../docs/ARCHITECTURE.md#connection-lifecycle)

From the repository root in Windows PowerShell, run the reconnect acceptance example. The test injects a serial factory and a fake `wait`, sends increasing uptimes across two connections, and expects decisions at 600 and 900 ms with a count of three each.

```powershell
& .\.venv\Scripts\python.exe -B -m pytest tests/unit/test_live.py::test_reconnect_clears_partial_prefix_and_resets_window_and_cooldown -q -p no:cacheprovider
```

## Live and Replay parity

From the repository root in Windows PowerShell, run the parity tests over the existing [synthetic burst fixtures](../tests/fixtures/telemetry/README.md).

```powershell
& .\.venv\Scripts\python.exe -B -m pytest tests/unit/test_live.py::test_live_and_replay_match_decisions_and_private_alerts -q -p no:cacheprovider
```

The test reads the same JSONL lines through `iter_replay` and through simulated serial after adding `WIDS:` to each line. Both paths use the same rule and a fixed reception clock. It compares full `BurstDecision` values first, including the triggering uptime. Then the shared alert writer uses a fixed creation clock to produce two byte-identical files in a pytest temporary directory.

The 19-record benign case yields two empty alert files. The 20-record positive case yields one `WIDS-MGMT-BURST` alert per file, triggered at 2,000 ms with `event_count = 20`, `threshold = 20`, and `window_ms = 10000`. The alert passes security-alert v1 and has `evidence.bssid = null`. The temporary directory contains only the two alert files. [Recorded results](../docs/PROGRESS.md#day-4-live-and-replay-parity)

## Continuous Live alert writer

[LiveAlertWriter](live_writer.py) accepts one `BurstDecision` at a time. The caller owns the path and must ensure **one writer per log**. Use a separate destination from Replay snapshots. The writer has no interprocess lock. The [Block 1 contract](../configs/README.md#live-to-wazuh-configuration-contract) describes the CLI checks. The Live API still yields decisions to its caller.

This offline example consumes an existing synthetic fixture. Run it from the repository root in Windows PowerShell. It writes only to a new temporary directory and checks visibility while the writer remains open.

```powershell
@'
from pathlib import Path
from uuid import uuid4
from collector.live_writer import LiveAlertWriter
from collector.replay import iter_replay
from detection.burst import ManagementFrameBurstDetector
from detection.config import BurstConfig

log = Path(".tmp") / f"writer-{uuid4().hex}" / "alerts.jsonl"
rule = BurstConfig.from_toml(Path("configs/detection.example.toml"))
detector = ManagementFrameBurstDetector(rule)
source = Path("tests/fixtures/telemetry/management-burst.positive.jsonl")
with LiveAlertWriter(log) as writer:
    for event in iter_replay(source, input_format="telemetry_jsonl"):
        decision = detector.observe(event)
        if decision is not None:
            writer.write(decision)
    assert len(log.read_bytes().splitlines()) == 1
    print("One alert visible before close")
'@ | .\.venv\Scripts\python.exe -B -
```

The writer creates missing parent directories and opens the file for reading and appending. It reads only the final byte of a nonempty log to check for LF. It does not validate historical records. Each new decision passes through [serialize_alert](alerts.py) before any write. The writer appends one unbuffered UTF-8 line with LF and calls `flush()`. Earlier lines remain intact across restarts. A successful return establishes local publication only. Power-loss durability and delivery to the Agent require separate evidence.

| Failure | Behavior and recovery |
| --- | --- |
| Open or tail check fails | Check read and append permissions. Preserve an unterminated file for restricted inspection and resolve the incomplete tail before restarting. The writer never repairs or truncates it. |
| Alert fails schema validation | `AlertOutputError` identifies the failure without printing the record. No bytes from that decision are appended. |
| Short write, write error or flush error | The line may be absent, partial or complete. This writer refuses further writes. Stop and reconcile the tail with downstream evidence before starting a new writer. Never blindly retry. |
| Close fails | A close error raises `AlertOutputError`. During another exception, cleanup logs a safe message and preserves the original failure. |

See the [independent reader and failure tests](../tests/unit/test_live_writer.py). Agent path alignment and private ingestion remain separate [deployment checks](../wazuh/deployment/README.md#live-log-alignment).

## Offline Replay

From the repository root in Windows PowerShell, run the module with a TOML configuration path.

```powershell
$replayConfig = '.\configs\replay.example.toml'
& .\.venv\Scripts\python.exe -m collector.replay --config $replayConfig
```

The sample selects `telemetry_jsonl` and prints `Accepted records: 2`. To replay the recorded fixture, save the following as `configs/replay-recorded.local.toml` and set `$replayConfig` to that path in the command above. Expect `Accepted records: 1`.

```toml
[replay]
input_format = "received_event_jsonl"
input_path = "tests/fixtures/envelopes/received-event.valid.jsonl"
```

`iter_replay(path, input_format=..., clock=...)` yields one received-event v1 envelope per valid line, in file order and without pacing. Both formats preserve `telemetry.uptime_ms`. Bare telemetry samples an aware datetime per valid record and formats it as UTC with millisecond precision and a `Z` suffix. Recorded envelopes retain the exact `received_at` string validated by the schema. Replay keeps record contents in memory. [Replay input contract](../configs/README.md#day-2-replay-input-contract)

`iter_replay(..., on_invalid_line=...)` reports each invalid record to the callback and continues with the next line. Each diagnostic contains the line number and parser error code. Calls without a callback use the module logger. A failure to open or read the input file propagates to the iterator's caller as `OSError`.

The CLI prints skip diagnostics to stderr. At end of file it prints the accepted count and, when nonzero, the rejected count. A clean run exits with `0`. A completed run with rejected lines exits with `1`. File and configuration failures end the run with a nonzero status and a diagnostic before a completed summary is printed.

Default privacy keeps telemetry envelopes in memory with `persist_identifiers = false` or an omitted `[privacy]` section. The configured `collector.output_path` remains inactive for both input formats.

## Local security alert demo

Set `replay.detection_config_path` and `alerts.output_path` to enable local alert output. Either Replay input format feeds the same detector and writer. The writer stamps each decision with host alert creation time in UTC and sets `evidence.bssid` to `null` before validating against security-alert v1. Use a unique output path for concurrent runs that need separate results. [Alert output configuration](../configs/README.md#day-3-replay-alert-output)

Run from the repository root in Windows PowerShell with the project virtual environment. This creates an ignored demo directory and asserts the alert counts and absence of raw telemetry output.

```powershell
$demoRoot = ".tmp/day-3-alert-demo-$([guid]::NewGuid().ToString('N').Substring(0, 8))"
$demoPython = '.\.venv\Scripts\python.exe'
New-Item -ItemType Directory -Path $demoRoot -Force | Out-Null

foreach ($scenario in @('benign', 'positive')) {
    $configPath = "$demoRoot/$scenario.toml"
    $alertPath = "$demoRoot/$scenario.alerts.jsonl"
    $rawPath = "$demoRoot/$scenario.raw.jsonl"
    @"
[replay]
input_format = "telemetry_jsonl"
input_path = "tests/fixtures/telemetry/management-burst.$scenario.jsonl"
detection_config_path = "configs/detection.example.toml"

[alerts]
output_path = "$alertPath"

[collector]
output_path = "$rawPath"
"@ | Set-Content -LiteralPath $configPath -Encoding ascii

    Write-Output $scenario
    & $demoPython -B -m collector.replay --config $configPath
    if ($LASTEXITCODE -ne 0) { throw "Replay failed for $scenario." }
    $expected = if ($scenario -eq 'benign') { 0 } else { 1 }
    $lines = @(Get-Content -LiteralPath $alertPath)
    if ($lines.Count -ne $expected -or (Test-Path -LiteralPath $rawPath)) {
        throw "Unexpected alert count or raw output for $scenario."
    }
}
Get-Content -LiteralPath "$demoRoot/positive.alerts.jsonl"
Write-Output "Output directory $demoRoot"
```

Expect **19 accepted records and 0 alerts** for benign, and **20 accepted records and 1 alert** for positive. The positive line contains `event_count = 20`, `threshold = 20`, `window_ms = 10000`, and `bssid = null`. The alert timestamp varies with the host clock. [Synthetic telemetry fixtures](../tests/fixtures/telemetry/README.md)

Each completed run replaces the alert file, including an empty file for zero alerts. Rejected input lines produce safe diagnostics and exit code `1` after publishing any alerts from the remaining records. A fatal file, configuration, validation, or write error returns a diagnostic and keeps the previous alert file.
