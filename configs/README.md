# Configuration templates

The Replay CLI reads `replay.input_path` and `replay.input_format`. The remaining template settings document the planned runtime configuration. Tests syntax-check all TOML templates.

| Template | Settings |
| --- | --- |
| [Live](live.example.toml) | Serial device, baud rate, read timeout, and the alert output path. |
| [Replay](replay.example.toml) | Explicit input format, project-relative fixture path, pacing, and the alert output path. |
| [Detection](detection.example.toml) | Rule ID, subtype, window, threshold, grouping, cooldown, and severity. |

Copy a template to `configs/<name>.local.toml` for local edits; local files are ignored by Git. Do not insert credentials into tracked files. Paths are portable and will resolve relative to the repository root, not the config file directory. A future CLI must establish the root explicitly when launched elsewhere.

`CHANGE_ME` requires a chosen serial port (the user's current hint is COM4). The serial baud rate must match the future firmware. `max_line_bytes` bounds the planned framing buffer. Prefix `WIDS:` is part of the protocol and is not user-selectable.

Future privacy controls must reject `capture_payload = true`. With `persist_identifiers = false`, do not persist telemetry envelopes (source/destination addresses are required by their schema), and set alert `evidence.bssid` to null before writing. In-memory metadata may be used for grouping. A future explicit, reviewed sanitization mode may permit schema-compatible pseudonyms; it is not implemented here. Offline fixtures contain explicitly synthetic identifiers. An ignore file alone does not sanitize data.

Detection values are examples, not benchmarked defaults. Future validation must require positive thresholds/windows, nonnegative cooldown, known severity/subtypes/grouping fields, and one sensor session per detection state.

## Day 2 Replay input contract

Set `replay.input_path` and `replay.input_format` together. Resolve a relative `input_path` from the repository root. An absolute path can point to a local input file. Use an ignored `configs/*.local.toml` for machine-specific settings.

| `replay.input_format` | Synthetic `replay.input_path` | Handling |
| --- | --- | --- |
| `telemetry_jsonl` | [`tests/fixtures/telemetry/telemetry.valid.jsonl`](../tests/fixtures/telemetry/telemetry.valid.jsonl) | Validate each bare telemetry v1 object. Wrap it in a received-event v1 envelope with the host UTC import time. |
| `received_event_jsonl` | [`tests/fixtures/envelopes/received-event.valid.jsonl`](../tests/fixtures/envelopes/received-event.valid.jsonl) | Validate each received-event v1 envelope, including nested telemetry. Preserve its recorded `received_at`. |

Each Day 2 format contains one UTF-8 JSON object per line, with no `WIDS:` prefix. Select the format explicitly and reject missing or unsupported format values. `serial_text` is reserved for a later adapter. [Data flow and schema references](../docs/ARCHITECTURE.md#verified-parser-and-replay)

Use `ordering = "file"` to process records in line order. Equal or decreasing `uptime_ms` values keep their original positions. With `pace = "as_fast_as_possible"`, there is no delay between records. `clock = "sensor_uptime"` describes the time source for future detection windows. Both formats preserve `telemetry.uptime_ms`. When Replay creates an envelope for bare telemetry, its `received_at` uses UTC with three fractional digits and a `Z` suffix.

Replay keeps envelopes in memory under the default privacy policy, including when `persist_identifiers = false` is set explicitly. The CLI reports counts and safe line diagnostics. `collector.output_path` remains inactive for either format.
