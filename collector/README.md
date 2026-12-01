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
