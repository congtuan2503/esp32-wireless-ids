# Security alert fixtures

These JSON objects model output intended for SOC ingestion and use the [security alert schema](../../../schemas/security-alert-v1.schema.json).

| File | Expected outcome |
| --- | --- |
| [`alert.valid.json`](alert.valid.json) | A structurally valid synthetic alert for schema checks and future rule tests. |
| [`alert.invalid.json`](alert.invalid.json) | Reject an unknown severity, a noncanonical UTC timestamp, and incomplete evidence. |

Use the synthetic sample to test an alert consumer. A Wazuh match or dashboard entry needs its own verification evidence.
