# Versioned data contracts

This package holds the JSON Schemas exchanged across firmware, Python, and Wazuh. `__init__.py` loads bundled schemas and constructs a validator with format checks and offline reference resolution.

| Contract | Data |
| --- | --- |
| [Telemetry v1](telemetry-v1.schema.json) | Metadata produced by the sensor. |
| [Received event v1](received-event-v1.schema.json) | Host UTC reception time and nested telemetry. |
| [Security alert v1](security-alert-v1.schema.json) | Rule output and evidence for SOC ingestion. |

For a contract change, use the versioning and compatibility rules in the [architecture](../docs/ARCHITECTURE.md). Check the affected producers and consumers, and update the matching [fixtures](../tests/fixtures/README.md) and [contract tests](../tests/contracts/README.md).
