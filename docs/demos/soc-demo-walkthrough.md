# From 20 frames to a SOC decision

**Day 7 · Block 3B · 10 minutes** | [Vietnamese presenter script](../learning/28-soc-demo-walkthrough.md) · [Recorded F07 evidence](../evidence/live-to-wazuh-f07.md) · [Troubleshooting](#troubleshooting)

Show why one extra frame changes the detector's decision, then use a separate, recorded Wazuh event to decide whether to escalate. Both modes run the same synthetic Replay locally. Choose the evidence source for stage 5 before starting.

| Mode | What to have ready | What the audience will see |
| --- | --- | --- |
| **Offline (default)** | Local checkout, installed Python environment, F07 evidence open locally | Fresh Replay results and a review of the December 23 lab record. No board, network or SIEM connection needed. |
| **Hybrid (optional)** | Same setup plus an authorized, private Dashboard session with historical Events access | The same Replay results and a read-only lookup of the original F07 event. Switch to Offline if unavailable. |

## Before the clock starts

From the repository root in Windows 11 PowerShell, complete [Python setup](../../README.md#python-setup-on-windows-11) once. Keep one shell open for all three PowerShell blocks. The helper uses the [collector demo](../../collector/README.md#local-security-alert-demo) settings, a new directory and a separate file per scenario. Leave the watched Agent log untouched. Only use the synthetic fixtures provided.

```powershell
$demoPython = '.\.venv\Scripts\python.exe'
$demoRoot = ".tmp/soc-demo-$(New-Guid)"
& $demoPython -B -c "import collector.replay, schemas"
if ($LASTEXITCODE -ne 0) { throw "Check the project environment." }
New-Item -ItemType Directory -Path $demoRoot -ErrorAction Stop | Out-Null

function Invoke-WidsDemoReplay {
    param([ValidateSet('benign','positive')][string]$Scenario)
    $config = "$demoRoot/$Scenario.toml"
    $snapshot = "$demoRoot/$Scenario.alerts.jsonl"
    $raw = "$demoRoot/$Scenario.raw.jsonl"
    @"
[replay]
input_format = "telemetry_jsonl"
input_path = "tests/fixtures/telemetry/management-burst.$Scenario.jsonl"
detection_config_path = "configs/detection.example.toml"

[alerts]
output_path = "$snapshot"

[collector]
output_path = "$raw"
"@ | Set-Content -LiteralPath $config -Encoding ascii -ErrorAction Stop

    $result = & $demoPython -B -m collector.replay --config $config
    if ($LASTEXITCODE -ne 0) { throw "Replay failed for $Scenario." }
    $result
    $records, $alerts = if ($Scenario -eq 'benign') { 19, 0 } else { 20, 1 }
    $lines = @(Get-Content -LiteralPath $snapshot -ErrorAction Stop)
    if ($result -notcontains "Accepted records: $records" -or
        $result -notcontains "Alerts written: $alerts" -or
        $lines.Count -ne $alerts -or (Test-Path -LiteralPath $raw)) {
        throw "Unexpected counts or raw telemetry output for $Scenario."
    }
}
```

## 1. Explain the two paths · 0:00–1:00

The ESP32 observes management metadata passively. Live and Replay share validation and burst detection. Follow the Replay path today. The Live path shows the **recorded F07 lab session** with simulated Serial and real private Wazuh services.

```mermaid
flowchart TD
    A["Today · Synthetic JSONL"] --> B["Replay · validate and detect"]
    B --> C["Local snapshots · stop here"]
    D["Dec 23 · Simulated Serial"] --> E["Live · validate and detect"]
    E --> F["Append to watched JSONL"]
    F --> G["Agent → Manager → Indexer"]
    G --> H["Private Dashboard · F07"]
```

Use the [existing interactive model](../learning/25-wids-flow.html) locally to illustrate the frame counter. It shows embedded examples. The terminal supplies today's results.

## 2. Establish the baseline · 1:00–2:00

```powershell
Invoke-WidsDemoReplay -Scenario benign
```

Expect `Accepted records: 19` and `Alerts written: 0`. The snapshot exists and is empty. Exit code 0 means no input rejection. This fixture tests the value immediately below the threshold. Zero alerts alone cannot establish that a network is safe.

## 3. Reach the threshold · 2:00–3:00

```powershell
Invoke-WidsDemoReplay -Scenario positive
Get-Content -LiteralPath "$demoRoot/positive.alerts.jsonl" -ErrorAction Stop
```

Expect `Accepted records: 20` and `Alerts written: 1`. Each command starts a fresh detector. The two runs never add up to 39. Replay replaces its output snapshot on completion, so the two paths preserve both results.

The [sample rule](../../configs/detection.example.toml) counts by sensor, BSSID and subtype using sensor uptime. In the positive fixture all 20 events fit in the last 10 seconds at uptime 2,000 ms. The 20th triggers the alert immediately. A 30-second cooldown suppresses repeated alerts for that group.

## 4. Read the alert · 3:00–4:30

Compare the line on screen with this example reconstructed from the **recorded F07 fields**. Today's Replay timestamp will differ. The [serializer](../../collector/alerts.py) builds a new object and validates it against [security-alert v1](../../schemas/security-alert-v1.schema.json) before publication.

```json
{
  "project": "ESP32-WIDS",
  "schema_version": "1.0",
  "rule_id": "WIDS-MGMT-BURST",
  "event_type": "management_frame_burst",
  "sensor_id": "lab-sensor-01",
  "severity": "medium",
  "timestamp": "2026-12-23T12:46:20.044Z",
  "evidence": {
    "frame_subtype": "deauthentication",
    "event_count": 20,
    "threshold": 20,
    "window_ms": 10000,
    "bssid": null
  }
}
```

| Read aloud | What to verify |
| --- | --- |
| Which detector fired? | `project` and `schema_version` identify the contract. `rule_id` identifies the application rule and `event_type` names the event family. |
| Where and when? | `sensor_id` identifies the synthetic source. `timestamp` is host alert creation time in UTC. Sensor uptime drives the window. |
| Why did it fire? | `frame_subtype` identifies the group. `event_count` reached `threshold` within `window_ms`. |
| What can we share? | `severity` is the application's priority. Confirm `bssid` is JSON null and source and destination MAC fields are absent. AP attribution requires independent context. |

## 5. Correlate one historical event · 4:30–6:30

**Switch evidence now.** Today's snapshot stays on disk. The Wazuh ID below belongs exclusively to the December 23 F07 session.

| Separate observation | What it demonstrates |
| --- | --- |
| [Physical ESP32, Dec 23](../PROGRESS.md#live-to-wazuh-block-4-offline-verification) | USB Serial delivered 126 beacons and 3 probe responses. Zero alerts. No physical burst was tested. |
| [Replay, Dec 11](../PROGRESS.md#december-11-block-3-live-wazuh-verification) | An operator manually appended synthetic alerts to the watched file. Wazuh received them. |
| [F07, Dec 23](../evidence/live-to-wazuh-f07.md#evidence-chain) | Live automatically appended one alert from simulated Serial. Manager and Dashboard matched while Live was running. |

**In Offline mode**, open the F07 evidence chain. Compare the Source, Forwarding, Manager and Dashboard rows. The Agent reported one additional event and zero drops. Describe this as a review of a previous run.

**In Hybrid mode**, use the [private Dashboard connection](../PROGRESS.md#december-11-f05-private-dashboard-access) already authorized for the lab. Keep login details and unrelated host data off screen. In **Events**, select December 23, 2026, 12:45–12:50 UTC (19:45–19:50 Asia/Saigon). Filter with `agent.id: "002" AND rule.id: "110100"`. Expand the matching record privately. Show only the sanitized fields below. If the event is missing or fields disagree, report the lookup as unverified and return to Offline. Do not republish.

| F07 correlation key | Expected in the recorded Manager and Dashboard event |
| --- | --- |
| Wazuh alert ID and Agent | `1798029980.12275` · `002` |
| Source UTC and Manager UTC | `12:46:20.044Z` and `12:46:20.783Z` on December 23, 2026 |
| Sensor and application rule | `lab-sensor-01` · `WIDS-MGMT-BURST` |
| [Wazuh rule](../../wazuh/rules/esp32-wids_rules.xml) and level | `110100` · `7`, mapped from application severity `medium` |
| Evidence | Deauthentication, count 20, threshold 20, window 10,000 ms |

Match the ID, timestamps and context together. Rule ID alone can match many events. The Dashboard may display counters and null as strings. Check the original JSON for types.

## 6. Make a triage decision · 6:30–9:00

Ask the audience what would change if the test were unscheduled. Follow the [SOC playbook](../playbooks/wids-mgmt-burst-triage.md) and record the reason for the decision.

```mermaid
flowchart TD
    A["Check sensor, time and test record"] --> B{"Planned test matches?"}
    B -->|Yes| C["Close as expected test"]
    B -->|No| D["Review AP logs, changes and client impact"]
    D --> E{"Documented benign cause?"}
    E -->|Yes| F["Close with supporting evidence"]
    E -->|No| G{"Corroborated recurrence or matching outage?"}
    G -->|Yes| H["Escalate to SOC or network owner"]
    G -->|No| I["Keep open and request context"]
```

**Sample investigation report · DEMO-001** (illustration only, no ticket created)

| Field | Analyst entry |
| --- | --- |
| Signal | F07 alert `1798029980.12275`, medium, Wazuh level 7 |
| Observation | `lab-sensor-01` reached 20 deauthentication events in the configured 10-second window. |
| Investigation | The sensor, source UTC and counters match the scheduled simulated Serial session. The Manager and Dashboard IDs agree. |
| Impact and limits | No service impact established. Redacted BSSID limits attribution. |
| Disposition | Close as expected synthetic activity. Retain the [F07 record](../evidence/live-to-wazuh-f07.md) as justification. |

## 7. Close the demo · 9:00–10:00

Replay exercised the boundary, a physical sensor delivered metadata, and F07 confirmed automatic delivery in the lab. Field detection accuracy, a physical burst, multi-site operation and performance targets remain unverified. A burst warrants investigation. It cannot establish intent or a successful attack. See the [acceptance checklist](../ACCEPTANCE_CHECKLIST.md).

## Troubleshooting

| Symptom | Action |
| --- | --- |
| Import fails or the helper is missing | Confirm the repository root and virtual environment. Rerun preparation in the same shell. |
| Only two accepted records appear | The Quick Start counts records only. Use the helper above to enable detection and the two burst fixtures. |
| Nonzero exit, wrong counts or unexpected raw file | Stop presenting the output. Check the safe CLI diagnostic, fixture, TOML and destination. Start again with a fresh directory. A failed run may leave an old snapshot. |
| Dashboard unavailable or event outside retention | Use the saved evidence. Check timezone, filters and permissions separately with the [recovery guide](../playbooks/wazuh-ingestion-recovery.md). A new local Replay will not populate Events. |
| HTML or diagrams unavailable | Use the terminal counts, correlation table and [text playbook](../playbooks/wids-mgmt-burst-triage.md). No network access is required for the local files. |
