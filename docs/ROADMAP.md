# ESP32-WIDS — Four-Week Roadmap

Planning window: **October 26–November 22, 2026**, inclusive (28 days).
Original planning snapshot from **October 27, 2026**, Asia/Saigon.

The milestones and dependency table below preserve the original plan. For results after this window, use the [latest progress entry](PROGRESS.md#start-the-next-session-here) and [acceptance checklist](ACCEPTANCE_CHECKLIST.md). The lab recorded [physical reception](PROGRESS.md#december-5-physical-live-lab-run) and [synthetic Wazuh ingestion](PROGRESS.md#december-11-block-3-live-wazuh-verification) in December. Each implementation milestone requires a separate user request.

## Pre-handoff addition approved December 23, 2026

[Live-to-Wazuh Continuous Integration](DELIVERY_PLAN_7_DAYS.md#live-to-wazuh-continuous-integration) completed between Day 7 Blocks 3A and 3B. [F07 accepted on December 23](evidence/live-to-wazuh-f07.md). A simulated Serial burst reached the private Manager and Dashboard through automatic Live publication. Physical reception was verified separately. The Windows pipeline exit limitation is documented. [Windows CI passed](evidence/github-actions-g02.md). As of January 1, 2027, [G05 and G09](ACCEPTANCE_CHECKLIST.md) remain open after [the main-branch evidence review](evidence/final-evidence-review.md). The four-week dates below remain historical.

## Target architecture

```text
ESP32 Passive Wireless Sensor
        │ USB Serial / WIDS: + versioned JSON + newline
        ▼
Live input ─────┐
               ├─→ Shared parser / validation → Detection Engine
Replay input ──┘                                  │
                                                  ▼
                                         JSON Security Alerts
                                                  │
                                                  ▼
                                       Wazuh Agent → Wazuh SIEM
                                                          │
                                                          ▼
                                                    SOC Dashboard
```

Live input uses a configurable serial port. Replay input uses synthetic or sanitized recorded JSONL and works without ESP32 or SIEM. The detection engine receives validated events through the same interface in both modes.

## MVP boundary

- Receive and validate minimal Wi-Fi management-frame metadata from an ESP32 passive sensor.
- Support Live Mode and hardware-independent Replay Mode.
- Detect configurable bursts of deauthentication/disassociation metadata as suspicious activity, with documented limitations.
- Emit versioned JSON alerts and demonstrate ingestion and investigation in Wazuh.
- Provide reproducible pytest checks, CI, privacy-safe samples, and operational documentation.
- Additional detections, such as suspected rogue AP indicators, are optional future scope requiring a baseline, acceptance criteria, and an explicit request.

No transmission, packet injection, credentials, or user payload collection is in scope.

## Week 1 — Foundation, contracts, and offline input

**October 26–November 1, 2026**

Planned sequence:

1. Establish repository instructions, roadmap, progress tracking, overall acceptance checklist, and learning notes.
2. Inventory actual ESP-IDF/Python versions and development tools. Confirm hardware identity, port availability, and external antenna suitability before proposing RF tests.
3. Define telemetry and alert schema versions, required metadata, privacy handling, malformed-input behavior, and time semantics (sensor uptime versus host/replay time).
4. Implement the Python package structure, shared parser, and Replay Mode using synthetic JSONL.
5. Add parser and replay tests for valid data, malformed/truncated lines, unsupported versions, missing fields, and ordering/time behavior.

Exit criteria:

- Contracts and component boundaries are documented.
- A synthetic replay can be parsed without hardware or Wazuh.
- Parser/replay tests pass and invalid data behavior is reproducible.
- Environment assumptions and antenna confirmation status are recorded as evidence, not inferred.

## Week 2 — Passive sensor and live collection

**November 2–8, 2026**

Planned sequence:

1. Implement ESP-IDF firmware with passive management-frame observation and metadata-only telemetry, using installed-version-compatible APIs.
2. Separate the capture path from serial serialization and document bounded buffering, dropped-event accounting, and channel coverage limitations.
3. Implement Live Mode with configurable serial settings, reconnect/error behavior, and separation of device diagnostic output from JSONL telemetry.
4. Add host tests using simulated serial input and validate parity with the replay parser.
5. Build firmware. Perform actual RF/hardware checks only after explicit confirmation of a suitable external antenna and authorized lab scope.

Exit criteria:

- Firmware builds for the verified target and SDK version.
- Live input errors and malformed serial data are tested on the host.
- A live smoke test has evidence if hardware prerequisites are met; otherwise it remains NOT RUN and the milestone is incomplete.
- Captured metadata conforms to the contract, and no user payload is serialized.

## Week 3 — Detection, alerting, and Wazuh integration

**November 9–15, 2026**

Planned sequence:

1. Implement burst detection on management-frame metadata, with configurable thresholds, windows, grouping, and alert suppression.
2. Test boundary conditions, benign activity, synthetic bursts, repeated events, and the agreed replay time semantics.
3. Emit versioned, structured alerts containing explainable evidence and privacy-safe identifiers.
4. Configure Wazuh Agent log collection and the required manager-side decoding/rules for the agreed alert contract.
5. Verify alert generation locally and SIEM ingestion separately; document deployment locations and access restrictions.

Exit criteria:

- Deterministic benign/burst fixtures produce the documented outcomes.
- Detection and alert tests pass, with all detection parameters configurable.
- At least one synthetic alert is visible in Wazuh with recorded evidence before ingestion is marked complete.
- Dashboard access remains private and published evidence contains no real MAC/BSSID or secrets.

## Week 4 — Validation, SOC workflow, and delivery

**November 16–22, 2026**

Planned sequence:

1. Complete end-to-end replay validation and live validation when antenna/hardware prerequisites are satisfied.
2. Finalize CI for the relevant automated checks without requiring hardware, credentials, or a live SIEM.
3. Record robustness observations and measured metrics with their workloads, environment, and limitations. Set numerical performance targets before claiming benchmark acceptance.
4. Prepare a SOC triage runbook, benign/suspicious replay demonstration, and privacy-safe dashboard evidence.
5. Finalize the English README and architecture/operations documentation, Vietnamese learning notes, and interview demonstration.
6. Audit the overall acceptance checklist and report remaining gaps honestly.

Exit criteria:

- Applicable automated checks pass in CI with traceable evidence.
- Replay and SIEM demonstration results are reproducible; live results are reported separately.
- Security/privacy controls, known limitations, and operational recovery are documented.
- Each required acceptance item is either evidenced as complete or explicitly reported as an unresolved delivery gap.

## Dependencies and schedule risks

| Dependency | Evidence on October 27 | Effect / planned response |
| --- | --- | --- |
| Suitable external antenna | Not confirmed | Keep RF tests blocked; proceed with offline documents, replay, tests, and builds as appropriate. |
| Installed ESP-IDF and Python versions | Host Python 3.14.2 verified; `idf.py`/`IDF_PATH` unavailable in the planning session | Verify the installed SDK from its own terminal before version-dependent firmware work. |
| ESP32 and COM4 availability | User-provided target only | Verify when live work is requested; port remains configurable. |
| Wazuh environment and access | Not inspected | Establish deployment details before integration; local alerts alone do not prove ingestion. |
| Git repository / remote | Local repository initialized on `main` in Week 1 Task 1; no commit or remote | Remote setup, publishing, and CI remain future work. |

If a dependency slips, record its impact in `PROGRESS.md`. Preserve an independently demonstrable replay path, and do not mark live or SIEM acceptance complete without evidence.

Overall acceptance: [ACCEPTANCE_CHECKLIST.md](ACCEPTANCE_CHECKLIST.md).

See the [seven-day MVP delivery plan](DELIVERY_PLAN_7_DAYS.md) for the condensed workload, daily deliverables, and fallback scope.
