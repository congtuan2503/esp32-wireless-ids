# ESP32-WIDS — Progress

Project window: **October 26–November 22, 2026**.
Last updated: **November 30, 2026**, Asia/Saigon.

## Current status

**Day 2 offline Replay accepted (D02 and D07).** Both JSONL formats have CLI and pytest evidence for file-order processing, timestamp behavior, invalid-line recovery, file errors, and default privacy. Both formats also passed a [physical UART smoke check](#day-2-replay-with-esp32-uart-smoke-data) with synthetic data from the board. Live collection, wireless capture, detection, persistence, Wazuh, and CI are pending. See [Day 2 acceptance evidence](#day-2-replay-acceptance).

## Start the next session here

**Next workload: Day 3 · Detector and local alert (4.5 h estimated).** The offline Replay iterator provides validated envelopes for this work. Project day numbers describe milestone order and can span different calendar dates.

1. Read the [repository instructions](../AGENTS.md) and check `git status --short --branch` plus `git log -1 --oneline` from the repository root. The working tree can contain changes beyond the latest commit.
2. Verify the [Day 2 acceptance baseline](#day-2-replay-acceptance) and the [acceptance checklist](ACCEPTANCE_CHECKLIST.md). The latest suite passed 228 Python tests. D02 and D07 have supporting evidence.
3. Before starting detection work, review the [Day 3 workload](DELIVERY_PLAN_7_DAYS.md#daily-workload-and-exit-criteria), the [detection package guide](../detection/README.md), and the [example detection settings](../configs/detection.example.toml).

For a workload breakdown, report the last verified milestone, then split the next pending milestone into ordered time blocks with deliverables and observable exit criteria. State which checks were actually run. Use this checkpoint for planning and wait for implementation approval when requested.

### Day 2 exit evidence

| Acceptance check | Required evidence |
| --- | --- |
| Bare `telemetry_jsonl` | The two synthetic records are accepted in file order and wrapped with predictable import UTC from an injected clock. Sensor `uptime_ms` is preserved. |
| Recorded `received_event_jsonl` | The stored `received_at` is preserved. The complete envelope and its nested telemetry pass the v1 contracts. |
| Bad record and file error | A malformed line reports a safe reason and line number, then Replay processes the next valid line. Failure to open or read the file is reported to the caller. |
| Default privacy | With `persist_identifiers = false`, Replay processes records in memory and does not create a raw telemetry output file, even if `collector.output_path` is present. |

The [Day 2 acceptance review](#day-2-replay-acceptance) records a fresh execution of the CLI and suite against these criteria.

Handoff verification passed on November 29, 2026, Asia/Saigon. The existing 197-test suite passed, both bare fixture records passed through the parser, and the recorded envelope passed schema validation. The Mermaid source, local Markdown links, and acceptance states were checked.

Parallel hardware preparation verified COM4, 4 MB of SPI flash on the board, and an ESP-IDF v6.1.1 build of the empty firmware scaffold with a matching 4 MB configuration. See the [scaffold build evidence](#esp-idf-and-esp32-scaffold-build) for the next UART-only check.

The local [UART-only smoke test](#uart-only-smoke-test) passed on the physical board through COM4. The user observed `uptime_ms=43027` in the parser check. Actual Wi-Fi telemetry and Live Mode are separate milestones.

### Day 2 Replay input contract review

Date: November 30, 2026, Asia/Saigon.

Documented the configurable input path, the two explicit JSONL formats, and file-order processing in the [Replay input contract](../configs/README.md#day-2-replay-input-contract). Relative paths resolve from the repository root. Absolute paths are available for local configuration. The TOML comments identify the distinction between sensor uptime and host UTC import time. See the [Vietnamese learning note and diagram](learning/07-replay-input-contract.md).

| Check | Result | Evidence |
| --- | --- | --- |
| TOML template | PASS | `tomllib` parsed the template to the same values as `HEAD`. Both documented fixture paths exist. |
| Synthetic fixture contracts | PASS | Two bare records passed `parse_telemetry` and telemetry v1 validation. One recorded envelope passed received-event v1 validation. Both fixtures were rejected by the other format's schema. |
| Python regression suite | PASS | 197 tests passed with `python -m pytest -q` in the project virtual environment. |
| Documentation checks | PASS | Local Markdown links resolve and the Mermaid source contains both formats and the shared output. |
| Replay runtime | NOT RUN | The review covers the input contract. Runtime evidence for D02 and D07 is pending the adapter. |

From the repository root in Windows PowerShell, run `& .\.venv\Scripts\python.exe -m pytest tests/contracts/test_schemas.py tests/unit/test_parser.py -q` to reproduce the parser, template, and fixture checks in the test suite. Next task is the `telemetry_jsonl` Replay entry point with an injected host UTC clock.

### Day 2 bare telemetry Replay

Date: November 30, 2026, Asia/Saigon.

Added [`collector.replay`](../collector/replay.py) for bare `telemetry_jsonl`. The CLI loads the configured input format and path, then counts the envelopes produced by the iterator. The iterator streams input in file order through `parse_telemetry`, preserves `uptime_ms`, and samples an injectable clock per accepted record. See the [Vietnamese learning note](learning/08-bare-telemetry-replay.md).

| Check | Result | Evidence |
| --- | --- | --- |
| CLI fixture smoke check | PASS | The sample TOML run exited with code 0 and printed `Accepted records: 2`. |
| Replay tests | PASS | 12 tests cover v1 envelopes, file order, timestamp conversion and formatting, input paths, safe failure, and count-only output without a telemetry file. |
| Full Python suite | PASS | 209 tests passed on Python 3.14.2. |
| Recorded-envelope and invalid-line recovery | NOT RUN | The remaining Replay work covers `received_event_jsonl` and continuation after invalid input. The bare runner currently stops at the first invalid line. |
| Live, wireless, and SIEM | NOT RUN | This check exercised only synthetic offline JSONL. |

From the repository root in Windows PowerShell:

```powershell
$replayConfig = '.\configs\replay.example.toml'
& .\.venv\Scripts\python.exe -m collector.replay --config $replayConfig
& .\.venv\Scripts\python.exe -m pytest tests/unit/test_replay.py -q
& .\.venv\Scripts\python.exe -m pytest -q
```

D02 and D07 remain open for the complete Replay workload. Next task is to validate recorded envelopes and preserve their existing `received_at` values.

### Day 2 recorded envelope Replay

Date: November 30, 2026, Asia/Saigon.

The Replay CLI selects `telemetry_jsonl` or `received_event_jsonl` from TOML. Both parsers share strict decoding. For a recorded envelope, the received-event v1 schema validates the `received_at` field and applies telemetry v1 to the nested object. Replay returns the validated envelope with the timestamp string from the file. See the [Vietnamese learning note](learning/09-recorded-envelope-replay.md).

| Check | Result | Evidence |
| --- | --- | --- |
| CLI smoke checks | PASS | Bare fixture printed `Accepted records: 2`. Recorded fixture printed `Accepted records: 1`. Both commands exited with code 0. |
| Parser and Replay tests | PASS | 59 focused cases verify both paths, including exact recorded timestamps, file order with decreasing timestamps, and rejection of duplicate keys, invalid timestamp values, invalid nested telemetry, and format mismatches. The recorded fixture succeeds with a test clock that fails if called. |
| Full Python suite | PASS | 222 tests passed on Python 3.14.2. |
| Invalid-line recovery and full default privacy check | NOT RUN | The CLI currently stops at the first invalid record. Continuing past it and completing the default privacy checks belong to the next work block. |
| Live, wireless, and SIEM | NOT RUN | The checks use synthetic offline JSONL. |

From the repository root in Windows PowerShell, use the [recorded fixture configuration](../collector/README.md#offline-replay) to create the local TOML. Then run the CLI and tests.

```powershell
$replayConfig = '.\configs\replay-recorded.local.toml'
& .\.venv\Scripts\python.exe -m collector.replay --config $replayConfig
& .\.venv\Scripts\python.exe -m pytest tests/unit/test_parser.py tests/unit/test_replay.py -q
& .\.venv\Scripts\python.exe -m pytest -q
```

D02 and D07 remain open for the complete Replay workload. The next task is to continue after invalid lines, report file errors, and verify count-only output with persistence disabled.

### Day 2 Replay error recovery and default privacy

Date: November 30, 2026, Asia/Saigon.

Both Replay formats skip invalid records and report a safe reason code with the physical line number. The iterator reports through a callback or the module logger and propagates file I/O errors to its caller. At end of file, the CLI reports accepted and rejected counts when lines were skipped, then exits with code `1`. With default privacy, the CLI keeps telemetry envelopes in memory and leaves `collector.output_path` inactive. See the [Vietnamese learning note](learning/10-replay-error-recovery.md).

| Check | Result | Evidence |
| --- | --- | --- |
| CLI mixed-input smoke checks | PASS | Each format read a synthetic valid–invalid–valid file. The CLI reported line 2 as `invalid_json`, printed `Accepted records: 2` and `Rejected records: 1`, then exited with code `1`. No telemetry output file was created. |
| CLI clean smoke check | PASS | The sample bare configuration printed `Accepted records: 2` and exited with code `0`. |
| Replay tests | PASS | 23 tests cover continued iteration, safe diagnostics, missing files, a simulated read failure after a valid record, and in-memory processing with an output path configured. Both formats were tested with explicit `persist_identifiers = false` and with `[privacy]` omitted. |
| Full Python suite | PASS | 228 tests passed. |
| Live, wireless, and SIEM | NOT RUN | The checks use synthetic offline JSONL and simulated file I/O. |

From the repository root in Windows PowerShell:

```powershell
$replayConfig = '.\configs\replay.example.toml'
& .\.venv\Scripts\python.exe -m collector.replay --config $replayConfig
& .\.venv\Scripts\python.exe -m pytest tests/unit/test_replay.py -q
& .\.venv\Scripts\python.exe -m pytest -q
```

Next task is the Day 2 acceptance review. Consolidate both fixture runs, timing tests, file errors, and privacy evidence before checking D02 and D07.

### Day 2 Replay acceptance

Date: November 30, 2026, Asia/Saigon. Verification used Windows PowerShell and Python 3.14.2 from the project virtual environment.

| Check | Result | Evidence |
| --- | --- | --- |
| Offline fixture CLI runs (D02) | PASS | `telemetry_jsonl` accepted two records. `received_event_jsonl` accepted one envelope. Both processes exited with code `0`. Replay used synthetic files and required neither a serial device nor SIEM access. |
| File order and clocks (D07) | PASS | Bare telemetry kept `uptime_ms` in file order, including a decreasing-uptime case. An injected clock produced `2026-11-30T02:00:00.123Z` for both fixture records. Recorded Replay preserved `2026-10-27T02:00:00.000Z` without calling the clock and kept file order when timestamps decreased. |
| Invalid line and file errors | PASS | A `valid → invalid → valid` CLI run for each format accepted two records, rejected line 2 as `invalid_json`, and exited with code `1` after reading the file. Tests verified `FileNotFoundError` on open and propagated `OSError` on a simulated read failure after a valid record. |
| Default privacy | PASS | Neither mixed CLI run created a telemetry file at the configured output path. Tests also covered both formats with `persist_identifiers = false` and with `[privacy]` omitted. Diagnostics and summaries contained no record content. |
| Python suites | PASS | 23 Replay tests and 228 tests in the full suite passed. |
| Live, RF, Wazuh, and CI | NOT RUN | This acceptance review covers local offline Replay with synthetic JSONL. |

The pre-commit check on November 30, 2026, Asia/Saigon, passed all 228 Python tests again. The two synthetic fixture CLI runs accepted two bare records and one recorded envelope, respectively.

Run these commands from the repository root in Windows PowerShell. The recorded CLI check uses a temporary configuration file. The focused suite reproduces time, error handling, and privacy checks for both formats.

```powershell
$replayPython = '.\.venv\Scripts\python.exe'
$bareSummary = & $replayPython -m collector.replay --config .\configs\replay.example.toml
if ($LASTEXITCODE -ne 0 -or $bareSummary -cne 'Accepted records: 2') {
    throw 'Bare Replay acceptance failed.'
}
Write-Output "telemetry_jsonl: $bareSummary (exit 0)"

$recordedConfig = (New-TemporaryFile).FullName
try {
    @'
[replay]
input_format = "received_event_jsonl"
input_path = "tests/fixtures/envelopes/received-event.valid.jsonl"
'@ | Set-Content -LiteralPath $recordedConfig -Encoding ascii
    $recordedSummary = & $replayPython -m collector.replay --config $recordedConfig
    if ($LASTEXITCODE -ne 0 -or $recordedSummary -cne 'Accepted records: 1') {
        throw 'Recorded Replay acceptance failed.'
    }
    Write-Output "received_event_jsonl: $recordedSummary (exit 0)"
} finally {
    Remove-Item -LiteralPath $recordedConfig
}

& $replayPython -m pytest -p no:cacheprovider tests/unit/test_replay.py -q
& $replayPython -m pytest -q
```

D02 and D07 are accepted. The next work block is Day 3 detection and local alerts. See the [acceptance checklist](ACCEPTANCE_CHECKLIST.md#d--collector-and-replay-mode) and the [Vietnamese verification note](learning/11-day-2-replay-acceptance.md).

### Day 2 Replay with ESP32 UART smoke data

Date: November 30, 2026, Asia/Saigon. Used the existing [UART-only smoke image](#uart-only-smoke-test) and the local, Git-ignored `.tmp/uart-smoke/verify_day2_replay.py` helper. The helper accepts only the smoke image's known synthetic metadata, attaches host UTC on reception, and stages the two Replay inputs temporarily. It reports only check outcomes and board uptime.

| Check | Result | Evidence |
| --- | --- | --- |
| Windows port discovery | PASS | Windows and PySerial detected `COM4` after the board was connected. |
| Physical ESP32 USB UART | PASS | The helper opened `COM4` at 115200 baud and validated two synthetic `WIDS:` records with `uptime_ms` of `180027` and `181027`, in that order. The default sandbox reported access denied. The authorized read outside it succeeded. |
| Bare `telemetry_jsonl` | PASS | Replay returned two schema-valid envelopes in receive order, preserving both uptimes and applying the fixed UTC import clock. |
| Recorded `received_event_jsonl` | PASS | Replay returned both recorded envelopes in receive order, preserving the host reception timestamps without reading the import clock. |
| Mocked UART and regression suite | PASS | The helper skipped a diagnostic line and a synthetic record outside the allowlist. Both Replay formats passed with the allowlisted data. The full pytest suite passed 228 tests. |
| Wi-Fi RF, Live Mode, and Wazuh | NOT RUN | The board test used synthetic UART smoke telemetry. |

From the repository root on the same Windows machine, close any serial monitor and select the port shown by Windows. The helper is local to the UART smoke project.

```powershell
[System.IO.Ports.SerialPort]::GetPortNames()
$port = 'COM4'
& .\.venv\Scripts\python.exe -B .\.tmp\uart-smoke\verify_day2_replay.py --port $port
& .\.venv\Scripts\python.exe -m pytest -q
```

The next project workload is Day 3 detection and local alerts. See the [Vietnamese UART and Replay note](learning/12-day-2-esp32-uart-verification.md).

## Initial repository inspection

Inspected the current workspace on October 27, 2026:

- The directory was empty, including hidden entries (`Get-ChildItem -Force`).
- `rg --files --hidden` found no files; exit code 1 meant no matches in this empty directory.
- `git status --short --branch` and `git log -5 --oneline` returned `fatal: not a git repository (or any of the parent directories): .git`.
- No applicable `AGENTS.md` was found at the workspace root or its inspected ancestor directories.
- No firmware, backend, README, tests, dependency manifest, CI configuration, or existing project documentation was present.
- No Git initialization, commits, remote configuration, or application implementation was performed in this task.

The Git command errors establish the initial Git state; they are not application test failures.

## Foundation task — Master Prompt documentation

Scope: record lasting project rules, the four-week plan, progress tracking, overall acceptance criteria, and learning notes.

Created:

| File | Purpose |
| --- | --- |
| `AGENTS.md` | Language, scope, architecture, safety/privacy, engineering workflow, evidence, and teaching rules. |
| `docs/ROADMAP.md` | Four calendar weeks, planned milestones, dependencies, and exit criteria. |
| `docs/PROGRESS.md` | Initial state, actual changes, checks, and remaining work. |
| `docs/ACCEPTANCE_CHECKLIST.md` | Evidence-based project acceptance tracking. |
| `docs/learning/00-project-foundations.md` | Vietnamese architecture concepts, design reasoning, example, and interview questions. |

Validation:

| Check | Result | Evidence / reason |
| --- | --- | --- |
| Initial workspace inventory | PASS | Empty directory confirmed, including hidden entries. |
| Initial Git state identification | PASS | Git explicitly reported that the directory was not a repository. |
| Required documentation and learning note | PASS | All five files exist, are nonempty, and were reviewed. |
| Roadmap calendar consistency | PASS | Four contiguous seven-day weeks cover October 26–November 22, 2026 (28 days inclusive). |
| Local Markdown links and checklist state | PASS | Relative links resolve; only documentation acceptance items are checked. |
| Task scope and safety instructions | PASS | Only Markdown files added; passive-only operation, antenna gate, and evidence rules recorded. |
| Python unit tests | NOT RUN | No Python implementation or test suite exists; task is documentation-only. |
| Firmware build | NOT RUN | No firmware exists; ESP-IDF version was not inspected. |
| ESP32 live/RF test | NOT RUN | Outside task scope; hardware availability and suitable external antenna are not confirmed. |
| Wazuh ingestion / dashboard | NOT RUN | No integration was implemented or inspected. |
| CI / benchmark | NOT RUN | No CI or executable implementation exists. |

No checks were SKIPPED, and no documentation validation failures remained at task completion. PASS on these document checks does not establish runtime behavior.

Validation evidence: a one-off PowerShell check exited with code 0. It verified the exact five-file inventory, nonempty UTF-8 documents and titles, relative Markdown link targets, four contiguous calendar weeks, unique acceptance IDs, required instruction markers, and interview question count. The checklist contains **6 accepted documentation items and 43 pending items**. Instruction content and task scope were also reviewed against the user's requirements.

To inspect the delivered documents from PowerShell, start in the project directory:

```powershell
Get-ChildItem -Force -Recurse -File
Get-Content -LiteralPath .\AGENTS.md -Encoding UTF8
Get-Content -LiteralPath .\docs\ROADMAP.md -Encoding UTF8
Get-Content -LiteralPath .\docs\PROGRESS.md -Encoding UTF8
Select-String -LiteralPath .\docs\ACCEPTANCE_CHECKLIST.md -Pattern '^- \[x\]'
Get-Content -LiteralPath .\docs\learning\00-project-foundations.md -Encoding UTF8
```

## Milestone tracking

| Week | Planned dates | Actual status |
| --- | --- | --- |
| 1 | October 26–November 1 | Master Prompt foundation and Task 1 bootstrap/contracts complete; SDK verification, parser, and replay implementation remain pending. |
| 2 | November 2–8 | Not started. |
| 3 | November 9–15 | Not started. |
| 4 | November 16–22 | Not started. |

## Open prerequisites

- Confirm a suitable external antenna for ESP32-WROOM-32U before instructions that enable RF testing.
- Verify ESP-IDF in its installed terminal; `idf.py` and `IDF_PATH` were unavailable in the current shell. Python and Git versions were checked in Task 1.
- Verify serial device availability only when live work is requested; COM4 remains a user-provided hint.
- Decide remote setup and publishing in a subsequent task; local Git initialization is complete.
- Establish Wazuh deployment details and access before SIEM integration.
- Implement parser/replay behavior against the Task 1 contracts only when requested.

These prerequisites do not block documentation or later offline design work.

## Suggested next task

Wait for the user's Task 2 scope. Likely follow-up work includes verifying the SDK environment or implementing the shared parser and Replay Mode against these contracts. Task 2 has not been started.

## Week 1 — Task 1: Project Bootstrap & Architecture

Date: October 27, 2026, Asia/Saigon.

### Scope and delivered artifacts

| Requirement | Delivered evidence | Result |
| --- | --- | --- |
| Review Master Prompt artifacts | Read all five existing Markdown files; retained their content and updated ongoing rules/status where needed. | PASS |
| Requested directory layout | All 12 requested directories exist, with source or descriptive files so Git can retain them. | PASS |
| ESP-IDF and Python structure | `firmware/CMakeLists.txt`, `firmware/main/{CMakeLists.txt,main.c}`, package boundaries in `collector/` and `detection/`, and installable `pyproject.toml`. Firmware entry point is empty. | PASS |
| Telemetry contract | `schemas/telemetry-v1.schema.json`: all nine requested fields, explicit types/bounds, version `1.0`, management subtype enum, and closed properties. | PASS |
| Separate alert contract | `schemas/security-alert-v1.schema.json`: all requested fields, canonical UTC creation time, severity enum, and closed metadata-only evidence. | PASS |
| Reception time | `schemas/received-event-v1.schema.json` and architecture define host UTC `received_at` separately from boot-relative `uptime_ms`; actual timestamp attachment is future collector work. | PASS |
| Live/Replay design | Architecture defines exact `WIDS:` framing, ignored debug lines, explicit replay formats, shared validation, session/time semantics, and error-handling requirements. | PASS |
| Templates and examples | Three TOML templates, valid/invalid telemetry/alert JSON, telemetry/envelope JSONL, and serial examples using synthetic identifiers only. | PASS |
| Mermaid architecture | Full diagram in `docs/ARCHITECTURE.md`, concise diagram in `README.md`; source reviewed for complete flow. Mermaid rendering was not exercised. | PASS |
| Threat model | `docs/THREAT_MODEL.md`: scope, assets, trust boundaries, threats, controls/status, privacy, and device/detection limits. | PASS |
| Schema tests | `tests/test_schemas.py`, offline validators in `schemas/__init__.py`, and `scripts/Test-Schemas.ps1`. | PASS |
| English README | Setup, package dependencies, examples, architecture, safety, current limitations, and links. | PASS |
| Learning and records | `docs/learning/01-bootstrap-and-architecture.md`, updated instructions, roadmap, progress, and overall checklist. | PASS |
| Local Git bootstrap | `git init -b main`; ignore rules and line-ending policy added. No files staged, no commit, no remote, no push. | PASS |

### Environment and execution evidence

- Host: Windows PowerShell; Python **3.14.2**, Git **2.52.0.windows.1**.
- Dedicated `.venv`: pytest **9.1.1**, jsonschema **4.26.0**, referencing **0.37.0**, PySerial **3.5**. Global pytest was 8.3.5; global packages were not modified.
- The Windows `py -0p` launcher reported no registered interpreters, despite `python` being available. Reproduction uses `python`.
- `idf.py` was not found in the current shell and `IDF_PATH` was unset. This does not prove ESP-IDF is absent from the machine; its installed version remains unverified.
- Initial virtual environment creation failed because the sandbox temporary directory denied writes. Setting process-local `TEMP`/`TMP` to ignored `.tmp/` resolved the bootstrap step.
- A sandboxed dependency download failed DNS resolution. The approved retry downloaded dependencies from PyPI into the project `.venv` successfully.
- An initial wheel build stalled while using the sandbox's default pip cache and was interrupted. Retrying with project-local temporary/cache paths and `--no-cache-dir` completed successfully.

### Checks and outcomes

| Check / command | Result | Evidence / limit |
| --- | --- | --- |
| Local editable install: `.venv\Scripts\python.exe -m pip install --no-build-isolation --no-deps -e .` | PASS | Dependencies/build backend had already been installed in `.venv`. |
| `.venv\Scripts\python.exe -m pytest -q` | PASS | **162 passed**, no failures or skips, after fixing the initial timestamp edge case. |
| `scripts/Test-Schemas.ps1` | PASS | Same **162 tests** pass through the PowerShell helper. |
| `.venv\Scripts\python.exe -m pip check` | PASS | `No broken requirements found.` |
| Wheel build and isolated import smoke check | PASS | Built a wheel without dependency downloads, installed it under `.tmp/wheel-smoke`, and loaded all three packaged schemas plus collector/detection packages using isolated Python. |
| `.venv\Scripts\python.exe -m compileall -q collector detection schemas tests` | PASS | Python files compile. |
| Directory and Markdown-link checks | PASS | All 12 requested directories exist; relative documentation links resolve. |
| Final artifact review | PASS | 41 reviewable project files; UTF-8, trailing whitespace, JSON/TOML syntax, Markdown links/fences, and checklist state checked. Nine overall documentation/contract items accepted; runtime items remain pending. |
| Git state and ignore checks | PASS | `main` has no commits; `.venv`, `.tmp`, local configs, event/log paths, and firmware output/config are ignored. |
| ESP-IDF firmware build | NOT RUN | SDK not available in this shell; source is a scaffold, not a verified firmware build. |
| ESP32 / COM4 / RF | NOT RUN | Not required for bootstrap; suitable external antenna and hardware access unconfirmed. |
| Live collector, replay runner, detection, persistence | NOT RUN | Designed/scaffolded only; no executable pipeline exists. |
| Wazuh ingestion / dashboard | NOT RUN | No rules/deployment/integration implemented. |
| GitHub Actions / performance benchmark | NOT RUN | Workflow directory reserved; no remote run or benchmark performed. |

The first pytest run produced **156 passed and 2 failed**: trailing newline characters were incorrectly accepted in UTC strings. Adding exact timestamp lengths fixed both failures; identifier newline rejection was also covered, giving the final 162-test suite. No unresolved FAIL or SKIPPED checks remain in the schema suite. Passing schema tests does not establish a working serial parser, runtime privacy filter, or detection engine.

Overall checklist updates: B03 (architecture), B04 (versioned schemas), and B07 (documented identifier-handling policy with safe examples) are now accepted. Runtime and end-to-end acceptance items remain unchecked.

### Windows reproduction

From the repository root, use the setup/test commands in `README.md`. No ESP32 connection, flashing, RF activation, or Wazuh access is required. For a later build-only check, use the installed ESP-IDF terminal and `firmware/README.md`; confirm the SDK version first. Do not provide or execute RF tests until external antenna suitability is confirmed.

## Seven-day delivery planning

Date: November 29, 2026, Asia/Saigon.

Added the [seven-day delivery plan](DELIVERY_PLAN_7_DAYS.md), linked it from the historical roadmap, and added a [Vietnamese learning note](learning/02-seven-day-mvp-plan.md). The estimate is 30 focused hours. The plan prioritizes a reproducible offline replay, then schedules separate Live and Wazuh acceptance. No implementation milestones were started, and no acceptance items were checked by this planning task.

| Check | Result | Evidence or reason |
| --- | --- | --- |
| Repository and baseline inspection | PASS | Existing schemas, synthetic fixtures and templates are present. Firmware is a scaffold. Local `main` has no commits or remote. |
| Existing pytest suite | PASS | `.\.venv\Scripts\python.exe -m pytest -q` on Python 3.14.2 returned **162 passed**. |
| Plan and learning-note validation | PASS | Seven consecutive day rows total 30 hours. Relative Markdown links resolve. The learning note includes concepts, data flow, an example and four interview questions. |
| ESP-IDF version and build | NOT RUN | `idf.py` was unavailable in the current PowerShell session. Build is scheduled after SDK verification. |
| ESP32 Live/RF and Wazuh ingestion | NOT RUN | Outside this documentation task. Suitable antenna, authorized live setup and private Wazuh access remain unverified. |

Proposed next task: Day 1, implement and test the shared parser against the existing telemetry schema.

From the repository root on Windows PowerShell, review the plan and rerun the existing suite with the project virtual environment:

```powershell
Get-Content -LiteralPath .\docs\DELIVERY_PLAN_7_DAYS.md -Encoding UTF8
& .\.venv\Scripts\python.exe -m pytest -q
```

## Repository organization for team development

Date: November 29, 2026, Asia/Saigon.

Updated the [repository map](../README.md#repository-layout) with folder responsibilities and cross-component review guidance. The 22 maintained subdirectories now have English README files, including the [documentation index](README.md). Added a [Vietnamese learning note](learning/03-repository-organization.md) with a worked example and interview questions.

Moved the schema test suite to [`tests/contracts/`](../tests/contracts/README.md) and organized the eight fixtures under [`tests/fixtures/`](../tests/fixtures/README.md) by telemetry, host envelope, alert, and serial format. Updated the PowerShell helper, replay configuration template, and documentation links. Added a test that verifies the replay template's fixture path. Runtime modules and data contracts were preserved.

| Check | Result | Evidence or reason |
| --- | --- | --- |
| Folder coverage and Markdown links | PASS | All 22 maintained subdirectories have a README, the root tree matches the directory inventory, and local Markdown links resolve. |
| Fixture integrity | PASS | SHA-256 hashes for all eight fixture files match their pre-move values. |
| Full pytest suite and PowerShell helper | PASS | Full suite and helper each reported **163 passed**. The helper also ran from a different working directory. |
| README validation example and Python dependencies | PASS | The example loaded the relocated telemetry fixture and printed `PASS: telemetry example`. `pip check` reported no broken requirements. |
| Firmware build, ESP32 Live/RF, Wazuh and CI | NOT RUN | This task changed repository organization, fixture paths and documentation. No SDK, hardware, SIEM, or remote workflow was exercised. |

From the repository root on Windows PowerShell:

```powershell
& .\.venv\Scripts\python.exe -m pytest -q
& .\scripts\Test-Schemas.ps1
```

Proposed next task: implement the Day 1 shared parser in `collector/` using the telemetry and serial fixture groups.

## Repository readiness review

Date: November 29, 2026, Asia/Saigon.

**Ready to start Day 1, the offline shared parser.** The [architecture](ARCHITECTURE.md), [versioned contracts](../schemas/README.md), and [seven-day plan](DELIVERY_PLAN_7_DAYS.md) define the first task's inputs, expected failures, privacy constraints, and acceptance evidence. The review assessed implementation readiness against this repository's requirements. The overall checklist remains at 9 of 49 accepted items, with runtime and delivery criteria pending.

| Check or milestone | Result | Evidence or reason |
| --- | --- | --- |
| Day 1 context and host baseline | PASS | Python 3.14.2, **163 pytest tests passed**, and `pip check` reported no broken requirements. The shared parsing contract defines strict UTF-8 JSON, the versioned allowlist, and safe error reporting. |
| Package build and schema resources | PASS | Built a wheel offline and installed it into a separate target using the existing Python environment for dependencies. The package imported all three modules and loaded all three validators. The first build stalled and was interrupted. The retry used a project-local temporary directory and `--no-cache-dir`. A clean dependency install and other Python versions were outside this check. |
| Git and CI baseline for team use | FAIL | Local `main` has no first commit, the index has no files, no remote is configured, and `.github/workflows/` has guidance only. A reviewed baseline commit and an automated host test run will provide a shared reference for collaboration. |
| Repository ignore rules | PASS | `git check-ignore` matched examples for local configs, virtual environment, log/data output, captures, secrets, and generated SDK configuration. This check verifies ignore patterns. Publishing review remains a separate checklist item. |
| Replay, detection, and Live adapter behavior | NOT RUN | Collector and detector are scaffolds. Existing tests exercise schemas and fixtures. |
| SDK, ESP32 Live/RF, Wazuh and remote CI | NOT RUN | `idf.py` was unavailable and `IDF_PATH` was unset in this PowerShell session. Board, suitable external antenna, private Wazuh access, and a remote workflow run have no new verification evidence. |
| Review documentation | PASS | Checked UTF-8 Markdown, local links, and the four interview questions in the learning note. |

Before the applicable milestones:

- **Day 2 · Replay:** `collector.output_path` appears in the sample config while the default privacy policy forbids persisting telemetry envelopes. Make that path inactive under `persist_identifiers = false` and verify that default Replay creates no telemetry file.
- **Day 3 · Detection:** Define the window boundary, cooldown start, and handling of a missing BSSID. Use fixtures that assert the exact result for each decision. The numeric settings in the template are illustrative.
- **Team collaboration:** Review the initial file set, establish a Git baseline, and wire the existing Python tests into CI before relying on shared change history and merge checks.

Next task: parse and validate one complete offline telemetry record in `collector/` with `schemas.validator_for("telemetry")`. Return a typed success or a safe failure reason. Keep `WIDS:` framing and access to live input in the relevant later milestone.

Reproduce the host baseline from the repository root in Windows PowerShell:

```powershell
& .\.venv\Scripts\python.exe -m pytest -q
& .\.venv\Scripts\python.exe -m pip check
git status --short --branch
```

See the [Vietnamese learning note](learning/04-repository-readiness.md) for the distinction between implementation readiness and acceptance evidence.

## Initial Git baseline

Date: November 29, 2026, Asia/Saigon.

The initial snapshot includes the firmware scaffold, Python package boundaries, v1 data contracts, configuration examples, contract tests and synthetic fixtures, and project documentation. It provides a reference for reviewing upcoming implementation changes.

| Check | Result | Evidence or reason |
| --- | --- | --- |
| Existing Python checks | PASS | `pytest` reported **163 passed**, and `pip check` reported no broken requirements. |
| Common secret signatures | PASS | The review of candidate project files found no signatures for the token and private-key patterns checked. |
| GitHub push | NOT RUN | No remote was configured for this workspace at the time of the baseline. |
| Firmware, Live, Wazuh, and CI | NOT RUN | This task records the existing project files in Git. Runtime validation remains a separate milestone. |

From the repository root in Windows PowerShell, use `git log -1 --oneline` to see the current commit, `git status --short --branch` to inspect local changes, and `git remote` to list configured remotes. Proposed next task: implement the Day 1 shared parser.

## GitHub home page README selection

Date: November 29, 2026, Asia/Saigon.

GitHub's repository README endpoint returned `.github/README.md` before the change. GitHub gives this location priority over `README.md` at the repository root. Renamed the GitHub configuration guide to [`.github/OVERVIEW.md`](../.github/OVERVIEW.md) and updated the root README link. The root README remains the project introduction. [GitHub README selection](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes)

Local checks passed for the selection order, the preserved guide, all 138 relative Markdown links, and the existing 163 pytest tests. Firmware, hardware and Wazuh checks were not run for this documentation change.

From the repository root in Windows PowerShell, `Test-Path -LiteralPath .\.github\OVERVIEW.md` checks the guide path. The GitHub repository README endpoint reports the selected path in its `path` property.

## Day 1 shared telemetry parser

Date: November 29, 2026, Asia/Saigon.

Implemented [`parse_telemetry`](../collector/parser.py) for one complete UTF-8 JSON record. It rejects duplicate keys and non-finite literals during decoding, validates the decoded value against the existing telemetry v1 schema, and exposes safe error codes through `TelemetryParseError.code`. Exact decimal decoding accepts integer-valued literals without rounding fractional values into integers.

| Check | Result | Evidence |
| --- | --- | --- |
| Existing test baseline | PASS | 163 tests passed before implementation. |
| Parser unit tests | PASS | 34 tests cover valid input, malformed and truncated JSON, UTF-8 errors, duplicate keys, non-finite literals, invalid schema and version, exact numeric values, and clean error messages and logs. |
| Full Python suite | PASS | 197 tests passed in the project virtual environment on Python 3.14.2. |
| Direct parser smoke check | PASS | Valid telemetry parsed. Invalid fixture, truncated JSON, duplicate key, non-finite literal, and invalid UTF-8 each produced the expected safe code. |
| Dependency check | PASS | `pip check` reported no broken requirements. |
| Live, Replay, firmware and Wazuh | NOT RUN | This task validates one offline record through the shared parser. Adapter integration and hardware work have separate milestones. |

From the repository root in Windows PowerShell:

```powershell
& .\.venv\Scripts\python.exe -m pytest tests/unit/test_parser.py -q
& .\.venv\Scripts\python.exe -m pytest -q
```

Acceptance item D04 is supported by the focused suite. Next task: call the shared parser from the offline Replay adapter and implement the agreed `received_at` semantics. See the [Vietnamese learning note](learning/05-telemetry-parser.md).

## ESP-IDF and ESP32 scaffold build

Date: November 29, 2026, Asia/Saigon.

| Check | Result | Evidence |
| --- | --- | --- |
| Windows USB serial enumeration | PASS | PySerial 3.5 listed `COM4`. This is the detected port for the session and is configurable. |
| Host and SDK versions | PASS | The user ran `idf.py --version` in the ESP-IDF terminal and obtained **v6.1.1**. Local checks confirmed Python **3.14.2** and Git **2.52.0.windows.1**. The [firmware guide](../firmware/README.md) documents Windows setup and reproduction. |
| ESP32 scaffold build | PASS | The user's `idf.py -DIDF_TARGET=esp32 build` output ended in `Project build complete`. The local `firmware/build/esp32_wids.bin` is **142,112 bytes**. Generated build metadata confirms target `esp32` and configured SPI flash size **2 MB**. |
| Chip and SPI flash identification | PASS | The user entered Download Mode with BOOT and EN after an automatic reset returned `0x13`. esptool **v5.7.0** reported **ESP32-D0WD-V3 (rev v3.0)** and **4 MB** on COM4. The board's MAC is omitted from the project evidence. |
| ESP32 scaffold rebuild with 4 MB | PASS | The initial automated attempt failed at the Xtensa compiler query. A retry using ESP-IDF v6.1.1 completed. Both the generated config and flasher arguments report **4 MB**, and `esp32_wids.bin` is **142,112 bytes**. The per-machine `sdkconfig` and build artifacts are Git-ignored. |
| Runtime UART from the isolated smoke image | PASS | The user verified one synthetic record through COM4 and the shared parser. See [UART-only smoke test](#uart-only-smoke-test). |
| Actual Wi-Fi telemetry and Live Mode | NOT RUN | The smoke app exercises USB–UART with synthetic telemetry. RF testing requires a suitable antenna and authorized lab scope, and Live Mode requires its adapter. |

B01 now has environment evidence. The board identification verifies the chip and flash size. The isolated UART smoke verifies the hardware transport. C01 and C07 require evidence from the passive sensor firmware. A suitable antenna and authorized lab scope still need confirmation before RF testing. The next software workload is Day 2 Replay. See the [Vietnamese build note](learning/06-esp-idf-scaffold-build.md).

## UART-only smoke test

Date: November 29, 2026, Asia/Saigon.

The local, Git-ignored `.tmp/uart-smoke` project emits one `WIDS:{JSON}` record per second over UART0 at 115200 baud. The values representing a wireless observation are synthetic and the uptime comes from the board timer. The host helper reads a complete prefixed line and passes its JSON to `collector.parser.parse_telemetry`.

| Check | Result | Evidence |
| --- | --- | --- |
| Isolated UART smoke build | PASS | ESP-IDF v6.1.1 built `esp32_wids_uart_smoke.bin` (125,600 bytes). Generated metadata confirmed ESP32 target, 4 MB flash, UART0 at 115200 baud, manual bootloader reset, and no `esp_wifi` build component. |
| Wire format and simulated serial | PASS | The JSON generated from the firmware format string passed telemetry v1 validation. A mocked serial stream exercised a diagnostic line followed by a valid record and an invalid `WIDS:` line. The existing 197 Python tests passed. |
| Physical UART parser check | PASS | The user ran `verify_uart.py --port COM4` on Windows and observed `PASS: UART smoke record accepted on COM4, uptime_ms=43027`. This is runtime evidence from the user's board. |

Flashing replaces the board's existing application firmware. In an ESP-IDF terminal opened at the repository root, enter the local project. Enter Download Mode manually by holding BOOT, pressing and releasing EN, then releasing BOOT. This project's flash settings preserve the manual bootloader sequence. Then run:

```powershell
$port = 'COM4'
Set-Location -LiteralPath .\.tmp\uart-smoke
idf.py -p $port flash
```

After successful flashing, press EN once with BOOT released to start the UART application. In a separate PowerShell at the repository root, use the project Python environment and close any existing serial monitor first:

```powershell
$port = 'COM4'
& .\.venv\Scripts\python.exe .\.tmp\uart-smoke\verify_uart.py --port $port
```

The observed result confirms the physical ESP32 → COM4 → Python → parser path for one synthetic record. The smoke check leaves C05, C07, and D01 open for the passive sensor and Live adapter milestones.

## Updating this record

For every subsequent task, record the date, requested scope, files changed, actual commands/checks and their PASS/FAIL/SKIPPED/NOT RUN results, evidence locations, unresolved issues, and proposed next task. Keep real MAC/BSSID, credentials, and sensitive captures out of evidence committed to the repository.
