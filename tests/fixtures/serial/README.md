# Serial wire fixtures

These text files model device output using the [serial framing contract](../../../docs/ARCHITECTURE.md), including debug lines and records with the `WIDS:` prefix.

| File | Expected collector behavior |
| --- | --- |
| [`serial.valid.txt`](serial.valid.txt) | Ignore diagnostics and accept the telemetry in the prefixed line. |
| [`serial.invalid.txt`](serial.invalid.txt) | Ignore diagnostics and report truncated JSON without logging the raw record. |

Current [contract tests](../../contracts/README.md) validate the JSON embedded in the valid example. Choose `serial_text` for this format when the replay adapter supports it.
