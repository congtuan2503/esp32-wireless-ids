# ESP32-WIDS Architecture and Data Contracts

The versioned schemas, validation helpers, and shared telemetry parser are implemented. The adapter, detection, and Wazuh flows below describe the target system.

## Components and ownership

| Component | Responsibility | Current state |
| --- | --- | --- |
| `firmware/` | Observe allowed management frames and emit minimal metadata. | ESP-IDF skeleton only; no Wi-Fi calls. |
| `collector/` | Frame serial input, adapt replay input, validate, attach host reception time, and control persistence. | Shared telemetry parser implemented. Adapters and persistence are planned. |
| `schemas/` | Versioned contracts and offline schema validator construction. | Implemented and unit-tested. |
| `detection/` | Evaluate validated events with configurable rules and emit alerts. | Package boundary only. |
| `configs/` | Portable collector/replay/detection templates. | TOML examples; no loader. |
| `wazuh/` | Host log collection, manager rules, and deployment documentation. | Reserved directories only. |
| [`tests/fixtures/`](../tests/fixtures/README.md) | Synthetic examples grouped by telemetry, envelope, alert, and serial format. | Implemented. |

## Verified parser and planned Replay

Solid arrows show the verified Day 1 parser path. Dotted arrows show the planned Day 2 adapter and envelope paths. The [progress log](PROGRESS.md#day-1-shared-telemetry-parser) records the actual tests.

```mermaid
flowchart TD
    Fixture["Synthetic telemetry fixture"] --> Parser["parse_telemetry: strict UTF-8 and JSON"]
    Parser --> Validate["Validate against telemetry v1"]
    Parser -->|Decode error| Error["TelemetryParseError.code"]
    Validate -->|Invalid| Error
    Validate -->|Valid| Telemetry["Validated telemetry dict"]
    Replay["Day 2: read JSONL in file order"] -.->|telemetry_jsonl| Parser
    Telemetry -.-> Import["Wrap with import time in UTC"]
    Replay -.->|received_event_jsonl| Recorded["Strict JSON and envelope v1 validation"]
    Recorded -.-> Preserve["Preserve recorded received_at"]
    Import -.-> Output["Validated envelopes in memory"]
    Preserve -.-> Output
```

- Implement Replay for the two explicit JSONL formats. `telemetry_jsonl` passes one complete bare record to `parse_telemetry` and uses an injected host UTC clock for import time. It preserves sensor `uptime_ms`. [Bare telemetry fixture](../tests/fixtures/telemetry/telemetry.valid.jsonl)
- For `received_event_jsonl`, apply the same strict JSON decoding rules to the complete envelope and run the envelope schema, which references telemetry v1 for the nested object. Retain the recorded `received_at`. An ordinary JSON decode before shared validation would lose duplicate-key information and could round numbers. [Recorded envelope fixture](../tests/fixtures/envelopes/received-event.valid.jsonl) · [Envelope schema](../schemas/received-event-v1.schema.json)
- Preserve file order. For an invalid record, report a safe reason with the line number and continue with subsequent records. Surface file I/O errors to the caller. At the default `persist_identifiers = false`, keep accepted envelopes in memory and leave `collector.output_path` inactive. [Replay template](../configs/replay.example.toml)

The [Day 2 acceptance evidence](PROGRESS.md#day-2-exit-evidence) covers both formats, time behavior, malformed input, file errors, and default privacy. Serial framing and detection are later workloads.

## Architecture diagram

```mermaid
flowchart TD
    RF["Authorized lab: management-frame metadata only"]
    Sensor["ESP32-WROOM-32U passive sensor"]
    USB["USB Serial: WIDS: + JSON + newline"]
    Live["Live adapter: bounded lines, exact WIDS: prefix"]
    Ignore["Ignore debug / blank lines; do not persist raw input"]
    ReplayFile["Synthetic or sanitized replay file"]
    Replay["Replay adapter: explicit input format"]
    Parse["Shared JSON decoding and telemetry validation"]
    Reject["Reject invalid record; safe error counter"]
    Envelope["Host envelope: received_at UTC + telemetry"]
    Engine["Detection engine: sensor session + uptime windows"]
    Config["Validated configuration"]
    Privacy["Privacy filter before any persistence"]
    Events["Optional sanitized event JSONL"]
    Alert["Separate alert schema validation"]
    Logs["Privacy-safe JSON security alert logs"]
    Agent["Wazuh Agent"]
    SIEM["Private Wazuh SIEM: decoding and rules"]
    SOC["SOC dashboard and triage"]
    RF --> Sensor --> USB --> Live
    Live -->|"no prefix"| Ignore
    Live -->|"strip one prefix"| Parse
    ReplayFile --> Replay --> Parse
    Parse -->|"invalid"| Reject
    Parse -->|"valid"| Envelope --> Engine
    Config --> Live
    Config --> Replay
    Config --> Engine
    Envelope --> Privacy
    Engine --> Privacy
    Privacy --> Events
    Privacy --> Alert --> Logs --> Agent --> SIEM --> SOC
```

The two routes into the privacy filter represent optional event recording and detection alerts. Every persistent path must apply filtering. See the [component status](#components-and-ownership) for implementation progress.

## Firmware wire framing

UTF-8 serial output uses exactly one event per LF-terminated line; accept CRLF by removing the line terminator. The prefix must start at byte zero:

```text
WIDS:{"schema_version":"1.0","sensor_id":"lab-sensor-01","uptime_ms":1200,"channel":6,"rssi":-47,"frame_subtype":"deauthentication","src_mac":"02:00:00:00:00:01","dst_mac":"ff:ff:ff:ff:ff:ff","bssid":"02:00:00:00:00:01"}
```

The future collector will:

1. Read a bounded complete line. Limit bytes before JSON decoding; discard an oversized record through its newline so fragments do not become records.
2. Ignore blank/debug lines that do not start with the exact ASCII `WIDS:` prefix. Never persist their contents. Leading spaces, log prefixes, and embedded `WIDS:` do not qualify.
3. Sample host UTC reception time immediately after receiving the complete prefixed line, before validation; retain it only if the event is valid.
4. Remove exactly one prefix and pass the complete JSON bytes to `collector.parser.parse_telemetry`. The shared parser checks UTF-8, rejects empty or truncated JSON, duplicate keys, non-finite literals and multiple JSON values, and validates the decoded value against telemetry v1. See the [collector guide](../collector/README.md) for the error codes.
5. Attach reception metadata in a separate envelope and feed the shared detection path. Count failures by safe reason codes without logging raw input or complete validation exceptions.

The [serial fixtures](../tests/fixtures/serial/README.md) contain wire examples with `WIDS:` framing. Select `serial_text` when replaying this format once its adapter is implemented.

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

The future collector can format its sampled aware clock as:

```python
from datetime import UTC, datetime

received_at = datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")
```

This snippet defines formatting, not an implemented collector. Inject a clock in later tests. Require uppercase `T`/`Z` and exactly three fractional digits. `received_at` is host receipt time, not exact RF capture time; serial buffering and clock synchronization affect its accuracy. Never call `datetime.fromtimestamp(uptime_ms / 1000)` to create it.

Detection windows will use sensor `uptime_ms` within a sensor session in both modes. Host wall-clock corrections must not change window membership. A lower uptime conservatively begins a new session and clears detection windows/cooldowns; reconnect also clears state. Preserve file order; do not silently reorder replay. Equal uptime is allowed. Without boot IDs or sequence numbers, reboot versus out-of-order data and duplicate frames cannot be distinguished reliably. Record that limitation rather than claiming exact deduplication or cross-sensor time correlation. Use host monotonic time only for operational timeouts and pacing.

## Live and Replay Mode design

| Aspect | Live Mode | Replay Mode |
| --- | --- | --- |
| Input | Configurable serial port and baud rate. | File with explicit format, no serial dependency. |
| Framing | Exact `WIDS:` prefix; ignore debug lines. | `telemetry_jsonl`: bare telemetry; `received_event_jsonl`: host envelopes; `serial_text`: prefixed serial lines. No content-based format guessing. |
| Validation | Shared telemetry validator. | Same telemetry validator, plus envelope validation where applicable. |
| UTC reception | Sample aware host UTC on each complete record. | Preserve recorded `received_at`; bare telemetry/serial text gets replay import UTC, explicitly not original capture time. |
| Rule time | Sensor uptime within session. | Same uptime/session policy, independent of replay speed. |
| Ordering | Receive order; clear state on reconnect/lower uptime. | File order; lower uptime clears state as a session boundary. |
| Pacing | Input arrival rate. | Default no delay; future pacing may follow nonnegative uptime deltas. |
| Error reporting | Safe counters, explicit I/O errors/reconnect policy. | Safe reason/line number and explicit file errors. |

Neither runner exists yet. Future replay tests should compare rule decisions and evidence deterministically; alert creation timestamps change unless a test clock is injected. Replaying recorded envelopes must not overwrite reception timestamps or confuse them with the host's current alert creation time.

## Security alert contract 1.0

Schema: [security-alert-v1.schema.json](../schemas/security-alert-v1.schema.json).

| Field | JSON type | Contract |
| --- | --- | --- |
| `project` | string | Exactly `ESP32-WIDS`. |
| `schema_version` | string | Exactly `1.0`. |
| `rule_id` | string | `WIDS-` followed by 1–48 uppercase letters, digits, underscores, or hyphens. |
| `event_type` | string enum | `management_frame_burst` in this initial contract. |
| `sensor_id` | string | Same logical ID contract as telemetry. |
| `severity` | string enum | `low`, `medium`, `high`, or `critical`; future Wazuh mapping is separate. |
| `timestamp` | string | Host alert creation UTC, same canonical millisecond format as `received_at`. |
| `evidence` | object | Closed metadata-only structure described below. |

All evidence fields are required: `frame_subtype` (`deauthentication` or `disassociation`), `event_count`, `threshold`, `window_ms` (positive safe integers), and `bssid` (canonical MAC string or null). No arbitrary dictionaries, payloads, or free-text messages are accepted. Structural validation does not prove `event_count >= threshold`, window consistency, sensor authenticity, or correct severity; future rule tests must establish those semantics.

The [alert sample](../tests/fixtures/alerts/alert.valid.json) was generated as a synthetic fixture for schema validation.

## Validation and privacy boundaries

Schemas use Draft 2020-12. `schemas.validator_for(...)` loads bundled resources through `importlib.resources` and registers URN references locally, without fetching schemas. It enables `FormatChecker`, because `format` alone is not an enforced date-time assertion in the default Python validator. Canonical timestamp patterns and actual calendar checks are both needed.

Schema validation is an allowlist, not sanitization, authentication, or proof that a MAC belongs to a real AP. Unknown fields are rejected recursively at each defined object boundary. With the planned default `persist_identifiers = false`, do not write telemetry envelopes because their source/destination addresses are mandatory; write alerts only after setting `evidence.bssid` to null. The optional sanitized-event path requires a separately reviewed schema-compatible pseudonymization policy before it can be enabled. No privacy filter, pseudonymization code, or persistence exists yet. Do not publish real addresses, raw serial logs, screenshots, or identifying evidence. Tests use synthetic addresses only.

## References

- [JSON Schema validation vocabulary](https://json-schema.org/draft/2020-12/json-schema-validation).
- [Python jsonschema validation and format checking](https://python-jsonschema.readthedocs.io/en/stable/validate/).
- [Local schema referencing](https://python-jsonschema.readthedocs.io/en/stable/referencing/).
- [ESP-IDF build system](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-guides/build-system.html).
