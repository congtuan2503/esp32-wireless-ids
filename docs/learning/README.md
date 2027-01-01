# Vietnamese learning notes

This directory contains Vietnamese explanations of project decisions, worked examples, and interview questions. The numbered filenames follow the tasks in the [progress log](../PROGRESS.md).

| Note | Topic |
| --- | --- |
| [00](00-project-foundations.md) | Project foundations, passive observation, and the SOC data flow. |
| [01](01-bootstrap-and-architecture.md) | Bootstrap, data contracts, and validation. |
| [02](02-seven-day-mvp-plan.md) | Workload planning, priorities, and acceptance evidence. |
| [03](03-repository-organization.md) | Folder responsibilities, fixture formats, and team review. |
| [04](04-repository-readiness.md) | Repository readiness, evidence boundaries, and the first implementation task. |
| [05](05-telemetry-parser.md) | Strict JSON parsing, exact numeric values, and safe errors. |
| [06](06-esp-idf-scaffold-build.md) | Evidence for an ESP-IDF build, flash size, and the UART smoke test. |
| [07](07-replay-input-contract.md) | Replay input formats, file order, and the two time sources. |
| [08](08-bare-telemetry-replay.md) | Streaming Replay, injected clocks, and safe diagnostics. |
| [09](09-recorded-envelope-replay.md) | Shared strict decoding and reception time in recorded Replay. |
| [10](10-replay-error-recovery.md) | Record recovery, file I/O errors, and default privacy. |
| [11](11-day-2-replay-acceptance.md) | Offline Replay acceptance and repeatable verification. |
| [12](12-day-2-esp32-uart-verification.md) | Physical UART smoke data and host-side Replay. |
| [14](14-day-3-workload-breakdown.md) | Day 3 workload, detector inputs and clocks, and offline alert acceptance. |
| [15](15-day-3-rule-contract.md) | Approved burst rule semantics, window boundaries, and cooldown. |
| [16](16-day-3-detector-prototype.md) | In-memory burst detector, FIFO state, and Replay integration. |
| [17](17-day-3-boundary-audit.md) | Approved detector boundary scenarios, expected decisions, and pytest coverage. |
| [18](18-day-3-coverage-review.md) | Line and branch coverage, targeted mutations, and configuration test gaps. |
| [19](19-day-3-local-alerts.md) | Alert v1 mapping, privacy, and atomic Replay snapshots. |
| [20](20-day-4-workload-breakdown.md) | Simulated serial workload, framing, reconnect, and Live/Replay parity. |
| [21](21-day-5-workload-breakdown.md) | Day 5 firmware workload, bounded buffering, and build and Live evidence. |
| [22](22-day-6-workload-breakdown.md) | Day 6 Wazuh workload, rule mapping, and ingestion evidence. |
| [23](23-multi-site-wids-architecture.md) | Multi-site architecture proposal, trade-offs, and pilot acceptance scenarios. |
| [24](24-day-7-workload-breakdown.md) | Day 7 handoff workload, repeatable demo, and evidence-based acceptance review. |
| [25](25-wids-flow.md) | [Interactive WIDS data flow](25-wids-flow.html) with synthetic Serial and Replay traces, burst decisions, alert privacy, and expected Wazuh mapping. |
| [26](26-live-to-wazuh.md) | Continuous Live publication, private Wazuh verification, F07 acceptance and Windows shutdown limits. |
| [27](27-distributed-wids-research.md) | Post-MVP Distributed WIDS research, competing solutions, integration options and pilot decision criteria. |
| [28](28-soc-demo-walkthrough.md) | Ten-minute SOC presenter script, Replay boundary, historical F07 correlation and triage decisions. [English runbook](../demos/soc-demo-walkthrough.md) |
| [29](29-publication-security-review.md) | Publication review, Git history, local exclusions and distinguishing synthetic identifiers from lab data. [G08 evidence](../evidence/publication-review-g08.md) |
| [30](30-github-actions-ci.md) | Windows CI, interpreting JUnit results and tracing the revision tested by GitHub Actions. |
| [31](31-final-evidence-review.md) | Tracing evidence across physical reception, synthetic Replay and automatic Wazuh publication. |
| [32](32-performance-benchmark-design.md) | Designing synthetic workloads, separating clocks and interpreting throughput, latency and Python memory limits. |

Add new notes alongside the task they explain. Keep primary technical documentation in English and link it where the learning note needs details.
