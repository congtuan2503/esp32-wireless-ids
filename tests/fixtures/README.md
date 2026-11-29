# Synthetic fixtures

All identifiers here are synthetic. The `02:00:00:00:00:xx` addresses are locally administered examples; `ff:ff:ff:ff:ff:ff` is broadcast. Timestamps are synthetic, not hardware measurements.

| Folder | Contents |
| --- | --- |
| [Telemetry](telemetry/README.md) | Bare sensor objects in JSON and JSONL. |
| [Envelopes](envelopes/README.md) | Telemetry inside host reception envelopes in JSONL. |
| [Alerts](alerts/README.md) | Versioned security alerts in JSON. |
| [Serial](serial/README.md) | Simulated wire input with `WIDS:` framing and debug lines. |

Add fixtures to the matching format folder and document the expected result there. Use only synthetic identifiers. Keep invalid examples explicit and retain the field values needed to reproduce the validation result.
