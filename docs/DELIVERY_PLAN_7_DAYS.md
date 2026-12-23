# ESP32-WIDS — Seven-Day MVP Delivery Plan

Prepared on November 29, 2026 (Asia/Saigon). Day 1 is the first day you start work. The October 26–November 22 project window is retained in the [four-week roadmap](ROADMAP.md).

**Revised estimate (December 23, 2026).** The original seven-day plan budgeted 30 focused hours for one person, including a 1.5-hour buffer. [Live-to-Wazuh Continuous Integration](#live-to-wazuh-continuous-integration) adds 6 hours before handoff, bringing the estimate to **36 focused hours**. Allow an extra session if needed. This estimate assumes the existing schema tests continue to pass and a private Wazuh lab is already available when needed. Time to provision a new Wazuh lab or resolve hardware and SDK setup issues may require extra time.

For the latest completed milestone, check results, and the next workload, start with the [session handoff in the progress log](PROGRESS.md#start-the-next-session-here).

## Starting point and target

- The starting scaffold included versioned schemas, example TOML, synthetic fixtures, and an ESP-IDF project. The progress log records verified changes after this starting point.
- Deliver first: `Replay JSONL → shared parser and validation → Python detection → privacy-filtered JSON alert`. A clean replay must run without ESP32, serial or Wazuh.
- Add `Live Serial → same parser and detection path` and `JSON alert → Wazuh Agent → private SIEM` in parallel branches of the design. Retain separate evidence for each branch. Before handoff, also verify automatic publication through the Live path under F07.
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
| **7 · Repeat the demo and hand off** | **4 h in the original plan, plus the 6 h milestone below** — 1.5 h for a clean replay demo, full pytest run and a handoff check. 1 h for English setup/triage notes and acceptance review. 1.5 h of slack for unresolved MVP issues, or CI if the MVP gates are already met. | Reproduce the zero-alert and positive cases from documented PowerShell commands. Record outcomes in `PROGRESS.md` and reconcile the overall acceptance checklist. Report the strongest demonstrated result and any remaining build, Live, Wazuh or CI gap. |

## Live-to-Wazuh Continuous Integration

**Completed December 23, 2026 · [F07 accepted](evidence/live-to-wazuh-f07.md).** This milestone ran after Day 7 Block 3A and before Block 3B. Continuous integration here means publishing each eligible Live alert while the collector runs. GitHub Actions remains a separate G02 task. Keep the earlier [physical beacon](PROGRESS.md#december-5-physical-live-lab-run) and [manually published Replay alerts](PROGRESS.md#december-11-block-3-live-wazuh-verification) as independent evidence.

**Verified path.** The [Live CLI](../collector/README.md#live-cli) consumes decisions and appends validated alerts to the file watched by the Agent. Replay replaces a separate snapshot. The lab aligned the ignored Live TOML with the actual Agent location. [Block 6](PROGRESS.md#live-to-wazuh-block-6-evidence-and-acceptance) records the separate Windows Ctrl+C limitation. The budgets below are original estimates.

| Order | Budget | Planned work | Exit evidence |
| --- | ---: | --- | --- |
| 1. Configuration contract | 30 min | Define the Live runner settings, relative path base, serial configuration, detection TOML and alert destination. Specify one writer and read access for the Agent. | Review valid and invalid examples. Reject placeholder ports, unsafe privacy options and destinations that overwrite inputs or conflict with the Replay snapshot. Record the expected Agent path match without committing local settings. |
| 2. Append writer | 60 min | Reuse `serialize_alert` for v1 validation and redaction. Append a UTF-8 JSON object plus LF per decision and flush each line. Preserve the Replay writer. | A separate reader sees each line before shutdown. A second decision and a restart preserve prior lines. Invalid records, incomplete file tails, write and flush failures give safe explicit errors. Never silently truncate or blindly retry an uncertain write. |
| 3. Live CLI | 75 min | Connect `iter_live_decisions` to the writer in a foreground runner. Keep the existing parser, detector and reconnect policy. Allow a simulated serial source in tests. | Start with validated settings, handle disconnects and Ctrl+C, release handles, and return a nonzero status on failed publication or exhausted retries. Report safe counts and failure reasons. |
| 4. Offline verification | 60 min | Drive the runner with prefixed synthetic Serial, including bad input, debug lines, cooldown, reconnect, restart and output failures. Run Replay regression tests. | Independent 19- and 20-record sessions add zero and one alerts. Confirm in-process visibility from another reader, schema, null BSSID, no raw telemetry and no duplicate during cooldown. Record pytest results and unchanged Replay behavior. |
| 5. Private Wazuh verification | 75 min | With the Agent already watching, exercise the same runner using simulated Serial and the sample rule. Observe the new line, Manager match and private Dashboard while the runner stays open. | Correlate source UTC, synthetic sensor ID and counters with the Manager alert ID, rule `110100`, level `7` and the same Dashboard record. No manual append, Replay file copy or direct SIEM submission. |
| 6. Reconcile evidence | 60 min | Record version, redacted configuration, input type, commands, outcomes and limitations. Review the [checklist](ACCEPTANCE_CHECKLIST.md#f--wazuh-and-soc-workflow) before Block 3B. | Separate local checks, actual private ingestion and the earlier physical beacon. Record skipped checks and any gaps. Accept F07 only when every required observation is supported. |

**F07 decision.** A synthetic source replaces only the serial device. Use independent sessions for the benign and positive fixtures, with fresh detector state and a recorded starting log position for each. Keep the positive stream open after event 20 so the test can observe publication before shutdown. With the [example rule](../configs/detection.example.toml), expect a single new `WIDS-MGMT-BURST` line with application severity `medium`, count and threshold 20, window 10000 ms and `evidence.bssid = null`. Match the [Manager mapping](../wazuh/rules/README.md#matching-and-alert-level) and use the [recovery guide](playbooks/wazuh-ingestion-recovery.md#locate-the-missing-alert) for missing records. Redact sensitive evidence before recording it.

If the private lab is unavailable, complete offline checks and mark ingestion **NOT RUN**. If a required ingestion check fails, record **FAIL** and the last successful stage. Both outcomes keep F07 open and block final MVP handoff. A new physical burst is unnecessary. This milestone makes no claims about RF detection accuracy, guaranteed delivery, unattended service operation or throughput. [Vietnamese diagram and implementation breakdown](learning/26-live-to-wazuh.md)

## Scope decisions when time or access runs short

| Checkpoint | Decision |
| --- | --- |
| End of Day 1 | Record whether the ESP-IDF environment, external antenna and private Wazuh access are available. Keep the Replay schedule regardless of those answers. |
| End of Day 3 | Lock the offline demo first. If it slips, finish its tests and privacy checks before starting firmware. Defer optional replay pacing, the `serial_text` replay convenience mode and remote CI. |
| Day 5 | An SDK build is evidence of compilation. Host simulation is evidence of adapter behavior. Neither can satisfy real ESP32 telemetry acceptance. Reserve the full Live claim for authorized lab evidence. |
| Day 6 | If there is no private Wazuh lab, preserve the synthetic replay and local JSON alert as the demo. List rule matching and ingestion as separate checks so available checks can still run. |
| If only 16–18 hours are available | Prioritize Days 1–3 (12.5 h), then spend 3.5–5.5 h on offline demonstration, fixes and documentation. Treat this as an offline delivery. Add Wazuh only if the private lab is ready and core acceptance is already evidenced. |

The owner confirms lab scope, antenna suitability and Wazuh access, chooses acceptance fixtures and reviews alerts. Record runnable changes and test results for each implementation block.

## Delivery evidence

| Result to claim | Required evidence |
| --- | --- |
| **Offline demo** | Benign and burst fixtures run through Replay with expected decisions, valid privacy-safe output and passing parser/detection tests. |
| **SOC demo** | Offline demo plus one synthetic alert visible in the private Wazuh dashboard, matched to its rule and sanitized evidence fields. |
| **Continuous Live publication (F07)** | Simulated Serial through the running Live collector to an automatically appended alert, matched in the private Manager and Dashboard. [Required evidence](#live-to-wazuh-continuous-integration) |
| **Live MVP handoff** | SOC demo, verified ESP-IDF build, authorized real ESP32 telemetry through Live Mode and accepted F07. Label simulated burst input separately from the physical reception evidence. |

Use the [overall acceptance checklist](ACCEPTANCE_CHECKLIST.md) for detailed requirements. Keep its checkboxes tied to recorded results. Use the [session handoff](PROGRESS.md#start-the-next-session-here) for the next task.
