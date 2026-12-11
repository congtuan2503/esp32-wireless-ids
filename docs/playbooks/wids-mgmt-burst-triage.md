# Triage a WIDS management frame burst

Use this playbook for `WIDS-MGMT-BURST` in the authorized lab. The Python detector counts management frames in a configured time window. Wazuh matches the structured alert as rule `110100` at level `7` for application severity `medium`. A threshold crossing establishes the observed burst. Confirm impact and cause with independent evidence. [Wazuh rule and mapping](../../wazuh/rules/README.md)

## Find and review the alert

1. Open the Dashboard through the private connection, choose **Events**, and select the time window for the alert. Filter on `rule.id: "110100" AND agent.id: "<lab-agent-id>"`. Replace the lab Agent ID with the value for the deployment.
2. Expand the event. Record its Wazuh alert ID, Agent, Manager timestamp with offset, source timestamp in UTC, sensor, frame subtype, event count, threshold, and window in milliseconds. Verify the application rule ID in `data.rule_id`. The Manager timestamp can differ from `data.timestamp`, which comes from the application alert.
3. Compare the alert with Replay records or an approved test window. For other alerts, compare the sensor's location and time with approved AP/controller logs, maintenance records, and client connectivity reports. A redacted BSSID limits attribution to a specific AP.

## Decide and document the outcome

| Finding | Disposition |
| --- | --- |
| Source timestamp and sensor match a planned Replay | Close as expected synthetic activity. Reference the Replay run and alert ID. |
| A documented change or benign event explains the burst and the affected period | Close as benign. Record the explanation and supporting evidence. If it recurs, review the detector settings with the owner before tuning. |
| A single burst has no confirmed cause or impact | Keep open for monitoring. Record the evidence gap and request AP/controller or client context. |
| Repeated unexplained bursts are corroborated by independent telemetry, or clients show a matching service interruption | Escalate to the network owner or SOC. Include the time window, sensor location, measured impact, corroborating source, and unresolved questions. |

**Worked example.** The synthetic `lab-sensor-01` alert records a deauthentication subtype with 20 events against a threshold of 20 in 10,000 ms. Its Wazuh rule is `110100` at level `7`. A match to the planned Replay timestamp supports the expected-test disposition. The redacted BSSID provides no AP attribution. [Block 3 evidence](../PROGRESS.md#december-11-block-3-live-wazuh-verification)

## Prepare shareable evidence

For a ticket or lab handoff, keep the time window, synthetic identifiers, rule, severity, counters, corroborating facts, and disposition. Crop or redact real MACs and BSSIDs, IP addresses, hostnames, usernames, tokens, and unrelated events. Use a structured field summary when a screenshot would reveal environment details. Retain credentials in the approved secret store and use a private Dashboard path for verification.
