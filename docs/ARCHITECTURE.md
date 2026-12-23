# ESP32-WIDS Architecture and Data Contracts

The Live CLI receives prefixed Serial records and the Replay CLI reads synthetic or sanitized JSONL. Both use the same telemetry contract and detector. The [physical run](PROGRESS.md#live-to-wazuh-block-4-offline-verification) verified 129 records from the ESP32. A separate [F07 run](evidence/live-to-wazuh-f07.md) used simulated Serial and verified automatic publication through the private Dashboard.

## Components and ownership

| Component | Responsibility | Current state |
| --- | --- | --- |
| `firmware/` | Observe allowed management frames and emit minimal metadata. | Passive receiver and UART serializer implemented. [One lab beacon verified on the physical ESP32](PROGRESS.md#december-5-physical-live-lab-run). |
| `collector/` | Frame and validate inputs, attach host reception time and publish alerts. | The [Live CLI](../collector/README.md#live-cli) appends each validated decision. Replay publishes a snapshot after reading the input. |
| `schemas/` | Versioned contracts and offline schema validator construction. | Implemented and unit-tested. |
| `detection/` | Count eligible events per group and return burst decisions. | Burst detector returns in-memory decisions. |
| `configs/` | Portable Live, Replay and detection templates. | Live validates Serial, rule, privacy and output settings. Replay supports optional alert export. |
| `wazuh/` | Host log collection, manager rules, and deployment documentation. | [Windows Agent profile](../wazuh/deployment/README.md), [Manager rule](../wazuh/rules/README.md) and [SOC playbooks](playbooks/README.md) are available. |
| [`tests/fixtures/`](../tests/fixtures/README.md) | Synthetic examples grouped by telemetry, envelope, alert, and serial format. | Implemented. |

## Verified parser and Replay

The paths use the same strict decoder and choose the schema from the configured input format. The progress log records the runtime checks for both formats. [Replay verification](PROGRESS.md#day-2-recorded-envelope-replay)

```mermaid
flowchart TD
    Replay["Read JSONL in file order"] --> Decode["Strict UTF-8 and JSON decoding"]
    Decode -->|telemetry_jsonl| Telemetry["Validate telemetry v1"]
    Decode -->|received_event_jsonl| Recorded["Validate envelope v1 and nested telemetry"]
    Telemetry -->|Valid| Import["Wrap with import time in UTC"]
    Recorded -->|Valid| Preserve["Preserve recorded received_at"]
    Import --> Output["Received-event envelopes in memory"]
    Preserve --> Output
    Decode -->|Invalid| Error["Safe reason code and line number"]
    Telemetry -->|Invalid| Error
    Recorded -->|Invalid| Error
    Error -->|Skip record| Replay
```

- The `telemetry_jsonl` adapter passes one bare record at a time to `parse_telemetry`. It samples an injectable clock for UTC import time and preserves sensor `uptime_ms`. [Bare telemetry fixture](../tests/fixtures/telemetry/telemetry.valid.jsonl)
- For `received_event_jsonl`, `parse_received_event` decodes the complete envelope and validates it with the envelope schema. The schema references telemetry v1 for the nested object. The parsed envelope retains its recorded `received_at`. [Recorded envelope fixture](../tests/fixtures/envelopes/received-event.valid.jsonl) · [Envelope schema](../schemas/received-event-v1.schema.json)
- Both formats preserve file order and keep envelopes in memory. A malformed record yields a safe diagnostic with its line number, then the adapter reads the next line. File I/O failures propagate to the caller and stop replay. [Replay template](../configs/replay.example.toml)

The [Day 2 acceptance evidence](PROGRESS.md#day-2-exit-evidence) covers both formats, time behavior, malformed input, file errors, and default privacy. The [offline detector API](../detection/README.md#offline-prototype) consumes these envelopes. Opt-in Replay runs publish each completed run's validated alerts as a local JSONL snapshot. [Local alert demo](../collector/README.md#local-security-alert-demo)

## Architecture diagram

```mermaid
flowchart TD
    Sensor["ESP32 metadata FIFO"] -->|UART| Live["Live API"]
    Live -->|No prefix| Ignore["Discard debug line"]
    Live -->|Strip WIDS:| Parse["Strict JSON and schema validation"]
    File["JSONL in file order"] --> Replay["Replay CLI"]
    Replay --> Parse
    Parse -->|Invalid| Reject["Report a safe reason"]
    Parse -->|Valid| Envelope["ReceivedEvent in memory"]
    Envelope -->|Replay without rule| Count["Report counts"]
    Envelope -->|Detection enabled| Engine["Group by sensor and subtype, optionally BSSID"]
    Engine -->|Threshold reached outside cooldown| Decision["BurstDecision"]
    Decision -->|Live CLI| LiveWriter["Redact, validate and flush each alert"]
    LiveWriter -->|Append| Log["Watched file on Windows"]
    Decision -->|Replay| Writer["Filter identifiers and validate alert v1"]
    Writer --> Snapshot["Replace JSONL snapshot at completion"]
    Snapshot -.->|Manual Replay demo only| Log
    Log --> Agent["Wazuh Agent"]
    Agent --> Manager["Manager rule 110100"]
    Manager --> SOC["Indexer and private Dashboard"]
```

The detector runs in `iter_live_decisions` or when Replay selects a rule. The Live API returns decisions to the caller. The foreground runner sends them to the [continuous writer](../collector/README.md#continuous-live-alert-writer). Both publication modes reuse the alert serializer. [Integration tests](../tests/integration/test_live_offline.py) compare the outputs. Raw event persistence is inactive.

Replay writes a snapshot even when it contains zero lines. The dashed edge is a [separate lab publishing step](../wazuh/deployment/README.md#publish-a-synthetic-alert). The operator appends the validated positive line to a distinct file watched by the Agent. Confirm the [rule mapping](../wazuh/rules/README.md#matching-and-alert-level) in the Manager and Dashboard. Use the [recovery playbook](playbooks/wazuh-ingestion-recovery.md) to investigate missing events.

## Firmware wire framing

UTF-8 serial output uses exactly one event per LF-terminated line. The adapter also accepts CRLF. The exact ASCII prefix `WIDS:` begins at byte zero, as in this synthetic record.

```text
WIDS:{"schema_version":"1.0","sensor_id":"lab-sensor-01","uptime_ms":1200,"channel":6,"rssi":-47,"frame_subtype":"deauthentication","src_mac":"02:00:00:00:00:01","dst_mac":"ff:ff:ff:ff:ff:ff","bssid":"02:00:00:00:00:01"}
```

The [serial fixtures](../tests/fixtures/serial/README.md) contain valid and invalid wire examples. The [Live serial adapter contract](#live-serial-adapter-contract) defines how the host handles these records.

The ESP32 receiver filters management frames on one configured 2.4 GHz primary channel and checks the configured lab BSSID before making a metadata copy. A short header, an unsupported subtype, an RX error, and a BSSID mismatch are discarded. Wildcard and unassigned BSSIDs are outside this sensor scope. `uptime_ms` comes from the sensor clock when the callback handles the frame. A bounded FIFO passes metadata by value to the application task. At capacity the newest event is dropped and counted. The application task builds each LF-terminated line before writing to the UART console. Loss counters appear as non-prefixed diagnostics.

The default firmware configuration leaves RF off. Coverage follows the selected channel and BSSID. The receiver filters on the declared frame address, with transmitter authenticity unverified. See the [threat model](THREAT_MODEL.md) for visibility limits and the [firmware guide](../firmware/README.md#offline-sensor-checks) for synthetic verification.

## Live serial adapter contract

The [Live API](../collector/README.md#live-serial-adapter) implements this contract. [Simulated serial tests](../tests/unit/test_live.py) exercise framing, failures and reconnect behavior. [Configuration settings](../configs/README.md#day-4-live-serial-configuration)

### Framing and validation

- Process bytes in receive order. An empty read after a timeout leaves any partial line in the current connection's buffer. Only LF completes a line. Remove LF and the immediately preceding CR, when present.
- Apply `collector.max_line_bytes` before JSON decoding. Count bytes between terminators, including `WIDS:` and all JSON bytes. Exclude LF or CRLF. A CR at the limit can remain pending until the next byte determines whether it belongs to a CRLF terminator. When a line exceeds the limit, discard bytes through its LF, then continue with any remaining bytes from the same read.
- Ignore blank and non-prefixed lines, including lines with leading spaces or an embedded `WIDS:`. Keep diagnostics free of debug text and record contents. Count an oversized telemetry line once, and use safe reason codes or counters for parser and transport failures.
- When a complete, in-limit prefixed line arrives, sample aware host UTC before validation. Remove exactly one `WIDS:` and pass the remaining bytes to `collector.parser.parse_telemetry`. If validation succeeds, attach `received_at` in a separate `ReceivedEvent`, keep `telemetry.uptime_ms` as received and pass the envelope to the shared detector. See the [parser error codes](../collector/README.md).

### Connection lifecycle

The following reconnect policy applies to `iter_live_decisions`. The single-connection `iter_live` iterator reports read failures directly. Validate the documented [Live serial settings](../configs/README.md#day-4-live-serial-configuration) before opening the port. Open the configured port with the configured baud rate and read timeout. If the initial open fails, report an I/O failure and end the run. After a read indicates a transport failure, close the port and clear the framing buffer, any state for discarding an oversized line, and the detector's windows and cooldowns for the connection. Reopen the same configured port. Wait `serial.reconnect_delay_seconds` before each of up to `serial.reconnect_attempts` reopen attempts. A successful reopen starts a fresh session. If retries are disabled or exhausted, end the run with an I/O failure. An operator stop such as Ctrl+C cancels pending retries, discards incomplete input, and closes any open port.

```mermaid
flowchart TD
    Read["Read serial bytes or process bytes already read"] --> Frame{"Framing outcome"}
    Frame -->|"Incomplete line or timeout"| Keep["Keep partial bytes for this connection"]
    Keep --> Read
    Frame -->|"Over limit"| Discard["Discard through LF and resume framing"]
    Discard --> Read
    Frame -->|"Complete line"| Prefix{"WIDS: at byte zero?"}
    Prefix -->|"No"| Read
    Prefix -->|"Yes"| Parse["Sample UTC and call the shared parser"]
    Parse -->|"Valid"| Event["Pass ReceivedEvent to the detector"]
    Event --> Read
    Parse -->|"Invalid"| Reason["Report a safe error code"]
    Reason --> Read
    Read -->|"Transport failure"| Reset["Close port and clear framing and detector state"]
    Reset --> Retry["Retry the configured port within the attempt limit"]
    Retry -->|"Reopened"| Read
    Retry -->|"Disabled or exhausted"| Stop["End with I/O failure"]
```

### Expected outcomes for simulated serial input

Use synthetic telemetry from the [serial fixtures](../tests/fixtures/serial/README.md). For a framing boundary case, set the line limit to the fixture's byte length before the terminator and add one whitespace byte after its JSON to produce a valid JSON body one byte over the limit.

Use an injected clock for reception timestamps and a fake wait for reconnect delays. Where a scenario checks diagnostics, verify that synthetic input text and exception messages are absent.

| Input or condition | Expected outcome |
| --- | --- |
| Valid `WIDS:` record with LF or CRLF | Sample the injected UTC clock before calling the parser. Emit one `ReceivedEvent` with that time and unchanged telemetry. |
| Prefix split across reads with an empty timeout read between them | Retain the partial prefix in the same connection without reopening the port. Emit one event when the valid line completes. |
| One read contains two valid complete lines and the start of a third | Emit two events in receive order with one UTC sample per line. Emit the third only after its LF arrives. |
| Blank line, debug line, leading space, or embedded `WIDS:` | Ignore the line without sampling UTC or calling the parser. Continue framing the stream. |
| Prefixed invalid JSON or schema-invalid JSON followed by a valid line | Sample UTC before parsing each line. Report the shared parser's safe error code for the invalid line. Emit only the valid line's event. |
| Valid line exactly at the limit, with the CR and LF split across reads | Emit one event after LF. The CRLF bytes do not consume the line budget. |
| At the byte limit, a pending CR is followed by a non-LF byte | The CR counts toward the line. Discard through the next LF and count one oversized telemetry line. |
| Prefixed line one byte over the limit, followed by a valid line in the same read | Count one oversized line and emit the following valid event. |
| A prefixed line exceeds the limit in UTF-8 bytes while its character count is within it | Discard as oversized before sampling UTC or calling the parser. |
| Oversized debug line followed by a valid prefixed line | Discard the debug line without exposing its contents or counting it as rejected telemetry. Emit the following valid event. |
| Oversized prefixed line with an empty timeout read and a second `WIDS:` before its LF | Keep discarding through LF across the timeout. Count one oversized line and resume framing at the next line. |
| Unresolved port placeholder or invalid timeout, line limit, or retry value | Report a safe configuration error before trying to open the port. |
| Initial open fails | Report the open failure and end the run with zero reopen attempts. |
| Transport fails mid-line and the port reopens on the second attempt | Default settings wait one second before each of two attempts. The new session starts with empty framing state and detector windows and cooldowns, including when sensor uptime increases. |
| Transport fails while the adapter is discarding an oversized line | A successful reopen clears discard state so the new session's first complete valid line is accepted. |
| Reconnect between increasing uptimes with an active window and cooldown | With threshold `3`, window `1000 ms`, and cooldown `1000 ms`, feed `100`, `400`, `600 ms` before reconnect and `700`, `800`, `900 ms` after it for the same sensor and group. Expect decisions only at `600` and `900 ms`, each with a count of `3`. |
| Transport fails and reopen attempts all fail | Default settings wait one second before each of exactly three attempts, then end with an I/O failure. |
| Non-default port, baud rate, read timeout, and retry policy | Both initial open and reopen use the configured serial settings. A policy of one attempt with a `0.25` second delay waits once for that duration, then tries once and ends with an I/O failure if the reopen fails. |
| Transport fails with `reconnect_attempts = 0` | End with an I/O failure without scheduling a reopen. |
| Ctrl+C with a partial line in the buffer | End the run and close the port. Discard the partial line without emitting an event or scheduling a reopen. |
| Ctrl+C while waiting to reconnect | Cancel the next reopen and end the run with the port closed. |

## Telemetry contract 1.0

Schema: [telemetry-v1.schema.json](../schemas/telemetry-v1.schema.json). All nine fields are required; additional fields are rejected.

| Field | JSON type | Contract |
| --- | --- | --- |
| `schema_version` | string | Exactly `"1.0"`; not a JSON number. |
| `sensor_id` | string | 1–64 ASCII letters/digits/underscore/hyphen, beginning with a letter/digit. Use a configured logical ID, not the device MAC. |
| `uptime_ms` | integer | 0–9007199254740991 milliseconds since boot. Use a 64-bit firmware source; no Unix epoch interpretation. Upper bound preserves exact integer interoperability. |
| `channel` | integer | 1–14, describing the 2.4 GHz channel observed. This schema range does not authorize channel operation; local regulation and device settings constrain actual use. |
| `rssi` | integer | -127–0 dBm, an intentionally bounded metadata contract. |
| `frame_subtype` | string enum | Supported management subtype names listed in the schema. Unknown/reserved subtypes and data/control frames are outside v1. |
| `src_mac` | string | Exactly six lowercase hexadecimal octets separated by colons. Required source address; reject incomplete headers. |
| `dst_mac` | string | Same encoding; broadcast is valid. |
| `bssid` | string or null | Same encoding; explicit null only where a BSSID is not semantically applicable. A missing field is invalid. |

`integer` has JSON Schema mathematical semantics: `6.0` is an integer value, while `6.5`, `true`, and `"6"` are not. Firmware should serialize counters as integer literals. Source/destination/BSSID interpretation must follow frame semantics rather than assuming every address is an AP identity.

No payload, SSID, credentials, raw frame, or arbitrary extensions are allowed. A new field or changed bound requires a new contract version and consumer compatibility review; do not silently mutate an accepted version. Telemetry, envelopes, and alerts have separately identified schemas even though they initially all use version `1.0`.

## Host reception time and event envelope

Schema: [received-event-v1.schema.json](../schemas/received-event-v1.schema.json).

```json
{
  "schema_version": "1.0",
  "received_at": "2026-10-27T02:00:00.000Z",
  "telemetry": {
    "schema_version": "1.0",
    "sensor_id": "lab-sensor-01",
    "uptime_ms": 1200,
    "channel": 6,
    "rssi": -47,
    "frame_subtype": "deauthentication",
    "src_mac": "02:00:00:00:00:01",
    "dst_mac": "ff:ff:ff:ff:ff:ff",
    "bssid": "02:00:00:00:00:01"
  }
}
```

The [host clock helper](../collector/timestamps.py) requires an aware datetime and normalizes it to UTC with exactly three fractional digits and an uppercase `Z`. Live samples receipt time before parsing each complete candidate. Serial buffering and clock synchronization limit its accuracy. Recorded envelopes keep their original UTC timestamps.

Detection windows use sensor `uptime_ms` within a sensor session in both modes. Host wall-clock corrections must not change window membership. A lower uptime conservatively begins a new session and clears detection windows/cooldowns; reconnect also clears state. Preserve file order; do not silently reorder replay. Equal uptime is allowed. Without boot IDs or sequence numbers, reboot versus out-of-order data and duplicate frames cannot be distinguished reliably. Record that limitation rather than claiming exact deduplication or cross-sensor time correlation. Use host monotonic time only for operational timeouts and pacing.

## Live and Replay Mode design

| Aspect | Live Mode | Replay Mode |
| --- | --- | --- |
| Input | Configurable serial port and baud rate. | File with explicit format, no serial dependency. |
| Framing | Exact `WIDS:` prefix; ignore debug lines. | `telemetry_jsonl`: bare telemetry; `received_event_jsonl`: host envelopes. Both require unprefixed JSONL. The CLI rejects `serial_text`. |
| Validation | Shared telemetry validator. | Same telemetry validator, plus envelope validation where applicable. |
| UTC reception | Sample aware host UTC on each complete record. | Preserve recorded `received_at`; bare telemetry gets UTC at import. |
| Rule time | Sensor uptime within session. | Same uptime/session policy, independent of replay speed. |
| Ordering | Receive order; clear state on reconnect/lower uptime. | File order; lower uptime clears state as a session boundary. |
| Pacing | Input arrival rate. | No artificial delays. File order and pacing are fixed. |
| Alert publication | Append and flush each alert while running. | Replace the separate snapshot at completion when detection is enabled. |
| Error reporting | Safe rejection callback or logger and [bounded reconnect](#connection-lifecycle). | Skip invalid records with a safe reason and line number. Stop on file I/O errors. |

The Replay runner preserves file order in both formats. Bare records receive UTC import time, while recorded envelopes retain reception timestamps. The detector uses sensor uptime for decisions. [Parity tests](../tests/unit/test_live.py) compare decisions and alert output with controlled clocks.

## Security alert contract 1.0

Schema: [security-alert-v1.schema.json](../schemas/security-alert-v1.schema.json).

| Field | JSON type | Contract |
| --- | --- | --- |
| `project` | string | Exactly `ESP32-WIDS`. |
| `schema_version` | string | Exactly `1.0`. |
| `rule_id` | string | `WIDS-` followed by 1–48 uppercase letters, digits, underscores, or hyphens. |
| `event_type` | string enum | `management_frame_burst` in this initial contract. |
| `sensor_id` | string | Same logical ID contract as telemetry. |
| `severity` | string enum | `low`, `medium`, `high`, or `critical`. The [lab rule](../wazuh/rules/README.md) maps matching `medium` bursts to level `7`. |
| `timestamp` | string | Host alert creation UTC, same canonical millisecond format as `received_at`. |
| `evidence` | object | Closed metadata-only structure described below. |

All evidence fields are required: `frame_subtype` (`deauthentication` or `disassociation`), `event_count`, `threshold`, `window_ms` (positive safe integers), and `bssid` (canonical MAC string or null). No arbitrary dictionaries, payloads, or free-text messages are accepted. Structural validation does not prove `event_count >= threshold`, window consistency, sensor authenticity, or correct severity. [Detector tests](../tests/unit/test_detection.py) check counting and suppression. [Alert tests](../tests/unit/test_alerts.py) verify the mapping.

The [alert sample](../tests/fixtures/alerts/alert.valid.json) was generated as a synthetic fixture for schema validation.

## Validation and privacy boundaries

Schemas use Draft 2020-12. `schemas.validator_for(...)` loads bundled resources through `importlib.resources` and registers URN references locally, without fetching schemas. It enables `FormatChecker`, because `format` alone is not an enforced date-time assertion in the default Python validator. Canonical timestamp patterns and actual calendar checks are both needed.

The closed schemas allow only declared fields. With the default `persist_identifiers = false`, Replay keeps telemetry envelopes in memory and writes alerts with `evidence.bssid` set to `null`. The writer builds the privacy-filtered object from detector decisions and validates it before staging the JSONL line. Telemetry persistence or identifier retention requires a separately reviewed, schema-compatible sanitization policy. Tests use synthetic addresses only.

## References

- [JSON Schema validation vocabulary](https://json-schema.org/draft/2020-12/json-schema-validation).
- [Python jsonschema validation and format checking](https://python-jsonschema.readthedocs.io/en/stable/validate/).
- [Local schema referencing](https://python-jsonschema.readthedocs.io/en/stable/referencing/).
- [ESP-IDF build system](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-guides/build-system.html).
