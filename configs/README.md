# Configuration templates

The Replay CLI reads `replay.input_path` and `replay.input_format`. A configured `replay.detection_config_path` also enables local alert output. The detector reads the `[management_frame_burst]` table from the selected TOML file. Tests syntax-check all TOML templates.

| Template | Settings |
| --- | --- |
| [Live](live.example.toml) | Serial device, baud rate, read timeout, and the alert output path. |
| [Replay](replay.example.toml) | Explicit input format, project-relative fixture path, pacing, and the alert output path. |
| [Detection](detection.example.toml) | Rule ID, subtype, window, threshold, grouping, cooldown, and severity. |

Copy a template to `configs/<name>.local.toml` for local edits; local files are ignored by Git. Do not insert credentials into tracked files. Paths are portable and will resolve relative to the repository root, not the config file directory. A future CLI must establish the root explicitly when launched elsewhere.

`CHANGE_ME` requires a chosen serial port (the user's current hint is COM4). The serial baud rate must match the future firmware. `max_line_bytes` bounds the planned framing buffer. Prefix `WIDS:` is part of the protocol and is not user-selectable.

Replay alert output requires `persist_identifiers = false` and `capture_payload = false`, which are the defaults when omitted. The writer sets `evidence.bssid` to `null`. The detector may use BSSID in memory for grouping. Offline fixtures contain synthetic identifiers. Future identifier retention requires a reviewed sanitization policy.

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

Each Day 2 format contains one UTF-8 JSON object per line, with no `WIDS:` prefix. Select the format explicitly and reject missing or unsupported format values. `serial_text` is reserved for a later adapter. [Data flow and schema references](../docs/ARCHITECTURE.md#verified-parser-and-replay)

Use `ordering = "file"` to process records in line order. Equal or decreasing `uptime_ms` values keep their original positions. With `pace = "as_fast_as_possible"`, there is no delay between records. `clock = "sensor_uptime"` describes the time source for future detection windows. Both formats preserve `telemetry.uptime_ms`. When Replay creates an envelope for bare telemetry, its `received_at` uses UTC with three fractional digits and a `Z` suffix.

Replay keeps envelopes in memory under the default privacy policy, including when `persist_identifiers = false` is set explicitly. The CLI reports counts and safe line diagnostics. `collector.output_path` remains inactive for either format.

## Day 3 Replay alert output

| Setting | Effect |
| --- | --- |
| `replay.detection_config_path` | Enable detection and name the TOML rule file. Omit for count-only Replay. |
| `alerts.output_path` | JSONL alert destination, required when detection is configured. Use a path distinct from the input, Replay TOML, and detector TOML. |
| `privacy.persist_identifiers`, `privacy.capture_payload` | Omit or set to `false` for alert export. |

Paths are absolute or relative to the repository root. Replay creates the output parent directory when needed, stages the result there, and replaces the destination when reading completes. Each output path holds one run's snapshot. A run that skips invalid input lines publishes its valid alerts and exits `1`. Fatal errors preserve previous output. [PowerShell demo](../collector/README.md#local-security-alert-demo)
