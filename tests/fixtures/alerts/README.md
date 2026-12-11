# Security alert fixtures

These JSON objects model output intended for SOC ingestion and use the [security alert schema](../../../schemas/security-alert-v1.schema.json).

| File | Expected outcome |
| --- | --- |
| [`alert.valid.json`](alert.valid.json) | A structurally valid synthetic alert for schema checks and future rule tests. |
| [`alert.invalid.json`](alert.invalid.json) | Reject an unknown severity, a noncanonical UTC timestamp, and incomplete evidence. |
| [`wazuh-burst.positive.jsonl`](wazuh-burst.positive.jsonl) | The one-line Replay alert decodes as JSON and matches Wazuh rule 110100 at level 7. Its BSSID is redacted. |
| [`wazuh-burst.control.jsonl`](wazuh-burst.control.jsonl) | The same one-line JSON shape with a different project decodes successfully and misses rule 110100. The changed project deliberately falls outside the ESP32-WIDS alert schema. |

Use the synthetic samples to test an alert consumer. See the [rule matching evidence](../../../docs/PROGRESS.md#december-11-block-2-wazuh-rule) for the Manager tests. Dashboard verification has a separate acceptance item.
