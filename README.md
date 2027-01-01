# ESP32-WIDS

[![Windows offline CI on main](https://github.com/congtuan2503/esp32-wireless-ids/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/congtuan2503/esp32-wireless-ids/actions/workflows/ci.yml?query=branch%3Amain)

ESP32-WIDS is a passive wireless intrusion detection system for authorized labs. It checks Wi-Fi management metadata for bursts of deauthentication or disassociation frames. A burst gives an analyst a reason to investigate. It cannot establish intent or prove a successful attack.

**Try it offline.** Replay uses synthetic files and runs without an ESP32, a serial port or a Wazuh deployment. [Run the alert demo](#reproduce-the-burst-boundary) · [Review the evidence](#current-status) · [Find a component](#repository-layout)

**Present the [10-minute SOC demo](docs/demos/soc-demo-walkthrough.md).** Compare 19 and 20 frames locally, then review a separate Wazuh event and decide whether to escalate. [Vietnamese presenter script](docs/learning/28-soc-demo-walkthrough.md)

## Python setup on Windows 11

Run PowerShell from the repository root. Use a separate host environment from ESP-IDF. [pyproject.toml](pyproject.toml) declares Python 3.11–3.14. The Windows checks used Python 3.14.2. A new environment needs access to the Python packages during installation.

```powershell
python --version
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -e '.[dev,live]'
& .\.venv\Scripts\python.exe -m pip check
```

The `dev` extra installs pytest. The `live` extra adds PySerial for the Live API. Replay works without PySerial. If this environment is already set up, start here.

```powershell
& .\.venv\Scripts\python.exe -m collector.replay --config .\configs\replay.example.toml
```

Expect `Accepted records: 2` and exit code `0`. This example validates input only. It leaves telemetry in memory and creates no alert file.

### Reproduce the burst boundary

Run the [PowerShell alert demo](collector/README.md#local-security-alert-demo) from the same directory. It creates two TOML files in a fresh ignored folder under `.tmp/`, enables the [sample rule](configs/detection.example.toml) and checks the output files. Both inputs contain synthetic events in one group within 10 seconds.

| Input | Accepted | Expected alert snapshot |
| --- | ---: | --- |
| [Benign](tests/fixtures/telemetry/management-burst.benign.jsonl) | 19 | Empty `benign.alerts.jsonl` |
| [Positive](tests/fixtures/telemetry/management-burst.positive.jsonl) | 20 | One `WIDS-MGMT-BURST` in `positive.alerts.jsonl` |

The 20th event reaches the threshold. Check `event_count = 20`, `threshold = 20`, `window_ms = 10000` and `bssid = null` in the alert's `evidence`. The timestamp reflects host UTC at alert creation. Each completed run replaces its snapshot. Use separate paths to keep both results.

## Current status

The [evidence matrix](docs/evidence/final-evidence-review.md) separates physical reception, synthetic detection, private Wazuh observations and hosted CI. The recorded sensor session contained no qualifying burst. The Dashboard demonstration used simulated Serial.

| What was verified | Evidence and limits |
| --- | --- |
| Physical sensor and Live input | [December 23](docs/PROGRESS.md#live-to-wazuh-block-4-offline-verification) · 129 valid records over USB Serial on channel 11. The passive session contained no qualifying burst. |
| Live and Replay detection | [Simulated serial parity](docs/PROGRESS.md#day-4-live-and-replay-parity) · Identical synthetic inputs produced matching decisions and filtered alerts with controlled clocks. |
| Private Wazuh ingestion | [F07 accepted](docs/evidence/live-to-wazuh-f07.md) · The running Live collector automatically appended one redacted synthetic burst alert. Manager and Dashboard matched rule `110100`, level `7`, before shutdown. |
| Offline tests and delivery | Local Windows and [GitHub Actions on PR #2](docs/evidence/github-actions-g02.md#remote-evidence) each reported 463 passes and one [known PowerShell XFAIL](docs/evidence/live-to-wazuh-f07.md#windows-shutdown). See the [publication review](docs/evidence/publication-review-g08.md) and [acceptance checklist](docs/ACCEPTANCE_CHECKLIST.md). |

## Architecture

```mermaid
flowchart TD
    Device["ESP32 sensor"] -->|USB Serial| Live["Live Python API"]
    File["Synthetic JSONL"] --> Replay["Replay CLI"]
    Live --> Validate["Shared validation and UTC envelope"]
    Replay --> Validate
    Validate -->|Detection enabled| Rule["Burst detector"]
    Rule -->|Live| Decision["In-memory decision"]
    Decision --> Writer["Live CLI and continuous writer"]
    Writer -->|Append and flush| Log["Watched JSONL log"]
    Rule -->|Replay| Snapshot["Redacted alert snapshot"]
    Snapshot -.->|Manual Replay demo only| Log
    Log --> Agent["Windows Wazuh Agent"]
    Agent --> Manager["Private Manager and Indexer"]
    Manager --> Dashboard["SOC Dashboard"]
```

The [Live CLI](collector/README.md#live-cli) publishes each decision while the collector runs. The [private lab verification](docs/evidence/live-to-wazuh-f07.md) substituted synthetic Serial at the input. The dashed step is the earlier [manual Replay demo](wazuh/deployment/README.md#publish-a-synthetic-alert). Keep the snapshot separate from the log watched by the Agent.

## Contracts and examples

Copy machine-specific settings into ignored `configs/*.local.toml` files. The CLI resolves `--config` from the current directory and relative paths inside the Replay TOML from the repository root in this checkout.

| Setting or interface | Behavior |
| --- | --- |
| [Replay input](configs/README.md#day-2-replay-input-contract) | Choose `telemetry_jsonl` for bare records or `received_event_jsonl` for recorded envelopes. Use one JSON object per line without a serial prefix. |
| [Live API](collector/README.md#live-serial-adapter) | Configure the port and baud rate locally. Only lines starting with the exact `WIDS:` prefix enter the parser. Debug text is discarded. |
| [Time and ordering](docs/ARCHITECTURE.md#host-reception-time-and-event-envelope) | Sensor `uptime_ms` measures milliseconds since boot. Live stamps receipt in UTC. Replay keeps file order and preserves recorded `received_at`, assigning import UTC to bare telemetry. |
| [Detection](configs/README.md#day-3-detection-configuration) | Set `replay.detection_config_path` and `alerts.output_path` for Replay alerts. The example groups by sensor, BSSID and subtype with a 30-second cooldown. |
| [Schema checks](schemas/README.md) | Versioned telemetry, reception envelopes and alerts reject unknown fields. Schema validation alone cannot sanitize a real identifier. |

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Python cannot import a package | Use the project interpreter from the root. Repeat the editable install and `pip check` above. |
| Input is rejected or the CLI exits with `1` | Check the reported line and [safe reason code](collector/README.md). Match the selected format and remove serial framing from Replay fixtures. A completed run can still publish valid alerts after skipping bad records. |
| No alert file or an unexpected count | Check both detection and output paths, then the rule's enabled flag, subtype, group and uptime window. The two-record Quick Start only validates input. |
| A previous snapshot remains after a failure | Check the exit code and the diagnostic before reusing a file. Fatal errors preserve the previous snapshot. Choose a writable destination distinct from input and configuration. |
| Local alert exists but the Dashboard is empty | Follow the [ingestion recovery playbook](docs/playbooks/wazuh-ingestion-recovery.md#locate-the-missing-alert). Check the appended line, Agent, Manager match and time filter. Keep Dashboard access private. |

Run the [offline Python suite](tests/README.md) with a fresh temporary directory. If Windows denies access, check the directory permissions in the current shell. The [schema helper](scripts/README.md) runs only the contract file.

```powershell
& .\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --basetemp ".tmp/pytest-$(New-Guid)"
```

## Safety and limitations

Monitor only an explicitly authorized lab. The firmware defaults to RF off. Each ESP32-WROOM-32U setup requires a suitable external antenna. Coverage is limited to one configured 2.4 GHz channel and lab BSSID. Interference, driver filtering and queue drops can hide events. Use synthetic Replay to exercise suspicious patterns. Never inject frames or collect payloads or credentials.

Keep real MACs, BSSIDs, captures and secrets out of shared logs, screenshots and Git. The alert writer omits source and destination addresses and clears the evidence BSSID. Use a non-identifying sensor ID. Review the [threat model](docs/THREAT_MODEL.md) and [private Dashboard access procedure](docs/playbooks/wazuh-ingestion-recovery.md#verify-private-dashboard-access).

## Repository layout

| Work area | Guides |
| --- | --- |
| Sensor and transport | [Firmware](firmware/README.md) · [Collector](collector/README.md) · [Architecture](docs/ARCHITECTURE.md) |
| Decisions and data | [Detection](detection/README.md) · [Contracts](schemas/README.md) · [Configuration](configs/README.md) |
| Verification | [Tests](tests/README.md) · [Synthetic fixtures](tests/fixtures/README.md) · [Scripts](scripts/README.md) · [CI status](.github/workflows/README.md) |
| SOC operations | [Wazuh](wazuh/README.md) · [Deployment](wazuh/deployment/README.md) · [Triage](docs/playbooks/wids-mgmt-burst-triage.md) |
| Project records | [Docs index](docs/README.md) · [Progress](docs/PROGRESS.md) · [Vietnamese learning notes](docs/learning/README.md) |

## Planning and contribution

Follow [AGENTS.md](AGENTS.md) and the [GitHub guide](.github/OVERVIEW.md). The [roadmap](docs/ROADMAP.md) records the original plan. Use the [progress log](docs/PROGRESS.md#start-the-next-session-here) for the current milestone. Keep technical documentation in English and learning notes in Vietnamese. Review the exact files intended for publication before sharing.
