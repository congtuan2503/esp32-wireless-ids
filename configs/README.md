# Configuration templates

The Replay CLI reads `replay.input_path` and `replay.input_format`. A configured `replay.detection_config_path` also enables local alert output. The detector reads the `[management_frame_burst]` table from the selected TOML file. Contract tests syntax-check the Live, Replay and detection templates.

| Template | Settings |
| --- | --- |
| [Live](live.example.toml) | Serial and framing settings plus the [runner contract](#live-to-wazuh-configuration-contract) for the detector and watched log. |
| [Replay](replay.example.toml) | Explicit input format, fixture path, optional rule file and alert snapshot path. |
| [Detection](detection.example.toml) | Rule ID, subtype, window, threshold, grouping, cooldown, and severity. |
| [Benchmark](benchmark.example.toml) | G05 design only. Five synthetic workloads, timing protocol and Balanced targets. No CLI consumes this template yet. |

Use the [design checks](../docs/benchmarks/performance-design.md#design-checks-on-windows) for the benchmark template. Its rule expectations must match the detection template. Keep the approved baseline unchanged when exploring alternatives.

Copy a template to `configs/<name>.local.toml` for local edits; local files are ignored by Git. Do not insert credentials into tracked files. In a source checkout, the shell working directory determines the relative `--config` path. Replay resolves relative input, detector and alert paths inside TOML from the repository root, even when the TOML lives elsewhere. [Replay path handling](../collector/replay.py)

Replay alert output requires `persist_identifiers = false` and `capture_payload = false`, which are the defaults when omitted. The writer sets `evidence.bssid` to `null`. The detector may use BSSID in memory for grouping. Offline fixtures contain synthetic identifiers. Future identifier retention requires a reviewed sanitization policy.

## Day 4 Live serial configuration

The [Live template](live.example.toml) supplies serial settings and `collector.max_line_bytes` to `LiveSettings.from_toml`. The Python caller selects the API and passes a rule to `iter_live_decisions`. The template’s mode, sensor ID, privacy and output fields do not start a service, override incoming IDs or write files. `WIDS:` is a fixed wire prefix. [Framing and reconnect examples](../docs/ARCHITECTURE.md#live-serial-adapter-contract)

| Setting | Template value | Meaning |
| --- | --- | --- |
| `serial.port` | `"CHANGE_ME"` | Replace the placeholder with the selected port in local configuration. Reconnect uses the same configured port. |
| `serial.baudrate` | `115200` | Positive integer. Match the device's UART baud rate. |
| `serial.timeout_seconds` | `1.0` | Positive finite read timeout in seconds. A timeout leaves any partial line in the current connection's buffer. |
| `collector.max_line_bytes` | `4096` | Positive integer limit on bytes before the terminator, including the five-byte `WIDS:` prefix for telemetry. LF and CRLF are both excluded. A line at the limit can reach the parser. |
| `serial.reconnect_attempts` | `3` | Nonnegative integer count of reopen attempts after a disconnect. `0` ends the run on disconnect. An initial open failure ends the run immediately. |
| `serial.reconnect_delay_seconds` | `1.0` | Nonnegative finite wait in seconds before each reopen attempt. |

Reject an empty port, the unresolved `CHANGE_ME` placeholder, or values outside these constraints before opening the serial port. Report configuration errors without echoing input values.

## Live-to-Wazuh configuration contract

[LiveConfig.from_toml](../collector/live_config.py) validates a single Live document and loads the referenced rule before opening Serial or creating the log. The [foreground CLI](../collector/README.md#live-cli) adds `--check-config` for offline checks. The standalone [LiveSettings.from_toml](../collector/live.py) API still validates just the adapter fields. Editing TOML does not start collection or update the Agent.

| Field | Contract for the runner |
| --- | --- |
| `collector.mode` | Require the string `"live"`. |
| `collector.max_line_bytes`, `serial.*` | Apply the existing Live settings checks, including the port placeholder and retry bounds. |
| `collector.detection_config_path` | Required path to a readable rule TOML. Validate with [BurstConfig.from_toml](../detection/config.py). For F07 use the enabled [sample rule](detection.example.toml) with the [Manager mapping](../wazuh/rules/README.md#matching-and-alert-level). |
| `alerts.output_path` | The only Live alert destination. Choose a local JSONL file with a writable parent and read/append access for the collector. Preserve existing lines. Use one writer and give the Agent read access. |
| `alerts.protected_paths` | Optional array of additional local inputs or Replay snapshots. Relative paths use the same repository root. A destination matching any listed path is rejected. |
| `privacy.persist_identifiers`, `privacy.capture_payload` | Both keys must be present and set to boolean `false`. Keep raw telemetry in memory. Reuse the [alert serializer](../collector/alerts.py) to omit source and destination MACs and set `evidence.bssid` to null. |
| `collector.sensor_id`, `collector.output_path` | Legacy template values. Do not override the received sensor ID or create a raw telemetry file. |

### Path and ownership checks

1. Resolve the Live TOML argument from the calling directory. Resolve relative rule and alert paths from the **repository root** in this checkout, even for a TOML stored elsewhere. Accept fully qualified local paths. Use forward slashes or TOML literal strings for Windows paths.
2. Reject empty, NUL-containing or partially qualified paths such as `C:alerts.jsonl`. Reject a directory as the alert file. Compare normalized absolute paths, resolving aliases and checking file identity for existing files. Reject an alert destination that aliases the Live TOML, detector TOML, a known input or a known Replay snapshot. The loader protects the Live and detector TOMLs, the inactive collector output if configured, the bundled fixture directory, the stock `logs/replayed-security-alerts.jsonl` snapshot and the paths in `alerts.protected_paths`. Add custom Replay destinations explicitly. Fail safely if a comparison cannot be made. Report the field and reason without logging file contents or local values.
3. Check the [Agent location](../wazuh/deployment/README.md#live-log-alignment) separately. The Live TOML cannot discover arbitrary Replay jobs or the installed Agent configuration. Reserve the Live log exclusively and check other producers before deployment. Never point the Replay snapshot writer at that file.

### Examples for review

Start with a full copy of [live.example.toml](live.example.toml) in ignored `configs/live.local.toml`. The following are edits to existing keys. The simulated port is for offline review only. The output example assumes the Agent uses the Day 6 example location.

```toml
[serial]
port = "COM97"

[alerts]
output_path = ".tmp/day-6-block-1/esp32-wids.jsonl"
```

Keep the other keys from the template. For another installation, select the verified port and the actual watched path. The example above and the template's `logs/security-alerts.jsonl` are alternatives. Neither path proves an Agent is watching it.

| Change to the full example | Expected outcome |
| --- | --- |
| Port remains `"CHANGE_ME"` or timeout is zero | Existing adapter rejects the settings before opening a port. |
| Mode is `"replay"`, rule file is missing or detector TOML is invalid | The runner rejects startup with code `2`. |
| Either privacy key is missing, `true`, `0` or `"false"` | The runner rejects startup with code `2`. |
| Destination resolves to the detector TOML, Live TOML or a known Replay snapshot such as `logs/replayed-security-alerts.jsonl` | Block 3 runner must reject the collision before writing. |
| Valid destination differs from the Agent location or the service cannot read it | Deployment check fails. Correct local settings or access before verifying ingestion. |

## Day 3 detection configuration

The [detection template](detection.example.toml) uses illustrative values. `BurstConfig.from_toml(path)` validates the table before processing input. It rejects missing and unknown settings in the table and raises `BurstConfigError` with a safe diagnostic. The [`management_frame_burst` contract](../detection/README.md#management_frame_burst-contract) defines the decisions those settings control.

| Setting | Valid value and effect |
| --- | --- |
| `threshold`, `window_ms` | TOML integers from `1` through `9007199254740991`, matching the alert schema bounds. `threshold` is the minimum count and `window_ms` is the sliding window width in milliseconds. |
| `cooldown_ms` | Nonnegative TOML integer. `0` permits an alert on every eligible event at or above threshold. Positive values suppress repeat alerts for the group while its window continues to count events. |
| `group_by` | Array of unique field names. `sensor_id` and `frame_subtype` are required. `bssid` is the only optional field. Include it for per-BSSID windows or omit it to combine BSSIDs within each sensor and subtype. An input `null` BSSID is excluded from the count only when `bssid` is a key field. |
| `subtypes` | Nonempty array selecting supported burst subtypes (`deauthentication`, `disassociation`). |
| `enabled`, `rule_id`, `event_type`, `severity` | `enabled` is a TOML boolean. The other three fields follow the [alert schema](../schemas/security-alert-v1.schema.json). |

## Day 2 Replay input contract

Set `replay.input_path` and `replay.input_format` together. Resolve a relative `input_path` from the repository root. An absolute path can point to a local input file. Use an ignored `configs/*.local.toml` for machine-specific settings.

| `replay.input_format` | Synthetic `replay.input_path` | Handling |
| --- | --- | --- |
| `telemetry_jsonl` | [`tests/fixtures/telemetry/telemetry.valid.jsonl`](../tests/fixtures/telemetry/telemetry.valid.jsonl) | Validate each bare telemetry v1 object. Wrap it in a received-event v1 envelope with the host UTC import time. |
| `received_event_jsonl` | [`tests/fixtures/envelopes/received-event.valid.jsonl`](../tests/fixtures/envelopes/received-event.valid.jsonl) | Validate each received-event v1 envelope, including nested telemetry. Preserve its recorded `received_at`. |

Each format contains one UTF-8 JSON object per line, with no `WIDS:` prefix. Select the format explicitly and reject missing or unsupported format values. The CLI rejects `serial_text`. [Data flow and schema references](../docs/ARCHITECTURE.md#verified-parser-and-replay)

Replay always reads in file order without delays. The template values `ordering`, `pace` and `clock` describe fixed behavior. Changing them does not sort, pace or retime the stream. The detector uses `telemetry.uptime_ms`. A decrease starts a new session for that sensor. Both formats preserve uptime. Bare telemetry receives host UTC at import with millisecond precision. The `[collector]` settings in the Replay template do not set a byte limit or override sensor IDs.

Replay keeps envelopes in memory under the default privacy policy, including when `persist_identifiers = false` is set explicitly. The CLI reports counts and safe line diagnostics. `collector.output_path` remains inactive for either format.

## Day 3 Replay alert output

| Setting | Effect |
| --- | --- |
| `replay.detection_config_path` | Enable detection and name the TOML rule file. Omit for count-only Replay. |
| `alerts.output_path` | JSONL alert destination, required when detection is configured. Use a path distinct from the input, Replay TOML, and detector TOML. |
| `privacy.persist_identifiers`, `privacy.capture_payload` | Omit or set to `false` for alert export. |

Paths are absolute or relative to the repository root. Replay creates the output parent directory when needed, stages the result there, and replaces the destination when reading completes. Each output path holds one run's snapshot. A run that skips invalid input lines publishes its valid alerts and exits `1`. Fatal errors preserve previous output. [PowerShell demo](../collector/README.md#local-security-alert-demo)
