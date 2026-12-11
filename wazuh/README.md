# Wazuh integration

This area holds the Windows Agent profile and deployment guide for forwarding validated JSON security alerts to a private Wazuh instance, along with the Manager rule for the WIDS burst alert.

| Folder | Responsibility |
| --- | --- |
| [Deployment](deployment/README.md) | Agent log collection, installation, permissions, and ingestion checks. |
| [Rules](rules/README.md) | Manager decoding, rule logic, severity mappings, and rule-match evidence. |

Start with the [security alert contract](../schemas/security-alert-v1.schema.json) and [synthetic alert fixtures](../tests/fixtures/alerts/README.md) when working on mappings. Analyst triage and escalation instructions live in [SOC playbooks](../docs/playbooks/README.md).
