# Configuration templates

These TOML files describe future settings. No config loader, input adapter, detection rule, or output writer is implemented in Task 1. Templates are syntax-checked in tests; that does not prove runtime enforcement.

| Template | Settings |
| --- | --- |
| [Live](live.example.toml) | Serial device, baud rate, read timeout, and the alert output path. |
| [Replay](replay.example.toml) | Explicit input format, project-relative fixture path, pacing, and the alert output path. |
| [Detection](detection.example.toml) | Rule ID, subtype, window, threshold, grouping, cooldown, and severity. |

Copy a template to `configs/<name>.local.toml` for local edits; local files are ignored by Git. Do not insert credentials into tracked files. Paths are portable and will resolve relative to the repository root, not the config file directory. A future CLI must establish the root explicitly when launched elsewhere.

`CHANGE_ME` requires a chosen serial port (the user's current hint is COM4). The serial baud rate must match the future firmware. `max_line_bytes` bounds the planned framing buffer. Prefix `WIDS:` is part of the protocol and is not user-selectable.

Future privacy controls must reject `capture_payload = true`. With `persist_identifiers = false`, do not persist telemetry envelopes (source/destination addresses are required by their schema), and set alert `evidence.bssid` to null before writing. In-memory metadata may be used for grouping. A future explicit, reviewed sanitization mode may permit schema-compatible pseudonyms; it is not implemented here. Offline fixtures contain explicitly synthetic identifiers. An ignore file alone does not sanitize data.

Replay inputs will select an explicit format. The sample uses bare `telemetry_jsonl` and no pacing. `received_event_jsonl` preserves the recorded `received_at`, and `serial_text` uses the `WIDS:` framing of live input. See [architecture](../docs/ARCHITECTURE.md) and the [fixture index](../tests/fixtures/README.md).

Detection values are examples, not benchmarked defaults. Future validation must require positive thresholds/windows, nonnegative cooldown, known severity/subtypes/grouping fields, and one sensor session per detection state.
