# ESP32-WIDS — Overall Acceptance Checklist

Last reviewed on **January 1, 2027**, Asia/Saigon. [Blocks 2A and 2B](PROGRESS.md#december-23-day-7-blocks-2a-and-2b) accepted six items. [Block 3A](PROGRESS.md#december-23-day-7-block-3a) verified G06. The [approved Live-to-Wazuh milestone](PROGRESS.md#december-23-live-to-wazuh-milestone) added F07 before handoff. [Block 6](evidence/live-to-wazuh-f07.md) accepted F07. [Block 3C](evidence/publication-review-g08.md) accepted G08 for the selected files. [Block 4B](evidence/github-actions-g02.md) accepted G02. **48 of 50** are accepted on [the reviewed main baseline](evidence/final-evidence-review.md). G05 and G09 remain open.

Checked items have supporting evidence in [PROGRESS.md](PROGRESS.md). Unchecked items are not yet accepted; they may be pending, unimplemented, or untested. Record a check result and an evidence reference in the progress log before checking an item. Report hardware, replay, and SIEM results separately.

## A — Documentation foundation

- [x] A01 — Initial directory contents and Git state are recorded.
- [x] A02 — `AGENTS.md` contains the durable language, safety, scope, engineering, workflow, and teaching requirements.
- [x] A03 — A four-week roadmap covers October 26–November 22, 2026 with milestone exit criteria.
- [x] A04 — Progress records distinguish verified results from unrun checks and proposed work.
- [x] A05 — An overall acceptance checklist exists with evidence rules.
- [x] A06 — `docs/learning/` includes an initial Vietnamese explanation, example, and at least three interview questions.

## B — Environment, architecture, and contracts

- [x] B01 — Actual ESP-IDF/Python/tool versions and reproducible Windows setup commands are documented. [Scaffold build evidence](PROGRESS.md#esp-idf-and-esp32-scaffold-build).
- [x] B02 — ESP32 target, serial device, authorized lab scope, and suitable external antenna are confirmed before RF testing. [Lab prerequisites](PROGRESS.md#december-5-physical-live-lab-run)
- [x] B03 — Architecture documents separate sensor, input adapters, parser, detection, alert output, and SIEM integration.
- [x] B04 — Versioned telemetry and alert schemas define required fields, types, bounds, and unsupported-version behavior.
- [x] B05 — Timestamp units, clock origins, sensor restart, replay timing, and out-of-order-event policy are documented and tested where implemented. [Clock, ordering and session tests](PROGRESS.md#block-2a-technical-evidence)
- [x] B06 — Ports, paths, thresholds, and detection parameters are configurable; no secrets or machine-specific paths are hard-coded. [Configuration checks and scan scope](PROGRESS.md#block-2a-technical-evidence)
- [x] B07 — MAC/BSSID sanitization and handling of any retained network identifiers are documented with privacy-safe examples.

## C — ESP32 passive sensor

- [x] C01 — Firmware builds for the verified ESP32 target with the installed compatible ESP-IDF API. [Clean build evidence](PROGRESS.md#day-5-block-3-clean-build-and-wire-contract)
- [x] C02 — Firmware performs only passive management-frame observation; no attack transmission or packet injection is implemented. [Firmware source review](PROGRESS.md#day-5-block-4-offline-firmware-evidence)
- [x] C03 — Only required metadata is emitted; credentials and user payloads are not collected or serialized. [Metadata review and synthetic output](PROGRESS.md#day-5-block-4-offline-firmware-evidence)
- [x] C04 — Capture, buffering, and serialization responsibilities are separated; truncation and drop behavior are documented and checked. [Native C checks](PROGRESS.md#day-5-block-4-offline-firmware-evidence)
- [x] C05 — Serial telemetry is valid versioned JSONL and distinguishable from device diagnostics. [Offline wire-format check](PROGRESS.md#day-5-block-4-offline-firmware-evidence)
- [x] C06 — Channel strategy, coverage gaps, and sensor limitations are documented. [Device and detection limits](THREAT_MODEL.md#device-and-detection-limits)
- [x] C07 — An antenna-authorized hardware run demonstrates actual telemetry with recorded, sanitized evidence. [Physical beacon and UART evidence](PROGRESS.md#december-5-physical-live-lab-run)

## D — Collector and Replay Mode

- [x] D01 — Live Mode uses configurable serial settings and feeds the shared parser. [Simulated serial evidence](PROGRESS.md#day-4-live-serial-adapter)
- [x] D02 — Replay Mode reads synthetic/sanitized JSONL without ESP32, COM4, or a running SIEM. [Day 2 fixture runs](PROGRESS.md#day-2-replay-acceptance).
- [x] D03 — Both input modes feed the same validation/detection path. [Live and Replay parity](PROGRESS.md#day-4-live-and-replay-parity)
- [x] D04 — Parser tests cover valid events, malformed JSON, truncated/empty lines, missing/invalid fields, and unsupported versions. [Day 1 verification](PROGRESS.md#day-1-shared-telemetry-parser).
- [x] D05 — File errors, serial disconnect/reconnect, invalid input, and clean shutdown have explicit behavior and relevant tests. [Replay errors](PROGRESS.md#day-2-replay-acceptance) · [Simulated reconnect and shutdown](PROGRESS.md#day-4-live-reconnect)
- [x] D06 — Python modules use type hints and explicit exception handling without silent data loss. [Host module review and failure-path tests](PROGRESS.md#block-2a-technical-evidence)
- [x] D07 — Replay ordering/time semantics are reproducible and verified. [Day 2 ordering and clock checks](PROGRESS.md#day-2-replay-acceptance).

## E — Detection and JSON alerts

- [x] E01 — Agreed MVP burst rules operate on management-frame metadata and are documented as suspicious indicators. [Detector prototype](PROGRESS.md#day-3-detector-prototype)
- [x] E02 — Every detection threshold and parameter is configurable and validated. [TOML validation evidence](PROGRESS.md#day-3-detector-prototype)
- [x] E03 — Tests cover benign activity, synthetic bursts, threshold/window boundaries, event grouping, and repeated events. [Boundary verification](PROGRESS.md#day-3-detector-boundary-verification)
- [x] E04 — Suppression/cooldown behavior is defined and tested to control duplicate alerts. [Cooldown evidence](PROGRESS.md#day-3-detector-prototype)
- [x] E05 — Alerts validate against the agreed schema and include rule identity, severity, timing, and explainable evidence. [Local alert verification](PROGRESS.md#day-3-local-replay-alerts)
- [x] E06 — Known false positives, visibility limits, and the distinction between anomaly and confirmed attack are documented. [Rule, threat model and triage review](PROGRESS.md#block-2a-technical-evidence)
- [x] E07 — Published alert samples and test fixtures contain only synthetic or properly sanitized identifiers. [Fixture and privacy evidence](PROGRESS.md#day-3-local-replay-alerts)

## F — Wazuh and SOC workflow

- [x] F01 — Wazuh Agent and manager responsibilities, deployment locations, and JSON log collection are documented. [Windows Agent guide](../wazuh/deployment/README.md) · [Block 1 evidence](PROGRESS.md#december-11-block-1-windows-host)
- [x] F02 — Decoder/rule configuration maps the agreed alert format to useful SIEM fields and severity. [Block 2 Manager logtest evidence](PROGRESS.md#december-11-block-2-wazuh-rule)
- [x] F03 — A synthetic end-to-end replay alert is visible in Wazuh with sanitized evidence of ingestion and field mapping. [Block 3 Dashboard and Manager evidence](PROGRESS.md#december-11-block-3-live-wazuh-verification)
- [x] F04 — A SOC workflow explains alert discovery, triage, evidence review, false-positive handling, and escalation criteria. [Triage playbook](playbooks/wids-mgmt-burst-triage.md)
- [x] F05 — Dashboard evidence is sanitized, credentials are protected, and the dashboard is not publicly exposed. Azure denies direct TCP `443`, the old allow is removed, and a fresh SSH tunnel returns the expected alert. [Private Dashboard verification](PROGRESS.md#december-11-f05-private-dashboard-access)
- [x] F06 — Agent interruption, ingestion failure, and recovery procedures are documented and validated where feasible. [Recovery playbook](playbooks/wazuh-ingestion-recovery.md) · [Block 4 exercise](PROGRESS.md#december-11-block-4-soc-triage-and-ingestion-recovery)
- [x] F07 — Live-to-Wazuh Continuous Integration. Simulated Serial through the running Live collector adds zero lines for benign input and one validated, redacted line for the positive fixture without manual publication. Preserve existing lines and verify the same alert on the private Manager and Dashboard (rule `110100`, level `7`) before shutdown. [Required checks and evidence](DELIVERY_PLAN_7_DAYS.md#live-to-wazuh-continuous-integration) [Verified evidence and Windows exit limitation](evidence/live-to-wazuh-f07.md)

## G — Tests, CI, and delivery

- [x] G01 — Parser, detection, and error-case pytest suites pass with recorded commands and results. [366 passing tests on Python 3.14.2](PROGRESS.md#block-2a-technical-evidence)
- [x] G02 — Automated CI checks run on the repository without ESP32, secrets, or a live SIEM; results are traceable to a commit/run. [Windows job and tested revision](evidence/github-actions-g02.md#remote-evidence)
- [x] G03 — End-to-end replay results are reproducible from documented Windows commands and safe fixtures. [PowerShell demo evidence](PROGRESS.md#day-3-local-replay-alerts)
- [x] G04 — Live validation is separately evidenced; an offline-only demonstration is not presented as live acceptance. [Physical Live evidence](PROGRESS.md#december-5-physical-live-lab-run)
- [ ] G05 — Performance targets are agreed before benchmarking; reported results include workloads, environment, measurement method, and limits. [Balanced design approved January 1](benchmarks/performance-design.md). Measurements and report pending.
- [x] G06 — English README and architecture/operations documents enable setup, configuration, replay, troubleshooting, and demonstration. [Fresh Windows environment, Replay checks and operations review](PROGRESS.md#december-23-day-7-block-3a)
- [x] G07 — Vietnamese learning notes include concepts, design reasoning, flow, example, and at least three interview questions per task. [Local review of 26 notes, including three untracked notes](PROGRESS.md#block-2b-delivery-evidence)
- [x] G08 — Repository publishing checks exclude credentials, sensitive captures, and real MAC/BSSID from logs, screenshots, and artifacts. [140-file selection, prior reviews and limits](evidence/publication-review-g08.md)
- [ ] G09 — Final progress report reconciles all acceptance items and states any remaining gaps without unsupported completion claims.

Day 6 accepted F01–F06, including [synthetic Replay ingestion in Wazuh](PROGRESS.md#december-11-block-3-live-wazuh-verification) and [private Dashboard access](PROGRESS.md#december-11-f05-private-dashboard-access). The [Day 7 delivery review](PROGRESS.md#block-2b-delivery-evidence) records the original gaps. Automatic Live publication, the selected handoff review and hosted CI have since passed. The performance targets are agreed. Measurements and final reporting remain open.

The [earlier UART-only smoke test](PROGRESS.md#uart-only-smoke-test) used a synthetic record on the physical board. C05 records offline wire compatibility for the current C serializer. The [physical Live run](PROGRESS.md#december-5-physical-live-lab-run) records actual sensor reception and physical UART evidence for C07 and G04.
