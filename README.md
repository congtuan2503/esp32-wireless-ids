# ESP32-WIDS

**ESP32 Wireless Threat Detection & SOC Integration** is an authorized-lab project using an ESP32 passive wireless sensor, a Python collector/detection engine, and Wazuh for SOC investigation.

Project window: **October 26–November 22, 2026**.

## Current status

The repository provides an ESP-IDF scaffold, versioned schemas, synthetic fixtures, configuration templates, architecture, and a threat model. The offline Replay runner validates bare telemetry and recorded envelopes. It assigns UTC import time to bare telemetry and preserves timestamps in recorded envelopes. [Offline Replay](collector/README.md#offline-replay)

Replay reports and skips invalid records, then continues in file order. Opt-in detection sends the resulting envelopes to the burst rule and writes validated, privacy-filtered JSONL alerts. The serial collector, wireless capture, Wazuh, and GitHub Actions are planned. [Local alert demo](collector/README.md#local-security-alert-demo) · [Progress and test evidence](docs/PROGRESS.md)

## Architecture

```mermaid
flowchart LR
    Sensor["ESP32 passive sensor"] -->|"USB Serial: WIDS: + JSON"| Live["Live adapter"]
    File["Synthetic / sanitized replay"] --> Replay["Replay adapter"]
    Live --> Validate["Shared validation + UTC reception envelope"]
    Replay --> Validate
    Validate --> Detect["Detection engine"]
    Detect --> Privacy["Privacy filter + alert validation"]
    Privacy --> JSON["JSON security alert logs"]
    JSON --> Agent["Wazuh Agent"] --> SIEM["Private Wazuh SIEM"] --> SOC["SOC dashboard"]
```

This is the target flow. The [full architecture](docs/ARCHITECTURE.md) defines framing, error paths, field types, timing, and component status.

## Repository layout

```text
.
├── firmware/            ESP-IDF project and sensor entry point
│   └── main/            Application entry point and component registration
├── collector/           Shared parsing, offline Replay, and local alert output
├── detection/           Python detection and alert generation boundary
├── schemas/             Versioned JSON contracts and bundled validators
├── configs/             Tracked TOML templates and ignored local overrides
├── tests/               Automated checks and synthetic input data
│   ├── contracts/       Schema, fixture, and configuration checks
│   ├── unit/            Tests for the telemetry parser, Replay, and detector
│   └── fixtures/        Examples grouped by data format
│       ├── telemetry/   Bare sensor telemetry in JSON and JSONL
│       ├── envelopes/   Host reception envelopes in JSONL
│       ├── alerts/      Security alert examples in JSON
│       └── serial/      Synthetic WIDS: lines and device diagnostics
├── wazuh/               Private SIEM integration
│   ├── deployment/      Agent wiring and deployment documentation
│   └── rules/           Manager rules, decoders, and mapping documentation
├── scripts/             Developer commands for repeatable local checks
├── docs/                Architecture, planning, and verification records
│   ├── learning/        Vietnamese explanations and interview preparation
│   └── playbooks/       SOC investigation and operational recovery procedures
└── .github/             GitHub repository configuration
    └── workflows/       GitHub Actions workflows and CI guidance
```

Each maintained directory has a guide covering its purpose, current contents, and where related changes belong. Start with the guide closest to the files you are changing. The GitHub configuration guide is named `OVERVIEW.md` so the repository home page displays this root README.

Local tooling creates ignored directories such as `.venv/` for Python, `build/` for build output, `.pytest_cache/` for test metadata, and `.tmp/` for temporary files. Local data, logs, and captures also belong in ignored paths.

| Work area | Start here | Check related changes with |
| --- | --- | --- |
| Embedded sensor | [Firmware](firmware/README.md) | Collector and contract reviewers when serial framing or telemetry changes. |
| Input and detection | [Collector](collector/README.md) and [Detection](detection/README.md) | The other Python area when shared validation, timing, or alert output changes. |
| Data contracts | [Schemas](schemas/README.md) and [Tests](tests/README.md) | Producers and consumers affected by schema changes. Update the matching fixture group and contract checks. |
| Configuration and tooling | [Configs](configs/README.md), [Scripts](scripts/README.md), and [GitHub](.github/OVERVIEW.md) | The component that reads the settings or runs the check. |
| SOC integration | [Wazuh](wazuh/README.md) and [SOC playbooks](docs/playbooks/README.md) | Detection and SOC reviewers when alert fields, rules, or triage change. |
| Project records | [Docs index](docs/README.md) | The applicable checklist and progress entry when recording verification. |

## Python setup on Windows 11

Run from this repository's root in PowerShell. Python **3.11–3.14** is the declared range; the current verification environment is **3.14.2**. Other versions in that range are not yet tested. Use `python` rather than assuming the Windows `py` launcher has registered interpreters.

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e '.[dev,live]'
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pip check
```

No shell activation or execution-policy change is needed. Runtime validation uses `jsonschema` with format-checking extras and `referencing`; development uses `pytest`; the optional `live` extra installs PySerial for future serial work. Version ranges are in [pyproject.toml](pyproject.toml); they are not a dependency lockfile. Never replace the ESP-IDF-managed Python environment with this host environment.

If sandboxed Windows execution denies access to its temporary directory, use a writable project-local temporary directory for that shell, then repeat setup:

```powershell
New-Item -ItemType Directory -Force .tmp | Out-Null
$env:TEMP = (Resolve-Path .tmp).Path
$env:TMP = $env:TEMP
```

Alternatively run the tests through the helper:

```powershell
& .\scripts\Test-Schemas.ps1
```

If script execution is restricted, use the direct Python test command above. The helper uses the project's `.venv` and propagates pytest's exit code.

## Contracts and examples

- Firmware serial record: `WIDS:{JSON}` followed by a newline; debug lines without that exact prefix are ignored by the planned collector.
- Replay uses explicit `telemetry_jsonl` or `received_event_jsonl` input. Each line contains one JSON object. The separate `serial_text` format is reserved for later work.
- `uptime_ms` is milliseconds since ESP32 boot, **not Unix time**. Python will add UTC `received_at` to a separate [host envelope](schemas/received-event-v1.schema.json).
- [Telemetry schema](schemas/telemetry-v1.schema.json) and [alert schema](schemas/security-alert-v1.schema.json) reject extra fields and unsupported versions. Format checking is enabled by the bundled validator.
- [Fixture descriptions](tests/fixtures/README.md) identify which examples intentionally fail validation. All published fixture addresses are synthetic.

For an offline validation example, after installation:

```powershell
@'
import json
from pathlib import Path
from schemas import validator_for

event = json.loads(Path("tests/fixtures/telemetry/telemetry.valid.json").read_text(encoding="utf-8"))
validator_for("telemetry").validate(event)
print("PASS: telemetry example")
'@ | .\.venv\Scripts\python.exe -
```

Config templates are documented in [configs/README.md](configs/README.md). There is no executable collector CLI yet. ESP-IDF build prerequisites and the unverified build status are documented in [firmware/README.md](firmware/README.md).

## Safety and limitations

Use only passive monitoring in an authorized laboratory. Do not transmit deauthentication frames, inject packets, or collect/store Wi-Fi payloads or credentials. Confirm a suitable external antenna for ESP32-WROOM-32U before enabling RF; antenna suitability is not yet confirmed. No RF execution is required for this task.

Keep real MAC/BSSID and sensitive captures out of GitHub, logs shared publicly, and screenshots. Apply the designed privacy filter before future persistence; the config flags alone are not implemented controls. Keep the Wazuh dashboard private. Read the [threat model](docs/THREAT_MODEL.md) for visibility, authenticity, timing, and device limitations.

## Planning and contribution

Follow [AGENTS.md](AGENTS.md), the [roadmap](docs/ROADMAP.md), and the [acceptance checklist](docs/ACCEPTANCE_CHECKLIST.md). Primary technical documents and source code are in English; explanations and learning notes are in Vietnamese.

Task 1 initialized the local repository on `main`. See the [progress log](docs/PROGRESS.md#initial-git-baseline) for the first commit's scope and verification. Before publishing, review the staged contents for real identifiers and secrets.
