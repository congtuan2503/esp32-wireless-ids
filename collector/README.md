# Telemetry collector

The Python collector owns serial and replay input, record framing, shared parsing and validation, and the host reception envelope. The shared telemetry parser is implemented. The input adapters and envelope handling are planned.

`collector.parser.parse_telemetry(record: bytes)` accepts one complete UTF-8 telemetry v1 JSON record and returns a validated dictionary. Supply the JSON bytes after the input adapter handles framing. On failure, catch `TelemetryParseError` and use its `code` for diagnostics.

| Code | Reason |
| --- | --- |
| `invalid_utf8` | The bytes cannot be decoded as UTF-8. |
| `invalid_json` | A single JSON value could not be decoded. Examples include empty input, truncated JSON, and extra content. |
| `duplicate_key` | A JSON object repeats a key. |
| `non_finite_number` | The input contains `NaN`, `Infinity`, or `-Infinity`. |
| `schema_invalid` | The JSON value fails the telemetry v1 schema. This includes an unsupported version or a non-object root. |

The parser validates numeric literals exactly before returning integer fields. For example, `6.0` is accepted as `6`, while `6.0000000000000001` is rejected for an integer field. The error exposes only the safe code. See the [parser tests](../tests/unit/README.md) for examples.

Put adapter-specific behavior in the collector and route both inputs through the same validation path. Keep rule thresholds and detection state with the [detection engine](../detection/README.md). Ports, paths, and input format belong in [configuration templates](../configs/README.md).

Start input changes with the [data flow and framing contract](../docs/ARCHITECTURE.md). Use the [telemetry](../tests/fixtures/telemetry/README.md), [envelope](../tests/fixtures/envelopes/README.md), or [serial](../tests/fixtures/serial/README.md) fixture group that matches the input being tested.
