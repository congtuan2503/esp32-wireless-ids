# ESP32-WIDS Threat Model

Reviewed December 23, 2026 against the [lab and offline evidence](PROGRESS.md). The table describes the implemented controls and the limits of those checks.

## Scope and security objectives

Monitor Wi-Fi management-frame metadata in an explicitly authorized laboratory. The goal is to identify suspicious patterns and support SOC investigation. Scope includes the passive ESP32 sensor, USB Serial boundary, Python host, replay fixtures, alert files, Wazuh Agent/manager, dashboard, and repository publishing.

Exclude attack execution, deauthentication transmission, packet injection, credential collection, user payload collection/storage, Wi-Fi data-frame inspection, prevention/blocking, enterprise-wide coverage, and public SIEM deployment. Use synthetic/replayed inputs to simulate attacks. Hardware RF work requires confirmation of a suitable external antenna for ESP32-WROOM-32U.

## Assets, actors, and trust boundaries

Assets: telemetry integrity, detection correctness, host availability, configuration integrity, privacy of MAC/BSSID metadata, alert evidence, SIEM access, and repository contents.

Actors: authorized lab operator, nearby RF senders (metadata cannot establish identity), an untrusted replay-file provider, a local user/process with access to serial/configuration/log files, and an analyst using SIEM data. A fully compromised host or SIEM can alter evidence and is not solved by this sensor.

Trust boundaries:

1. RF environment → sensor: frame metadata is attacker-influenced and may be spoofed or incomplete.
2. USB Serial or replay file → Python: treat every line as untrusted, including apparent debug output.
3. Validated events → detection and persistence: structural validity does not establish authenticity; privacy filtering remains required.
4. Alert file → Wazuh Agent/manager: file permissions, delivery, mapping, and duplicates affect results.
5. Private SIEM → analyst/export/GitHub: screenshots and samples can expose network identifiers or secrets.

## Threats and controls

| Threat | Impact | Control and current state | Residual limitation |
| --- | --- | --- | --- |
| Spoofed source/BSSID or forged telemetry | False attribution / false alerts. | [Triage](playbooks/wids-mgmt-burst-triage.md) requires corroboration from independent sources. | Schema-valid data is not authenticated; no cryptographic RF identity claim. |
| Malformed or oversized input | Parser failure, resource exhaustion, log pollution. | [Live framing](ARCHITECTURE.md#framing-and-validation) bounds serial lines. Both adapters use strict decoding and safe rejection diagnostics. | The serial byte limit does not apply to Replay. Review the source and size of files before import. |
| RF burst exceeds sensor/serial capacity | Lost observations and false negatives. | The [firmware](../firmware/main/README.md) queues metadata in a bounded FIFO and counts drops. Load testing remains open. | No throughput or completeness guarantee yet. |
| Duplicate or reordered frames; uptime reset | Wrong counts / windows. | [Session tests](../tests/unit/test_detection.py) cover equal uptimes, late records and state reset. Live reconnect starts a new session. | No sequence/boot identifier in v1; cannot reliably distinguish every case. |
| Flood of valid-looking events | Alert spam and SOC overload. | The [burst detector](../detection/README.md#management_frame_burst-contract) applies a configurable time window, threshold and per-group cooldown. | Sustained activity can trigger another alert after cooldown. The settings need lab-specific review. |
| Payload or arbitrary sensitive fields enter events | Privacy violation. | Metadata allowlists reject unknown top-level and evidence fields; no payload collection code exists. | Schema cannot distinguish real MACs from synthetic addresses. |
| Real identifiers leak through errors, artifacts, or screenshots | Network identification / tracking. | The host reports safe reason codes. The [alert writer](../collector/alerts.py) omits source and destination MACs and clears the BSSID. Synthetic fixtures and ignore rules reduce accidental exposure. | Sensor IDs, local evidence and screenshots need manual review before sharing. G08 remains open. |
| Modified config/replay/alert files | Misleading results or tampered evidence. | Local overrides are ignored. [Replay](../configs/README.md#day-3-replay-alert-output) checks for input/output path conflicts. Operators must restrict access and review provenance. | No signing or tamper-proof evidence storage in MVP. |
| Untrusted schema reference | Unintended network access during validation. | Implemented local schema registry using bundled URNs; unknown schema names rejected. | Contract updates require review and package integrity. |
| SIEM outage or misconfigured mapping | Missing / misleading alerts. | The [recovery exercise](PROGRESS.md#december-11-block-4-soc-triage-and-ingestion-recovery) verified a new synthetic alert after Agent restart. See the [playbook](playbooks/wazuh-ingestion-recovery.md). | A snapshot requires separate publication. Recovery of all missed lines is unverified. |
| Public dashboard / committed credentials | Unauthorized access. | The [lab access check](PROGRESS.md#december-11-f05-private-dashboard-access) verified private access through a tunnel and denial of direct HTTPS. | Recheck access after network changes. Keep secrets and real deployment values out of Git. |

## Device and detection limits

- ESP32-WROOM-32U supports 2.4 GHz 802.11 b/g/n; it does not provide 5/6 GHz observation. It uses an external antenna connector. See the [Espressif module datasheet](https://documentation.espressif.com/esp32-wroom-32d_esp32-wroom-32u_datasheet_en.html).
- The MVP listens on one configured 2.4 GHz primary channel and retains supported management frames whose declared BSSID matches the lab AP. A channel or BSSID change on the hotspot requires verifying the new values against the sensor configuration. Observations on other channels or BSSIDs and management frames with wildcard BSSIDs are outside its scope.
- The FIFO drop counter measures events discarded at the firmware queue. RF and driver losses can occur before an event reaches that queue.
- Memory, CPU, serial capacity, interference, signal strength, and driver filtering constrain visibility. This is not a full packet-capture appliance.
- Management metadata and RSSI are indicators; neither proves transmitter identity, attacker location, attack intent, or successful compromise.
- No user payload is collected, so payload-level analysis is outside scope. No SSID baseline is collected in v1, so do not claim general Evil Twin detection.
- Host UTC can be wrong or adjusted. Uptime is relative to boot and cannot independently place frames on a global timeline.
- Replay validates software decisions on supplied input; it does not validate RF capture, coverage, antenna performance, serial loss, or live detection accuracy.

## Evidence boundaries

The [physical check](PROGRESS.md#december-5-physical-live-lab-run) verified beacon reception over USB Serial. The [SIEM check](PROGRESS.md#december-11-block-3-live-wazuh-verification) used synthetic Replay alerts. Neither check measures the rate of missed frames or real-world detection accuracy. See the [acceptance checklist](ACCEPTANCE_CHECKLIST.md) for outstanding measurement and publishing work.
