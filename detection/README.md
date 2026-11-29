# Detection engine

This Python package owns rule evaluation, sensor session state, time windows, suppression, and generation of structured security alerts. The package currently contains its `__init__.py` scaffold.

Rules consume validated events and use the sensor's `uptime_ms` within its session. Put configurable thresholds and cooldowns in the [detection template](../configs/detection.example.toml), and use the [security alert schema](../schemas/security-alert-v1.schema.json) for output. Coordinate field or timing changes with the [collector](../collector/README.md) and alert mapping changes with the [Wazuh rules area](../wazuh/rules/README.md).

Use [synthetic fixtures](../tests/fixtures/README.md) for rule tests. Record the expected outcomes for benign inputs, threshold boundaries, and suppressed events.
