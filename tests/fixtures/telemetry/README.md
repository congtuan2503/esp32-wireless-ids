# Bare telemetry fixtures

These samples represent sensor telemetry before the collector adds a reception envelope. They use the [telemetry schema](../../../schemas/telemetry-v1.schema.json).

| File | Expected outcome |
| --- | --- |
| [`telemetry.valid.json`](telemetry.valid.json) | One valid sensor object. |
| [`telemetry.invalid.json`](telemetry.invalid.json) | Reject a string uptime value and an out-of-range channel. |
| [`telemetry.valid.jsonl`](telemetry.valid.jsonl) | Two valid bare objects on separate lines. The sample `telemetry_jsonl` Replay config references this file. |

Use the [serial fixture group](../serial/README.md) for records with a `WIDS:` prefix.
