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

Add new notes alongside the task they explain. Keep primary technical documentation in English and link it where the learning note needs details.
