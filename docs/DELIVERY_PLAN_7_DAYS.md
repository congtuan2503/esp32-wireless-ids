# ESP32-WIDS — Seven-Day MVP Delivery Plan

Prepared on November 29, 2026 (Asia/Saigon). Day 1 is the first day you start work. The October 26–November 22 project window is retained in the [four-week roadmap](ROADMAP.md).

**Workload estimate:** 30 focused hours over seven days for one person, including 1.5 hours of final buffer. This estimate assumes the existing schema tests continue to pass and a private Wazuh lab is already available when needed. Time to provision a new Wazuh lab or resolve hardware and SDK setup issues may require extra time.

For the latest completed milestone, check results, and the next workload, start with the [session handoff in the progress log](PROGRESS.md#start-the-next-session-here).

## Starting point and target

- The starting scaffold included versioned schemas, example TOML, synthetic fixtures, and an ESP-IDF project. The progress log records verified changes after this starting point.
- Deliver first: `Replay JSONL → shared parser and validation → Python detection → privacy-filtered JSON alert`. A clean replay must run without ESP32, serial or Wazuh.
- Add `Live Serial → same parser and detection path` and `JSON alert → Wazuh Agent → private SIEM` in parallel branches of the design. Verify both independently. Full MVP acceptance requires evidence for each.
- Limit detection to the existing `management_frame_burst` contract. Keep Linux on ESP32, interactive firmware CLI, multiple-channel coverage, extra detection rules and MQTT in the backlog.

## Daily workload and exit criteria

| Day | Budget and work blocks | End-of-day deliverable and evidence |
| --- | --- | --- |
| **1 · Shared parser** | **4 h** — 0.5 h to rerun the baseline and check access to an ESP-IDF terminal and private Wazuh lab. 2 h to implement the shared JSON parsing/validation path in `collector/`. 1.5 h for pytest and safe error reporting. | Accept a valid v1 telemetry record. Reject malformed/truncated JSON, duplicate keys, non-finite values, unsupported versions and unknown fields. Errors expose a reason code without the input body. Capture the test command and result. |
| **2 · Replay and clocks** | **4 h** — 2 h for a replay entry point and TOML config. 1 h for file/line error handling and envelope behavior. 1 h for fixture runs and reproduction notes. | Run explicit `telemetry_jsonl` and `received_event_jsonl` inputs without serial hardware. Preserve file order and recorded `received_at`. Assign host UTC on bare telemetry and document it as import time. Add deterministic tests with an injected clock and coverage for file failures. |
| **3 · Detector and local alert** | **4.5 h** — 2 h for configurable burst detection in `detection/`. 1.5 h for boundary and reset tests. 1 h for privacy filtering, alert validation and independent benign/positive replay fixtures. | Benign fixture produces zero alerts. Positive fixture produces the expected `management_frame_burst` alert with the agreed rule, count and window. Test threshold boundaries, grouping, cooldown, lower uptime and sensor isolation. Local alert output validates and has `evidence.bssid: null` under the default privacy policy. |
| **4 · Live adapter with simulated serial** | **4 h** — 2 h for the configurable PySerial adapter and bounded `WIDS:` line reader. 1 h for simulated disconnect/reconnect, bad framing and oversize recovery. 1 h for Live/Replay parity tests and evidence. | Simulated serial ignores non-prefixed debug lines, discards oversize records through the newline, resets session state on reconnect and sends valid events through the same parser and detector. The same synthetic telemetry yields matching rule decisions and evidence in both modes when clocks are controlled. |
| **5 · Firmware and build** | **5 h** — 0.5 h to verify the installed ESP-IDF version and `esp32` target. 2.5 h to implement metadata-only capture, bounded buffering and UART serialization. 1 h for build and schema checks with synthetic examples. 1 h for build fixes or eligible live evidence. | Record a clean ESP-IDF build with version and target. Record live evidence separately and only after confirming an appropriate external antenna and authorized lab scope. If the SDK or physical setup is unavailable, use the remaining time for host robustness and record build or Live as `NOT RUN`, as applicable. |
| **6 · Wazuh integration** | **4.5 h** — 1.5 h for JSON log input, local rule and a fixture check. 2 h for private Agent → Manager → Dashboard verification. 1 h for evidence and basic ingestion troubleshooting. | Verify that a synthetic replay alert matches the planned rule and is visible in the private Wazuh dashboard with expected fields. Capture local alert generation, rule matching and SIEM ingestion as separate checks. Without lab access, retain the local alert artifact and mark unavailable Wazuh checks `NOT RUN`. |
| **7 · Repeat the demo and hand off** | **4 h** — 1.5 h for a clean replay demo, full pytest run and a handoff check. 1 h for English setup/triage notes and acceptance review. 1.5 h of slack for unresolved MVP issues, or CI if the MVP gates are already met. | Reproduce the zero-alert and positive cases from documented PowerShell commands. Record outcomes in `PROGRESS.md` and reconcile the overall acceptance checklist. Report the strongest demonstrated result and any remaining build, Live, Wazuh or CI gap. |

## Scope decisions when time or access runs short

| Checkpoint | Decision |
| --- | --- |
| End of Day 1 | Record whether the ESP-IDF environment, external antenna and private Wazuh access are available. Keep the Replay schedule regardless of those answers. |
| End of Day 3 | Lock the offline demo first. If it slips, finish its tests and privacy checks before starting firmware. Defer optional replay pacing, the `serial_text` replay convenience mode and remote CI. |
| Day 5 | An SDK build is evidence of compilation. Host simulation is evidence of adapter behavior. Neither can satisfy real ESP32 telemetry acceptance. Reserve the full Live claim for authorized lab evidence. |
| Day 6 | If there is no private Wazuh lab, preserve the synthetic replay and local JSON alert as the demo. List rule matching and ingestion as separate checks so available checks can still run. |
| If only 16–18 hours are available | Prioritize Days 1–3 (12.5 h), then spend 3.5–5.5 h on offline demonstration, fixes and documentation. Treat this as an offline delivery. Add Wazuh only if the private lab is ready and core acceptance is already evidenced. |

Owner time is best spent confirming lab scope, antenna suitability and Wazuh access, choosing acceptance fixtures, reviewing alerts and recording live evidence. Codex can take one implementation block at a time, then hand back a runnable change with test results for review.

## Delivery evidence

| Result to claim | Required evidence |
| --- | --- |
| **Offline demo** | Benign and burst fixtures run through Replay with expected decisions, valid privacy-safe output and passing parser/detection tests. |
| **SOC demo** | Offline demo plus one synthetic alert visible in the private Wazuh dashboard, matched to its rule and sanitized evidence fields. |
| **Live MVP** | SOC demo plus a verified ESP-IDF build and authorized real ESP32 telemetry through Live Mode, with sanitized evidence. An offline fixture is sufficient for testing the suspicious pattern. |

Use the [overall acceptance checklist](ACCEPTANCE_CHECKLIST.md) for detailed requirements. Keep its checkboxes tied to recorded results. Start Day 1 with the shared parser task against the existing [architecture and contracts](ARCHITECTURE.md).
