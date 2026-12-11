# ESP32-WIDS — Progress

Project window: **October 26–November 22, 2026**.
Last updated: **December 11, 2026**, Asia/Saigon.

## Current status

**Day 6 Wazuh and SOC acceptance complete.** F01–F06 have evidence. Azure denies direct Dashboard HTTPS, and a fresh SSH tunnel still returns the expected synthetic alert. [F05 access verification](#december-11-f05-private-dashboard-access)

**Day 6 block 4 recovery verified.** The Windows project Agent was stopped and started once. A fresh synthetic Replay alert reached the Manager and Dashboard after the Agent resumed collecting. F04 and F06 have evidence. [Block 4 evidence](#december-11-block-4-soc-triage-and-ingestion-recovery)

**Day 6 block 3 verified.** Both synthetic Replay alerts reached the Dashboard as rule `110100`, level `7`, for Agent `002`. The Dashboard timestamps match both Manager records to the millisecond. F03 has end-to-end ingestion evidence. [Block 3 evidence](#december-11-block-3-live-wazuh-verification)

**Day 5 physical Live verified in the lab.** The ESP32 received a beacon on channel 11 and the Windows collector accepted its telemetry over COM4. B02, C07, and G04 have evidence. [Physical Live evidence](#december-5-physical-live-lab-run)

**Day 5 offline verification complete.** C01–C06 have build, source review, synthetic test, or documentation evidence. [Block 4 evidence](#day-5-block-4-offline-firmware-evidence)

**Day 5 block 3 verified.** Both clean builds passed on ESP-IDF `v6.1.1` and the firmware's synthetic wire output passed the existing Live adapter. C01 has build evidence. [Build and contract evidence](#day-5-block-3-clean-build-and-wire-contract)

**Day 5 block 2 implemented and verified offline.** The passive sensor filters to one lab channel and BSSID, queues metadata, and writes telemetry v1 over UART. The ESP32 builds and native C checks passed. [Firmware evidence](#day-5-block-2-passive-sensor-firmware)

**Day 5 block 1 complete.** A fresh scaffold build passed on ESP-IDF `v6.1.1` for `esp32` with 4 MB flash configured. [Build baseline evidence](#day-5-block-1-esp-idf-scaffold-baseline)

**Day 4 complete with simulated serial.** Live and Replay produced the same decisions and privacy-filtered JSONL alerts from identical synthetic telemetry. The Live decision iterator also bounded reconnect and reset framing and detector state on each new connection. [Adapter evidence](#day-4-live-serial-adapter) · [Reconnect evidence](#day-4-live-reconnect) · [Parity evidence](#day-4-live-and-replay-parity)

**Day 4 block 1 serial contract approved and documented.** The contract defines byte limits, timeout behavior, safe diagnostics, and reconnect and shutdown outcomes. [Serial contract evidence](#day-4-serial-contract)

**Day 3 offline Replay alert demo verified.** The benign and positive fixtures produced 0 and 1 schema-valid local alerts. The positive alert contained a null BSSID and both runs kept raw telemetry in memory. [Local alert evidence](#day-3-local-replay-alerts)

**Day 3 block 3 detector boundaries verified (E03).** The detector and Replay checks cover 25 approved case families and verify in-memory burst decisions. The subsequent review caught 25 of 25 targeted mutations after five additional configuration tests. [Boundary verification](#day-3-detector-boundary-verification) · [Coverage review](#day-3-coverage-review)

**Day 2 offline Replay accepted (D02 and D07).** Both JSONL formats have CLI and pytest evidence for file-order processing, timestamp behavior, invalid-line recovery, file errors, and default privacy. Both formats also passed a [physical UART smoke check](#day-2-replay-with-esp32-uart-smoke-data) with synthetic data from the board. Live wireless telemetry, Wazuh, and CI are pending. [Day 2 acceptance evidence](#day-2-replay-acceptance)

## Start the next session here

**Next workload is Day 7 handoff.** Review the reproducible demo and remaining acceptance items before packaging the project evidence. [Delivery plan](DELIVERY_PLAN_7_DAYS.md#daily-workload-and-exit-criteria)

Review the [Day 5 workload](DELIVERY_PLAN_7_DAYS.md#daily-workload-and-exit-criteria) and the [open prerequisites](#open-prerequisites). Physical RF validation requires confirmed antenna suitability and authorized lab scope.

1. Read the [repository instructions](../AGENTS.md) and check `git status --short --branch` plus `git log -1 --oneline` from the repository root. The working tree can contain changes beyond the latest commit.
2. Review the [Day 4 parity evidence](#day-4-live-and-replay-parity) and the [acceptance checklist](ACCEPTANCE_CHECKLIST.md). The latest suite passed 366 Python tests.
3. Review the [firmware guide](../firmware/README.md) and [wire framing contract](ARCHITECTURE.md#firmware-wire-framing) before opening the next task.

For a workload breakdown, report the last verified milestone, then split the next pending milestone into ordered time blocks with deliverables and observable exit criteria. State which checks were actually run. Use this checkpoint for planning and wait for implementation approval when requested.

### December 11 F05 private Dashboard access

The owner approved adding an inbound deny for Dashboard HTTPS and removing the old allow after verification. The Azure Portal showed the target NIC, its attached NSG, and the old dedicated TCP `443` allow at priority `310`. Effective security rules showed no earlier matching NSG allow or inbound Azure Network Manager admin rule. The new `Deny-Wazuh-Dashboard-Direct` rule matches source `Any` to the VM's private IPv4 address as a `/32` on TCP `443`, priority `305`. [Azure rule priority and address translation](https://learn.microsoft.com/en-us/azure/virtual-network/network-security-groups-overview#security-rules)

| Check | Result | Evidence or reason |
| --- | --- | --- |
| Access baseline | PASS | Before change, a fresh SSH tunnel returned the expected Dashboard alert and a direct connection to public TCP `443` succeeded from the Windows host. |
| Deny rule and access before cleanup | PASS | Azure confirmed creation at priority `305`. Two fresh connections to public TCP `443` timed out. A new SSH session on TCP `22` authenticated to the Dashboard through local forwarding and returned one result for synthetic alert `1796996953.241660`, rule `110100`. |
| Remove the dedicated allow rule | PASS | Azure confirmed deletion of `Allow-Wazuh-Dashboard` at priority `310`. The inbound rule list retained priority `305` Deny and showed the SSH and Agent data rules. |
| Access after cleanup | PASS | Two further public TCP `443` probes timed out. A fresh SSH session authenticated to the Dashboard and returned the same alert. Manager reported project Agent `002` as `Active`. |
| Evidence and credentials | PASS | Repository evidence includes selected synthetic alert fields and test outcomes. Live IPs, resource identifiers, and credentials are excluded from the handoff record. |

The probes verify new connections from the tested Windows network. Existing flow records may persist until their connections close. Local evidence is retained under the ignored `.tmp/day-6-f05/` directory. [Windows verification steps](playbooks/wazuh-ingestion-recovery.md#verify-private-dashboard-access) · [Vietnamese notes](learning/22-day-6-workload-breakdown.md#f05-dashboard-qua-ssh-tunnel)

### December 11 Block 4 SOC triage and ingestion recovery

The owner approved one stop/start cycle of the dedicated Windows Agent `002`, one Replay pair before and after the interruption, and read-only Azure checks.

| Check | Result | Evidence or reason |
| --- | --- | --- |
| SOC triage | PASS | The playbook covers discovery, evidence, benign closure, monitoring, and escalation. The synthetic scenario maps the Replay timestamps to `WIDS-MGMT-BURST`, subtype `deauthentication`, count `20`, threshold `20`, window `10000` ms, and a redacted BSSID. It closes as an expected exercise. [Triage playbook](playbooks/wids-mgmt-burst-triage.md) |
| Replay before interruption | PASS | Benign produced zero alerts. Positive produced one and the source timestamp `2026-12-11T13:46:06.740Z` matched Manager alert `1796996768.204934` and one authenticated Dashboard search result. |
| Windows Agent stop/start | PASS | The service reached `Stopped` then `Running` at about `20:47:39` Asia/Saigon. The service PID changed. The startup log showed the expected watched file and Manager reported Agent `002` as `Active` with a keepalive recorded at `20:49:00` Asia/Saigon. The status poll time does not measure the duration of the interruption. |
| Replay after recovery | PASS | Benign produced zero alerts. Positive produced one and the source timestamp `2026-12-11T13:49:11.755Z` matched Manager alert `1796996953.241660` and exactly one Dashboard search result. Both Replay alerts used rule `110100`, level `7`, and Agent `002`. [Recovery playbook and PowerShell steps](playbooks/wazuh-ingestion-recovery.md) |
| Azure service continuity | PASS | Manager, Filebeat, Indexer, and Dashboard remained active. Their service start timestamps matched before and after the Windows Agent cycle. |
| Sanitized evidence and private tunnel | PASS | Saved selected synthetic fields and verified the Dashboard over the SSH tunnel. The query used the private CA and kept credentials out of repository artifacts. |
| Dashboard public reachability | FAIL | A direct HTTPS request to the VM public endpoint on TCP `443` returned the expected Dashboard certificate and HTTP 200 from the tested Windows network. The subsequent F05 change resolved this finding. |
| Azure effective NSG rules | NOT RUN | No authenticated Azure management session was available through the local CLI, PowerShell, or supported browser. The direct HTTPS test establishes reachability from the tested source, while the effective source ranges require management-plane access. [Azure effective security rules](https://learn.microsoft.com/azure/virtual-network/diagnose-network-traffic-filter-problem) |
| Backlog during interruption | NOT RUN | Both probes were published while Logcollector was watching the file. This exercise verifies ingestion of new events after recovery. |

Selected alert fields, service state, and authenticated search results are in the ignored `.tmp/day-6-block-4/` directory. [Vietnamese learning notes](learning/22-day-6-workload-breakdown.md#block-4-soc-triage-và-phục-hồi-ingestion)

### December 11 Block 3 live Wazuh verification

The owner approved one Manager restart and two synthetic Replay runs. The approved rule digest and `wazuh-analysisd -t` passed before the restart. [Block 2 rule evidence](#december-11-block-2-wazuh-rule)

| Check | Result | Evidence or reason |
| --- | --- | --- |
| Manager restart and Agent recovery | PASS | Restarted `wazuh-manager` once. The service reported a new start at 13:15:22 UTC. Agent `002` became `Active` with a fresh keepalive after the restart. See `.tmp/day-6-block-3/manager-restart.log`. |
| Replay 1 and Manager match | PASS | Benign produced zero alerts. Positive appended one alert with source timestamp `2026-12-11T13:16:40.692Z`. Manager alert `1796995005.141159` matched rule `110100`, level `7`, Agent `002`. |
| Replay 2 and Manager match | PASS | Benign produced zero alerts. Positive appended one alert with source timestamp `2026-12-11T13:16:49.096Z`. Manager alert `1796995011.142789` matched the same rule, level, and Agent. |
| Dashboard | PASS | The owner's screenshot shows rule `110100`, level `7`, for Agent `002` at 20:16:45.572 and 20:16:51.585 on December 11 in Asia/Saigon. Those are the exact Manager timestamps for Replay 1 and Replay 2 after conversion from UTC. |

Both Manager matches preserve `WIDS-MGMT-BURST`, sensor `lab-sensor-01`, count and threshold `20`, a `10000` ms window, and a redacted BSSID. Source alerts and selected Manager fields are under `.tmp/day-6-block-3/live-dd25bde4/`. [PowerShell publishing steps](../wazuh/deployment/README.md#publish-a-synthetic-alert)

To reproduce the lookup from Windows 11, open the private Dashboard through the SSH tunnel, set the time range to include December 11, 2026 at 20:16 Asia/Saigon, and filter Events with `agent.id: "002" AND rule.id: "110100"`. The screenshot also shows the Agent connection event with rule `501`. The record above transcribes the relevant rows from the screenshot. [Acceptance checklist](ACCEPTANCE_CHECKLIST.md#f--wazuh-and-soc-workflow)

### December 11 Dashboard account recovery

The owner approved rotating the `admin` password and the two service restarts performed by the installed Wazuh 4.9.2 password tool. This was a separate maintenance operation after Block 3.

| Check | Result | Evidence or reason |
| --- | --- | --- |
| Indexer authentication | PASS | The Indexer accepted the new credential over CA-verified HTTPS on the VM loopback interface. The authentication endpoint returned HTTP 200. |
| Dashboard authentication | PASS | The Dashboard login endpoint returned HTTP 200 over CA-verified HTTPS on the VM loopback interface. |
| Manager, Filebeat, and Windows Agent recovery | PASS | Both services returned to `active`. The Filebeat output test passed and Agent `002` reported `Active`. |
| Dashboard alert lookup | NOT RUN | This maintenance verified login. The owner supplied the two matching Dashboard rows afterward for the Block 3 check. |

[Vietnamese recovery notes](learning/22-day-6-workload-breakdown.md#khôi-phục-tài-khoản-dashboard)

### December 11 Block 2 Wazuh rule

The owner approved Wazuh rule ID 110100 and the medium-to-level-7 mapping. Installed esp32-wids_rules.xml in `/var/ossec/etc/rules/` on the Azure Manager v4.9.2. The live Manager kept serving its loaded rules during the tests. [Rule and reproduction commands](../wazuh/rules/README.md)

| Check | Result | Evidence or reason |
| --- | --- | --- |
| Manager preflight and local fixtures | PASS | Rule ID 110100 was available, etc/rules was enabled, and log_alert_level was 3. The positive fixture matches the synthetic Replay output, satisfies security-alert v1, and contains a redacted BSSID. The persistent control changes only project. |
| Initial rule match | FAIL | Logtest decoded the fixture as JSON and resolved to bundled level-0 rule 86600. The deployment test removed the initial custom file after the failed match. See `.tmp/day-6-block-2/manager-dbe1d7b4/`. |
| Configuration test and positive retry | PASS | Added bundled rule 86600 as parent with the approved WIDS filters. wazuh-analysisd -t passed. Logtest decoded sensor lab-sensor-01, count 20, threshold 20, window 10000 ms, and redacted BSSID. Phase 3 matched rule 110100, level 7, group esp32_wids. The 110100:7:json exit-code check returned 0. |
| Controls | PASS | Five JSON controls each changed one field (project, schema_version, rule_id, event_type, or severity). Each decoded as JSON and stopped at level-0 rule 86600. |
| Windows reproduction and documentation | PASS | Ran the documented PowerShell-to-SSH pipelines against both fixtures. Verified the local links and confirmed the installed rule digest matches the repository XML. |
| Manager continuity | PASS | The Manager remained active. The wazuh-analysisd, wazuh-remoted, and wazuh-db PIDs and process start times matched before and after the deployment test. |
| Live rule activation and Dashboard | NOT RUN | The rule is on disk. Activation and a fresh Agent-to-Dashboard test are Block 3. |

The successful transcript is in `.tmp/day-6-block-2/manager-57f66b1d/manager-logtest.log`. F02 has decoder, rule, and severity evidence. F03 needs a separate ingestion result. [Acceptance checklist](ACCEPTANCE_CHECKLIST.md#f--wazuh-and-soc-workflow)

### December 11 Day 6 workload review

December 11, 2026, Asia/Saigon. Day 5 remains the last verified milestone. Day 6 is the next workload. The repository has Wazuh deployment and rules guidance. F01–F06 are open, and private Agent, Manager, and Dashboard access is unverified. [Day 6 breakdown](learning/22-day-6-workload-breakdown.md) · [Acceptance checklist](ACCEPTANCE_CHECKLIST.md#f--wazuh-and-soc-workflow)

| Check | Result | Evidence or reason |
| --- | --- | --- |
| Local and remote Git state | PASS | Local `HEAD` and GitHub `main` matched `70136f6`. Separate searches returned zero open issues and zero open pull requests. The working tree already contained planning notes, Graphify work, and a standalone beacon smoke project. [Reviewed commit](https://github.com/congtuan2503/esp32-wireless-ids/commit/70136f6d7f5ec3150827a858bf3e6f14af216ae7) |
| Python regression suite | PASS | Python `3.14.2`, `366 passed in 5.36s`. From the repository root in Windows PowerShell, run `& .\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --basetemp ".tmp/day-6-pytest-$(New-Guid)"`. |
| Synthetic Replay | PASS | Benign accepted 19 records and wrote 0 alerts. Positive accepted 20 records and wrote one `WIDS-MGMT-BURST` alert with `severity=medium`, count and threshold of 20, a 10,000 ms window, and `evidence.bssid=null`. Neither case wrote raw telemetry. Outputs are under `.tmp/day-6-review-20261211-replay-3c9ce5dc/`. [PowerShell demo](../collector/README.md#local-security-alert-demo) |
| Wazuh rule matching | NOT RUN | Requires the Day 6 rule and access to a compatible Wazuh Manager. |
| Wazuh ingestion and Dashboard | NOT RUN | Requires a private Agent, Manager, and Dashboard with verified access. |

Start Day 6 with the Agent JSONL collection template and rule mapping using synthetic fixtures. The first two blocks are estimated at 90 minutes and can be prepared locally. Budget 4.5 hours for the full workload if a private lab is ready. [Workload and exit criteria](learning/22-day-6-workload-breakdown.md#breakdown-4-giờ-30-phút)

The [prototype walkthrough](learning/22-day-6-workload-breakdown.md#prototype-day-6) describes what each block verifies and why the first test uses the existing synthetic alert. Block 1 starts with a schema-valid Replay alert and a configurable Agent file input.

### December 11 Block 1 Windows host

The Windows 11 host runs Replay and a dedicated Wazuh Agent for the existing SOC homelab on Azure. The Agent reads the project's local WIDS JSONL file. F01 is supported by the deployment guide. [Windows Agent guide](../wazuh/deployment/README.md) · [Learning note](learning/22-day-6-workload-breakdown.md#block-1-trên-windows-host)

| Check | Result | Evidence or reason |
| --- | --- | --- |
| Agent profile | PASS | Parsed the example as XML and verified one JSON log source, monitor-new-lines behavior, placeholder addresses and path, and the configured module settings. Agent runtime validation requires the selected MSI version. |
| Replay and file handoff | PASS | Ran the PowerShell recipes from the repository root on PowerShell 7.6.9. Both iterations produced 0 benign and 1 positive alert. The two appended records have distinct timestamps and pass security-alert v1 validation, with redacted BSSID and LF-terminated UTF-8 without BOM. See `.tmp/day-6-block-1/offline-ae3acafa/`. The live watched file was prepared empty for the first Agent run. [Reproduction](../wazuh/deployment/README.md#publish-a-synthetic-alert) |
| Documentation and acceptance links | PASS | Verified local links, Windows PowerShell recipes, and the F01 documentation evidence. F02–F06 remain open. |
| Azure connectivity | PASS | Windows reached TCP 1514 and TCP 1515 on the lab Manager. The owner verified Manager v4.9.2. |
| MSI provenance and installation | PASS | Downloaded the official Windows v4.9.2 MSI. Windows reported a valid Authenticode signature from Wazuh, Inc. The vendor checksum URL denied access. Windows Installer succeeded, and the installed executable reported v4.9.2. The MSI and original configuration backup are under the ignored `.tmp/day-6-block-1/` directory. |
| First Agent startup | FAIL | Agent v4.9.2 rejected the profile generated with an XML declaration. |
| Agent startup retry and enrollment | PASS | Saved as UTF-8 without BOM or an XML declaration. Agent `esp32-wids-win11-host` received a key, reported `connected`, and logged that it was analyzing the WIDS JSONL file. Startup logs confirmed that inventory, file integrity monitoring, rootcheck, SCA, and Active Response were disabled. |
| Agent-side forwarding | PASS | Replay produced one WIDS alert with timestamp `2026-12-11T12:43:16.528Z`. Logcollector recorded one event and zero drops for the WIDS file. The connected Agent's `msg_count` moved from 0 to 1, and its send buffer was empty in the follow-up sample. Before and after snapshots are under `.tmp/day-6-block-1/agent-test-a66018b0/replay-58213421/`. [Agent state counter definitions](https://documentation.wazuh.com/current/user-manual/reference/statistics-files/wazuh-agentd-state.html) |
| Manager Agent status | PASS | A read-only SSH check on the Azure Manager listed `esp32-wids-win11-host` as `Active` in `agent_control -lc`. |
| Manager event receipt | SKIPPED | The SSH check found `logall=no` and `logall_json=no`. There was no JSON archive and an exact timestamp and rule ID search returned zero matches in the plaintext archive and alert file. The Agent-side send has evidence above. |
| Custom rule match and Dashboard | NOT RUN | The scoped rule and Dashboard verification are Day 6 blocks 2 and 3. |

The next proposed work is Block 2, which maps the alert to a scoped Wazuh rule and verifies positive and control fixtures.

The owner requested Azure access guidance after changing networks. Documented source IPv4 scoping for SSH and local forwarding for the private Dashboard. OpenSSH is available on Windows. Azure SSH and Dashboard access from the current network are `NOT RUN`. [Azure access learning note](learning/22-day-6-workload-breakdown.md#truy-cập-azure-lab-khi-đổi-mạng)

Reviewed the supplied Azure NSG screenshot and documented narrower sources for Wazuh event forwarding and enrollment, private access for Dashboard and API, and post-change connection checks. Azure changes and runtime connection checks are `NOT RUN` by this review. [NSG hardening notes](learning/22-day-6-workload-breakdown.md#thu-hẹp-inbound-cho-wazuh-trên-azure)

### December 11 multi-site architecture proposal

Compared centralized telemetry analysis, on-device detection with direct syslog, and a collector gateway at each site. The proposal uses the current Python detector at the site and forwards sanitized alerts to a private central Wazuh deployment. It includes a network topology, a sizing example, and pilot criteria. Documentation checks for local links, diagram structure, sizing arithmetic, and whitespace are `PASS`. Multi-site ingestion and load and outage tests are `NOT RUN`. The next proposed implementation task is the Day 6 single-site Wazuh validation, followed by a multi-sensor pilot if the proposal is approved. [Vietnamese architecture proposal](learning/23-multi-site-wids-architecture.md)

### December 5 physical Live lab run

December 5, 2026, Asia/Saigon.

The project owner confirmed that a suitable external 2.4 GHz I-PEX MHF I/U.FL antenna was attached and authorized passive observation of the laptop's hotspot. The current primary channel and AP BSSID were checked using the local lab configuration. The sensor firmware was built with that single lab scope and flashed to the ESP32. [Vietnamese learning note](learning/21-day-5-workload-breakdown.md#kiểm-thử-live-trên-esp32)

| Check | Result | Evidence or reason |
| --- | --- | --- |
| Lab prerequisites (B02) | PASS | Owner confirmed antenna suitability and hotspot scope before the run. Windows detected the CH9102 on `COM4`, and esptool identified an ESP32-D0WD-V3, revision v3.0. |
| Scoped firmware build | PASS | ESP-IDF `v6.1.1` built a 652,960-byte application for `esp32` with 4 MB configured flash. The project `sdkconfig` hash matched its starting value. |
| Flash | PASS | esptool `v5.7.0` wrote the image on `COM4` and verified the data hashes. The board restarted via RTS. |
| Physical Live and USB–UART (C07, G04) | PASS | At `17:55:07.533` local time, the Live adapter accepted one telemetry v1 `beacon` over `COM4` at 115200 baud. The event matched the lab channel and BSSID. It reported channel `11`, RSSI `-18 dBm`, `uptime_ms = 14018`, and host `received_at = 2026-12-05T10:55:07.533Z`. The capture stopped at the first matching beacon with zero parser rejections. |
| Sanitized evidence | PASS | The local summary contains only run results, counts, and non-address metadata. A check for address literals passed on the build and flash logs. The captured record was processed in memory. |
| Host regression suite | SKIPPED | This run used the previously verified firmware and collector. The local capture helper passed synthetic checks for scope mismatch, deadline expiry, and address omission. |
| Detector alerts, Wazuh ingestion, and sustained RF coverage | NOT RUN | The hardware run exercised reception and telemetry parsing for one beacon. |

The sanitized summary and logs are in `.tmp/day-5-live/20261205-175219/`. The local lab configuration stays in the ignored `.tmp/day-5-live/lab.local.toml`. The capture closed the COM port. The board is running the scoped Live firmware.

From the repository root on this Windows workstation, use the local helpers and confirm the attached antenna and current hotspot scope before reproducing the run. `Flash-Live.ps1` replaces the application firmware on the configured COM port.

```powershell
& .\.tmp\day-5-live\Build-Live.ps1
if ($LASTEXITCODE -ne 0) { throw 'Live build failed' }
& .\.tmp\day-5-live\Flash-Live.ps1
if ($LASTEXITCODE -ne 0) { throw 'Flash failed' }
$run = (Get-Content -LiteralPath .\.tmp\day-5-live\current-build.txt -Raw).Trim()
& .\.venv\Scripts\python.exe -B .\.tmp\day-5-live\verify_live.py capture --duration 20 --output (Join-Path $run 'live-evidence.json')
```

The proposed next workload is Day 6, starting with local Wazuh JSON collection and a synthetic rule fixture.

### December 5 antenna blocker

December 5, 2026, Asia/Saigon.

The project owner reports that the 2.4 GHz external Wi-Fi antenna with an I-PEX MHF I/U.FL-compatible connector for the ESP32-WROOM-32U is still pending purchase. Physical sensor validation has been deferred since the Day 5 offline checks. [Day 5 offline evidence](#day-5-block-4-offline-firmware-evidence)

| Check | Result | Evidence or reason |
| --- | --- | --- |
| ESP32 Live RF and physical UART from the sensor firmware | NOT RUN | The external antenna remains pending. B02, C07, and G04 are open. |

Next hardware step: confirm the antenna and authorized lab scope when the antenna is available. [Acceptance checklist](ACCEPTANCE_CHECKLIST.md)

### Day 5 block 4 offline firmware evidence

December 3, 2026, Asia/Saigon.

Reviewed the passive sensor against C02–C06 and strengthened the simulated serial check in `tests/firmware/verify_sensor_wire.py`. The check places firmware-style diagnostics before and after one record emitted by the production C serializer. It splits the record across reads, including a timeout between the two parts of the prefix. [Checklist](ACCEPTANCE_CHECKLIST.md#c--esp32-passive-sensor) · [Vietnamese learning note](learning/21-day-5-workload-breakdown.md#block-4-nghiệm-thu-offline)

| Check | Result | Evidence or reason |
| --- | --- | --- |
| C02 passive receiver source review | PASS | The firmware selects `WIFI_MODE_NULL`, limits its receive filter to management frames, and applies the configured channel and BSSID. Source review found no application path for transmit, association, or active scanning. See `source-review.log`. |
| C03 metadata and C04 capture boundaries | PASS | Source review traced the header address copies and driver metadata through a fixed-capacity FIFO into the C serializer. The native Zig test executable passed the header truncation, BSSID filtering, FIFO ordering and overflow, and serializer buffer tests. The host assertion compares all nine telemetry v1 fields. See `native-build.log` and `wire.log`. |
| C05 offline wire framing | PASS | The Live adapter emitted exactly one event with `uptime_ms = 1200` and the expected fixed UTC `received_at`. It ignored both diagnostic lines, called the reception clock once, and reported zero parser rejections. This check covers C serializer output and simulated serial. See `wire.log`. |
| C06 coverage and limits | PASS | The [device limits](THREAT_MODEL.md#device-and-detection-limits) describe the fixed channel and one-BSSID scope, and distinguish queue overflow from losses before enqueue. |
| Python regression suite | PASS | `366 passed`. See `pytest.log`. |
| Documentation and checklist | PASS | Verified evidence links, acceptance items, PowerShell reproduction syntax, and `git diff --check`. |
| Repeat ESP32 compilation | SKIPPED | This block changed the host verifier and documentation. C01 retains the [clean builds](#day-5-block-3-clean-build-and-wire-contract) for the same firmware source. |
| Physical UART, ESP32 runtime and Live RF | NOT RUN | Block 4 was approved for offline verification. The lab prerequisites and C07/G04 physical evidence remain pending. |

Logs are under `.tmp/day-5-block-4/`. From the repository root in Windows PowerShell, reproduce the offline check with the native test executable from this block. The [firmware guide](../firmware/README.md#offline-sensor-checks) provides the command to rebuild it with a native C compiler.

```powershell
$coreTest = '.\.tmp\day-5-block-4\test_sensor_core.exe'
& .\.venv\Scripts\python.exe -B .\tests\firmware\verify_sensor_wire.py $coreTest
& .\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider
```

The proposed next workload is Day 6, starting with the local Wazuh JSON collection configuration and synthetic rule fixture. The ESP32 physical Live check remains a separate follow-up after antenna confirmation.

### Day 5 block 3 clean build and wire contract

December 3, 2026, Asia/Saigon.

Rebuilt the Block 2 firmware in two fresh output directories with ESP-IDF `v6.1.1`. Both builds used copies of the board configuration for `esp32` with 4 MB flash. The original `firmware/sdkconfig` matched its starting SHA-256. Build logs, config inputs, binaries, and checked image metadata are under `.tmp/day-5-block-3/`. [Vietnamese learning note](learning/21-day-5-workload-breakdown.md#block-3-build-sạch-và-hợp-đồng-telemetry)

| Check | Result | Evidence or reason |
| --- | --- | --- |
| Clean default build | PASS | The input contains no `CONFIG_WIDS_*` override. Kconfig generated `# CONFIG_WIDS_LIVE_RX is not set`. Build exited `0` and produced a 142,208-byte image. ELF inspection confirmed the Xtensa target and the RF-off profile. |
| Clean receiver compile build | PASS | A separate synthetic BSSID profile built and linked the receiver for `esp32`. Build exited `0` and produced a 652,960-byte image. `flasher_args.json` confirms 4 MB flash for both profiles. The checked image hashes and link results are in `build-evidence.jsonl`. |
| Initial native C compile | FAIL | Zig reported `Unexpected` from the sandboxed compiler invocation. The log is `native-build.log`. |
| Native C compile and wire check retry | PASS | Zig `0.15.2` built the test executable outside the sandbox. The C process checked short headers, FIFO overflow, serializer buffer boundaries and valid output. One LF-terminated synthetic `WIDS:` record passed the existing Live adapter and schema with `uptime_ms = 1200` and a host UTC `received_at`. See `native-retry.log` and `wire.log`. |
| Python regression suite | PASS | `366 passed`. See `pytest.log`. |
| Documentation and checklist | PASS | Verified the evidence links, PowerShell syntax, `git diff --check`, and the pending physical validation items. |
| Hardware execution, physical UART and Live RF | NOT RUN | This block ran the offline checks. C07 and G04 require recorded physical Live evidence. |

From the repository root in ESP-IDF PowerShell, use the verified local board `firmware/sdkconfig`. The following commands reproduce the default-profile build in a fresh directory.

```powershell
idf.py --version
$run = New-Item -ItemType Directory -Path (Join-Path $PWD ".tmp/day-5-block-3-repro-$(Get-Date -Format yyyyMMdd-HHmmss)")
$config = Join-Path $run.FullName 'sdkconfig'
$build = Join-Path $run.FullName 'build'
Get-Content -LiteralPath .\firmware\sdkconfig |
    Where-Object { $_ -notmatch '^(# )?CONFIG_WIDS_' } |
    Set-Content -LiteralPath $config -Encoding utf8NoBOM
$configArg = $config.Replace('\', '/')
idf.py -C .\firmware -B $build -D 'IDF_TARGET=esp32' -D "SDKCONFIG=$configArg" build
if ($LASTEXITCODE -ne 0) { throw 'Default firmware build failed' }
Select-String -LiteralPath $config -SimpleMatch '# CONFIG_WIDS_LIVE_RX is not set'
```

For the synthetic receiver compile check, use a new output directory and copy the saved `receiver-compile/sdkconfig.input` into the isolated config path before running the same build command. Reproduce the [native and wire checks](../firmware/README.md#offline-sensor-checks) from the repository root. Run `& .\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider` for host regression.

C01 is accepted from the clean builds. Block 4 is the proposed next evidence review, including coverage limits and the lab prerequisites for physical validation.

### Day 5 block 2 passive sensor firmware

Date: December 3, 2026, Asia/Saigon.

Implemented the ESP32 management RX callback, scoped header decoder, bounded FIFO, and UART serializer. RF is off by default. A lab configuration selects one primary channel and one unicast BSSID. The application UART task drains metadata records in order and reports queue or serialization losses as diagnostics. [Firmware guide and Windows reproduction](../firmware/README.md#offline-sensor-checks) · [Vietnamese learning note](learning/21-day-5-workload-breakdown.md#block-2-firmware-passive-sensor)

| Check | Result | Evidence or reason |
| --- | --- | --- |
| ESP32 compile and link | PASS | ESP-IDF `v6.1.1` built both the RF-off default and the receiver compile profile with a synthetic BSSID. Both report target `esp32`, configured flash `4MB`, and exit code `0`. Logs are under `.tmp/day-5-block-2/`. |
| Initial native C runner attempt | FAIL | The installed WSL Ubuntu distribution has no `cc`. A checksum-verified Zig 0.15.2 archive in the ignored test directory provided the replacement compiler. |
| Native C sensor tests | PASS | Built with C17, `-Wall -Wextra -Wpedantic -Werror`. The harness checked the subtype table, header lengths, BSSID scope, FIFO wrap and drop accounting, and serialization bounds. A two-slot queue emitted events 1, 2, and 4 in order after dropping event 3. |
| C serializer to simulated Live | PASS | The real C serializer emitted one LF-terminated synthetic `deauthentication` line. The existing Live adapter and schema accepted all fields, kept the 1,200 ms sensor uptime, and attached UTC reception time. |
| Python regression suite | PASS | 366 tests passed with `pytest -q -p no:cacheprovider`. |
| Documentation and diff | PASS | Verified local links, the PowerShell verification recipe, new-file whitespace, and `git diff --check`. |
| ESP32 runtime, physical UART and Live RF | NOT RUN | The firmware builds were compile-only. Physical validation requires an authorized lab and confirmed antenna suitability. |

Block 3 is the next planned acceptance review for the firmware build and telemetry contract. The synthetic evidence covers the portable decoder, FIFO and serializer. The actual Wi-Fi driver callback, FreeRTOS scheduling and UART output remain pending a physical run.

### Day 5 block 1 ESP-IDF scaffold baseline

Date: December 3, 2026, Asia/Saigon.

Built the existing firmware scaffold from commit `4f31443` using an isolated `sdkconfig` copy and a fresh build directory. The SDK version came from `idf.py --version` in the activated installer's environment. The 4 MB setting follows the [previous board identification](#esp-idf-and-esp32-scaffold-build). [Vietnamese learning note](learning/21-day-5-workload-breakdown.md#block-1-baseline-build)

| Check | Result | Evidence or reason |
| --- | --- | --- |
| Active SDK | PASS | `idf.py --version` reported `ESP-IDF v6.1.1`. |
| Initial scaffold build | FAIL | CMake could not launch its compiler test through Ninja in the sandbox. The log includes an MSYS access denial and Windows `Illegal System DLL Relocation`. Recorded under `.tmp/day-5-block-1/build.log`. |
| Fresh scaffold build retry | PASS | The build ran outside the sandbox in `.tmp/day-5-block-1/build-retry/`. Exit code `0` and `Project build complete` are recorded in `build-retry.exit.txt` and `build-retry.log` under `.tmp/day-5-block-1/`. `esp32_wids.bin` is 142,112 bytes. |
| Build metadata and local configuration | PASS | `project_description.json` identifies `esp32` and the copied `sdkconfig`. `flasher_args.json` records chip `esp32` and `4MB` flash. The copied and original `sdkconfig` hashes match. |
| Python regression suite | SKIPPED | This block verified the C scaffold and build configuration. Host regression is scheduled in block 3. |
| Passive sensor firmware, flash, and physical Live RF | NOT RUN | This block established the build-only scaffold baseline. C01 tracks the passive sensor build and C07 and G04 track physical Live evidence. |

To reproduce the isolated build, open the installed ESP-IDF PowerShell terminal at the repository root and verify the active SDK. Use the board's verified local `firmware/sdkconfig` and a fresh output directory.

```powershell
idf.py --version
$baseline = New-Item -ItemType Directory -Path (Join-Path $PWD ".tmp/day-5-baseline-$(Get-Date -Format yyyyMMdd-HHmmss)")
$config = Join-Path $baseline.FullName 'sdkconfig'
$output = Join-Path $baseline.FullName 'build'
Copy-Item -LiteralPath .\firmware\sdkconfig -Destination $config
$configArg = $config.Replace('\', '/')
idf.py -C .\firmware -B $output -D 'IDF_TARGET=esp32' -D "SDKCONFIG=$configArg" build 2>&1 |
    Tee-Object -FilePath (Join-Path $baseline.FullName 'build.log')
if ($LASTEXITCODE -ne 0) { throw "ESP-IDF build failed with exit code $LASTEXITCODE" }
```

The proposed next task is block 2, implement the metadata capture, bounded queue, and UART serializer against telemetry v1.

### Day 5 workload planning

Date: December 3, 2026, Asia/Saigon.

The [Vietnamese Day 5 breakdown](learning/21-day-5-workload-breakdown.md) divides the five-hour estimate into SDK and target verification, passive metadata firmware, build and synthetic contract checks, and fixes and evidence. The implementation starts from the firmware scaffold and uses the existing telemetry schema and Live adapter. The proposed first version uses one configurable channel to keep coverage and queue behavior easy to verify.

| Check | Result | Evidence or reason |
| --- | --- | --- |
| GitHub `main` and local `HEAD` | PASS | The GitHub connector returned commit `4f31443`, matching `HEAD` and local `origin/main`. Direct Git lookup encountered a DNS error in this shell. [GitHub commit](https://github.com/congtuan2503/esp32-wireless-ids/commit/4f314433270037567d2f11680e63d0dd513f4c7a) |
| Host regression suite | PASS | 366 tests passed on Python 3.14.2. PySerial 3.5 imports in the project environment. |
| Existing SDK and target records | PASS | The SDK checkout referenced by the previous build reports `v6.1.1`. The local build metadata and configuration record `esp32`, with 4 MB flash in `sdkconfig`. The current PowerShell session has neither `idf.py` on `PATH` nor `IDF_PATH` set. |
| Planning document and synthetic example | PASS | Verified four blocks totaling 300 minutes, local links, interview questions, and the documentation-only diff. The example beacon passed the existing simulated Live adapter and schema, preserving `uptime_ms` and adding UTC `received_at`. |
| Active ESP-IDF terminal and Day 5 firmware build | NOT RUN | This review inspected the scaffold and previous build metadata. The next work block verifies `idf.py --version` in the installed SDK terminal before implementation. |
| Physical Live RF and Wazuh | NOT RUN | This is a planning update. Suitable external antenna and authorized RF scope still need confirmation. Wazuh belongs to Day 6. |

Day 4 acceptance stands on simulated serial and synthetic inputs. The earlier physical UART smoke test used synthetic telemetry. Day 5 acceptance items C01–C07 require evidence from the passive sensor work, and G04 tracks physical Live evidence.

From the repository root in Windows PowerShell, run `git status --short --branch`, `git log -1 --oneline`, and `& .\.venv\Scripts\python.exe -m pytest -q` to reproduce the local baseline. The proposed next task is block 1, verify the active ESP-IDF version, build target, and flash configuration.

### Day 5 prototype walkthrough

Date: December 3, 2026, Asia/Saigon.

Expanded the [Vietnamese prototype walkthrough](learning/21-day-5-workload-breakdown.md#prototype-day-5-kiểm-chứng-điều-gì) with the role of each work block, the capture/queue/UART boundaries, and a synthetic example covering timestamps and queue overflow. Documentation links, the four-block schedule, and `git diff --check` passed. SDK, firmware runtime, and Live RF checks were not run for the walkthrough. Block 1 remains the next planned task.

### Day 4 workload planning

Date: December 2, 2026, Asia/Saigon.

Reviewed the Day 3 handoff and split the four-hour Day 4 estimate into serial contract review, adapter implementation, recovery tests, and Live/Replay parity tests. The [Vietnamese workload breakdown](learning/20-day-4-workload-breakdown.md) lists proposed files and exit criteria. Existing local Graphify documentation and generated artifacts were left in the working tree.

| Check | Result | Evidence or reason |
| --- | --- | --- |
| GitHub `main` | PASS | `git ls-remote --symref origin HEAD refs/heads/main` resolved both refs to `5153eed`, matching local `HEAD` and `origin/main`. The first attempt hit sandbox DNS restrictions. A read-only retry succeeded. |
| Host regression suite | PASS | All 315 tests passed on Python 3.14.2. The project environment imports PySerial 3.5. |
| Count-only Replay | PASS | `configs/replay.example.toml` accepted two records. |
| Day 3 synthetic alert demo | PASS | Benign accepted 19 records and wrote zero alerts. Positive accepted 20 and wrote one alert. Both raw output paths were absent. The positive alert independently passed security-alert v1 validation and contained `event_count = 20`, `threshold = 20`, `window_ms = 10000`, and `bssid = null`. The first manual schema check used the wrong schema key and passed after correction to `security-alert`. Artifacts are local under `.tmp/day-3-alert-demo-d98b6f4a`. |
| Planning documentation | PASS | Checked the four time blocks, local links, interview questions, and documentation-only diff. Acceptance checkboxes retain their previous state. |
| Day 4 Live adapter, hardware/RF, and Wazuh | NOT RUN | This session verified the offline baseline and planned Day 4. Simulated Live implementation and its evidence are pending. |

From the repository root in Windows PowerShell, run `git ls-remote --symref origin HEAD refs/heads/main`, `& .\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider`, and the [synthetic alert demo](../collector/README.md#local-security-alert-demo) to reproduce the baseline.

The proposed next task is to define the Day 4 serial framing, timeout, and connection lifecycle expectations as concrete test cases.

### Day 4 prototype walkthrough

Date: December 2, 2026, Asia/Saigon.

Expanded the [Vietnamese Day 4 note](learning/20-day-4-workload-breakdown.md) with the purpose of the simulated serial prototype, the role of each work block, and a worked example distinguishing a read timeout from a reconnect. Repository cross-references and `git diff --check` passed. Runtime tests were not run for this documentation walkthrough. The serial contract review is the next planned work block.

### Day 4 serial contract

Date: December 2, 2026, Asia/Saigon.

Completed block 1 after user approval. The [Live serial adapter contract](ARCHITECTURE.md#live-serial-adapter-contract) adds a flowchart and 12 expected outcomes for simulated serial input. The byte limit includes the prefix and excludes LF or CRLF. Timeouts preserve partial lines. A transport failure after initial connection clears framing and detector state before a bounded reconnect. The [configuration guide](../configs/README.md#day-4-live-serial-configuration) and template document three reopen attempts with a one-second wait before each attempt. The [Vietnamese Day 4 note](learning/20-day-4-workload-breakdown.md) records the decisions and the reasoning behind them.

| Check | Result | Evidence or reason |
| --- | --- | --- |
| Contract and sample configuration | PASS | Verified 12 documented outcomes, Markdown references, diagram source, approved TOML settings, and the fixture byte-length example with LF and CRLF. The shared parser accepts the sample JSON body both before and after adding one whitespace byte. |
| Existing host pytest | PASS | 315 tests passed, including the TOML template checks and the existing parser and Replay suites. |
| Diff and scope | PASS | `git diff --check` passed. The changes cover the contract, configuration example, and project records. |
| Live adapter, physical serial/RF, and Wazuh | NOT RUN | Block 1 defines expected behavior. The adapter and simulated serial tests are planned for later Day 4 blocks. D01, D03, and D05 remain open. |

From the repository root in Windows PowerShell, run:

```powershell
& .\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider
git diff --check
```

The next proposed task is Day 4 block 2, implement the configurable Live adapter against the approved framing and timestamp cases.

### Day 4 serial contract coverage review

Date: December 2, 2026, Asia/Saigon.

Compared the approved framing, validation, configuration, reconnect, shutdown, and diagnostic behavior with the test expectations. Expanded the [simulated serial matrix](ARCHITECTURE.md#expected-outcomes-for-simulated-serial-input) from 12 to 21 scenarios. The additions make record ordering, byte boundaries, recovery during discard, settings validation, non-default retry behavior, and operator cancellation independently observable. The [Vietnamese review note](learning/20-day-4-workload-breakdown.md) walks through the reconnect example.

| Check | Result | Evidence or reason |
| --- | --- | --- |
| Contract coverage and examples | PASS | Reviewed 21 documented scenarios, checked TOML defaults and LF/CRLF and UTF-8 byte counts, and verified the referenced sections. With synthetic envelopes and fresh detector state, the expected decisions are at 600 and 900 ms with count 3. Carrying either the previous window or cooldown changes that result. |
| Existing host pytest | PASS | 315 tests passed with `.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider` from the repository root. |
| Diff | PASS | `git diff --check` passed. The audit updates documentation. |
| Simulated Live tests and hardware validation | NOT RUN | This audit verifies the contract and existing components. The serial adapter and its tests are planned for blocks 2–4. D01, D03, and D05 remain open. |

The proposed next task is to implement the block 2 adapter and use the matrix to select focused framing, timestamp, and configuration tests.

### Day 4 Live serial adapter

Date: December 2, 2026, Asia/Saigon.

Implemented [`LiveSettings` and `iter_live`](../collector/live.py) for one serial connection. The API loads the transport and framing settings from TOML, reads bounded chunks, timestamps complete prefixed lines before shared validation, and yields `ReceivedEvent` in receive order. A `LiveSerialError` reports open and read failures by code. Closing the iterator releases the port. [Simulated smoke example](../collector/README.md#live-serial-adapter) · [Vietnamese learning note](learning/20-day-4-workload-breakdown.md)

| Check | Result | Evidence or reason |
| --- | --- | --- |
| Focused Live pytest | PASS | 29 tests cover TOML validation, configured port arguments, LF and CRLF at the line limit, split prefixes and timeouts, multiple records per read, oversized record recovery, safe diagnostics, timestamp ordering, and port closure. The default PySerial factory was exercised with a simulated port. |
| Framing comparison | PASS | 800 seeded synthetic streams with varying byte limits and chunk boundaries matched a line-based reference for accepted telemetry and reason codes. |
| PowerShell smoke example | PASS | The documented recipe accepted one synthetic record and verified one close call. |
| Full host pytest | PASS | 344 passed on Python 3.14.2, up from the 315-test baseline. |
| Documentation and diff | PASS | Local links, the runnable example, and `git diff --check` passed. |
| Reconnect, Live/Replay parity, physical ESP32/RF, and Wazuh | NOT RUN | Block 2 covers a simulated single connection. Reconnect and parity have separate work blocks. Hardware and SIEM evidence are pending. |

From the repository root in Windows PowerShell, run the following commands with the project virtual environment.

```powershell
& .\.venv\Scripts\python.exe -B -m pytest tests/unit/test_live.py -q -p no:cacheprovider
& .\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider
```

The next proposed task is block 3. Implement and verify bounded reconnect and reset the connection and detector state across simulated transport failures.

### Day 4 Live reconnect

Date: December 2, 2026, Asia/Saigon.

Implemented [`iter_live_decisions`](../collector/live.py) to run the existing burst detector over Live input. `LiveSettings` validates the two reconnect values and uses three attempts and a one-second delay when they are omitted. Each read failure closes its connection before retry. Each new connection starts with fresh framing and detector state. Exhausted reopen attempts raise `serial_reconnect_exhausted`. Ctrl+C stops iteration during a read or retry wait. [API guidance](../collector/README.md#live-reconnect-and-detection) · [Vietnamese learning note](learning/20-day-4-workload-breakdown.md)

| Check | Result | Evidence or reason |
| --- | --- | --- |
| Reconnect acceptance scenario | PASS | Simulated loss mid-line and success on the second reopen. The old port closed before the first wait. The old line's suffix produced no event. Increasing uptime across the reconnect produced only the decisions at 600 and 900 ms, each with count 3. |
| Focused Live pytest | PASS | 49 passed, covering the prior adapter behavior plus retry settings, failed opens, exhausted or disabled retries, discard reset, and shutdown during reads or waits. The wait and all serial connections were simulated. |
| Full host pytest | PASS | 364 passed on Python 3.14.2, up from the 344-test baseline. |
| Documentation and diff | PASS | The documented targeted command passed. Local links and `git diff --check` passed. |
| Live/Replay parity, physical ESP32/RF, and Wazuh | NOT RUN | Block 3 verifies the Live lifecycle with simulated serial. Parity, hardware, and SIEM validation have separate scopes. |

From the repository root in Windows PowerShell, run the following commands with the project virtual environment.

```powershell
& .\.venv\Scripts\python.exe -B -m pytest tests/unit/test_live.py -q -p no:cacheprovider
& .\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider
```

The next proposed task is block 4. Compare Live and Replay decisions and privacy-filtered alerts with identical synthetic telemetry and controlled clocks.

### Day 4 Live and Replay parity

Date: December 2, 2026, Asia/Saigon.

The [parity tests](../tests/unit/test_live.py) feed the existing benign and positive JSONL fixtures through `iter_replay` and a simulated serial connection using `iter_live_decisions`. Both paths use the same rule and fixed reception clock. The existing alert writer uses a separate fixed creation clock. [Reproduction command](../collector/README.md#live-and-replay-parity) · [Vietnamese learning note](learning/20-day-4-workload-breakdown.md)

| Check | Result | Evidence or reason |
| --- | --- | --- |
| Benign parity | PASS | Both paths processed 19 records without rejections and returned zero decisions. Both alert files were empty. |
| Positive parity | PASS | Both paths processed 20 records without rejections and returned exactly one matching `WIDS-MGMT-BURST` decision at 2,000 ms. Event count and threshold were both 20. The window was 10,000 ms. |
| Alert schema and privacy | PASS | Both pairs of alert files were byte-identical. The positive alert passed security-alert v1 and had `evidence.bssid = null`. Each test directory contained only the two expected alert files. Eight existing Replay CLI privacy and alert tests passed across both input formats. |
| Live suite and full host pytest | PASS | 51 Live tests and 366 total tests passed on Python 3.14.2. |
| Documentation and diff | PASS | Verified local links, the parity test command, and `git diff --check`. |
| Physical Live, firmware build, and Wazuh | NOT RUN | This task verifies Day 4 behavior with simulated serial and synthetic Replay data. |

D01 is supported by the configurable [Live adapter tests](#day-4-live-serial-adapter). D03 is supported by parity across both input adapters. D05 is supported by [Live error and shutdown tests](#day-4-live-reconnect) and [Replay file and input error tests](#day-2-replay-acceptance).

From the repository root in Windows PowerShell, run the following commands with the project virtual environment.

```powershell
& .\.venv\Scripts\python.exe -B -m pytest tests/unit/test_live.py::test_live_and_replay_match_decisions_and_private_alerts -q -p no:cacheprovider
& .\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider
```

The proposed next task is the Day 5 environment check for the ESP-IDF version and ESP32 build target.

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

### Day 3 workload planning

Date: December 1, 2026, Asia/Saigon.

Reviewed the Day 2 handoff and broke the Day 3 estimate of 4.5 hours into rule contract review, detector implementation, boundary tests, and local alert verification. The [Vietnamese workload note](learning/14-day-3-workload-breakdown.md) lists dependencies, proposed files, and exit criteria. Detection implementation and its acceptance checks are pending.

| Check | Result | Evidence or reason |
| --- | --- | --- |
| GitHub `main` | PASS | `git ls-remote --symref origin HEAD refs/heads/main` returned `238dfe6`, matching local `HEAD` and `origin/main`. The working tree already had Graphify documentation and generated output. |
| Host regression suite | PASS | `python -B -m pytest -q -p no:cacheprovider` reported 228 passed in the project virtual environment. |
| Offline Replay CLI | PASS | The existing synthetic fixtures yielded two accepted bare records and one accepted recorded envelope, each with exit code 0. |
| Planning documentation | PASS | Checked the time budget, relative links, interview questions, and implementation and acceptance diffs. |
| Detector, local alert, Live, RF, and Wazuh | NOT RUN | This session reviewed the repository and planned Day 3. |

From the repository root in Windows PowerShell, run `git ls-remote --symref origin HEAD refs/heads/main`, `& .\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider`, and the [Day 2 Replay fixture commands](#day-2-replay-acceptance) to reproduce the baseline. The proposed next task is to define the window boundary, grouping, missing BSSID handling, and cooldown against the existing configuration and alert contract.

### Day 3 rule contract

Date: December 1, 2026, Asia/Saigon.

Completed block 1 with user approval for the [burst rule contract and synthetic decision table](../detection/README.md#management_frame_burst-contract). Events at the older window edge expire. Null BSSIDs stay outside the count when BSSID is in the key. Each group keeps counting during cooldown and can alert on a later eligible event at or after expiry. A lower uptime resets the affected sensor before event filtering. The [configuration reference](../configs/README.md#day-3-detection-configuration) records valid settings. The [Vietnamese learning note](learning/15-day-3-rule-contract.md) includes the flow and a worked example.

| Check | Result | Evidence or reason |
| --- | --- | --- |
| Contract and documentation consistency | PASS | Recalculated the counts and alert positions for 12 synthetic scenarios represented by 10 table rows. Checked local links, diagram source structure, and TOML example values. |
| Host regression suite | PASS | 228 tests passed in the project virtual environment. |
| Diff and acceptance scope | PASS | `git diff --check` passed. Runtime code, schemas, the TOML template, tests, and acceptance checkboxes have no diff. |
| Detector and local alert runtime | NOT RUN | Block 1 defines the contract and expected decisions. Runtime evidence belongs to the implementation blocks. |

From the repository root in Windows PowerShell, review the contract and rerun the host baseline.

```powershell
Get-Content -LiteralPath .\detection\README.md -Encoding UTF8
& .\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider
git diff --check
```

The next proposed task is Day 3 block 2, implement the detector against this contract. Runtime acceptance in section E remains pending implementation and test evidence.

### Day 3 detector prototype

Date: December 1, 2026, Asia/Saigon.

Implemented the TOML loader and in-memory burst evaluator in `detection/config.py` and `detection/burst.py`. The evaluator consumes ordered, validated `ReceivedEvent` envelopes, expires state on sensor uptime, and keeps counting during cooldown. It returns a structured decision with the triggering count and uptime. The [detector guide](../detection/README.md#offline-prototype) demonstrates the API and the [Vietnamese learning note](learning/16-day-3-detector-prototype.md) explains the state and time model.

| Check | Result | Evidence or reason |
| --- | --- | --- |
| Focused detector and config pytest | PASS | 28 tests passed. The Replay-to-detector synthetic sequence produced decisions at 1,200 and 1,700 ms with counts 3 and 4. The suite covers independent sensors and groups, null BSSID, lower uptime on a filtered record, zero cooldown, and invalid settings. |
| Full host pytest | PASS | 256 tests passed on Python 3.14.2. |
| Replay CLI regression | PASS | The existing CLI and sample config accepted 2 records and exited 0. |
| Documentation, package dependencies, and diff | PASS | The detector README example printed `Triggered decisions: 0`. Local links, whitespace, `pip check`, and `git diff --check` passed. |
| Alert writing, Live, RF, and Wazuh | NOT RUN | Block 2 verifies in-memory decisions on offline synthetic input. |

From the repository root in Windows PowerShell, run the following with the project virtual environment.

```powershell
& .\.venv\Scripts\python.exe -B -m pytest tests/unit/test_detection.py -q -p no:cacheprovider
& .\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider
& .\.venv\Scripts\python.exe -B -m collector.replay --config .\configs\replay.example.toml
```

E01, E02, and E04 have evidence from the rule contract and focused tests. The next proposed task is block 3, verify the remaining decision boundaries and reconcile the documented cases with test evidence.

The [numeric detector walkthrough](learning/16-day-3-detector-prototype.md#ví-dụ-đã-kiểm-thử) shows window membership and decisions for all six records in the synthetic Replay sequence. On December 1, 2026, the focused Replay-to-detector case passed. The interactive diagram also passed checks for all six selections and a browser rendering check.

### Day 3 detector boundary audit

Date: December 1, 2026, Asia/Saigon.

Reviewed the approved rule contract, state transitions, Replay validation boundary, TOML constraints, and existing tests. The [Vietnamese boundary inventory](learning/17-day-3-boundary-audit.md) identifies cases to reuse or add with expected decisions. Key additions are cooldown that outlasts an empty window, a filtered record that advances the sensor clock, independent state across instances, and Replay parity across input formats.

At the audit checkpoint, documentation consistency and `git diff --check` passed. The inventory contained 25 case families after adding coincident window and cooldown boundaries, expiration across groups of one sensor, and an old-session record arriving after restart. Detector test execution followed in the verification step.

### Day 3 detector boundary verification

Date: December 1, 2026, Asia/Saigon.

Expanded the [detector tests](../tests/unit/test_detection.py) from 28 to 61 collected cases on Python 3.14.2. The [25-scenario inventory](learning/17-day-3-boundary-audit.md) maps approved scenarios to verification tests. Tests compare complete decisions and their positions in each input sequence. They cover coincident window and cooldown deadlines, expiration across groups, reset of multiple groups in one sensor, late records, configuration bounds, and Replay format parity. A schema-invalid line at an earlier uptime produces one Replay diagnostic and leaves the detector decision on the next valid record intact.

| Check | Result | Evidence or reason |
| --- | --- | --- |
| Focused detector and config pytest | PASS | 61 passed. |
| Full host pytest | PASS | 289 passed. |
| Coverage references and diff | PASS | All 25 scenario rows resolve to collected pytest cases. Local links and `git diff --check` passed. |
| JSON alert output, Live, RF, and Wazuh | NOT RUN | Block 3 verifies in-memory decisions on synthetic Replay input. |

From the repository root in Windows PowerShell, run the suites with the project virtual environment.

```powershell
& .\.venv\Scripts\python.exe -B -m pytest tests/unit/test_detection.py -q -p no:cacheprovider
& .\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider
```

E03 is accepted. The v1 policy can reset on late records because uptime alone cannot distinguish reboot from ordering errors. The next proposed task is block 4, validate and write local alerts from the detector results, then run the independent benign and positive Replay fixtures.

### Day 3 coverage review

Date: December 1, 2026, Asia/Saigon.

Reviewed blocks 1–3 against the rule contract and 25 approved case families. Coverage.py 7.13.4 reported 111/111 executable lines and 40/40 branches in `detection/` in both rounds. The baseline suite detected 20 of 25 selected mutations. All five survivors concerned configuration validation. Added cases for boolean and fractional cooldown values, mutable lists passed to the constructor, and a non-string grouping field. The second round detected all 25 selected mutations with zero invalid runs. Each mutation was loaded in an isolated Python subprocess. [Vietnamese coverage review](learning/18-day-3-coverage-review.md)

| Check | Result | Evidence or reason |
| --- | --- | --- |
| Approved scenarios | PASS | All 25 case families map to collected detector tests. |
| Focused detector and config pytest | PASS | 66 passed. |
| Full host pytest | PASS | 294 passed on Python 3.14.2. |
| Detector line and branch coverage | PASS | `burst.py` 55/55 lines and 14/14 branches. `config.py` 56/56 lines and 26/26 branches. |
| Targeted mutation check | PASS | 25/25 detected after five configuration cases were added. |
| JSON alert output, Live, RF, and Wazuh | NOT RUN | This review covers offline detector decisions and configuration. |

From the repository root in Windows PowerShell, run the focused suite and the full regression suite with the project virtual environment. The coverage command uses the host installation of Coverage.py and the project environment for pytest.

```powershell
& .\.venv\Scripts\python.exe -B -m pytest tests/unit/test_detection.py -q -p no:cacheprovider
& .\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider
$widsCoverageInit = & python -B -c "import coverage; print(coverage.__file__)"
@'
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

init = Path(sys.argv[1])
spec = spec_from_file_location("coverage", init, submodule_search_locations=[str(init.parent)])
coverage = module_from_spec(spec)
sys.modules["coverage"] = coverage
spec.loader.exec_module(coverage)
meter = coverage.Coverage(branch=True, source=["detection"], data_file=None, config_file=False)
meter.start()
import pytest
result = pytest.main(["tests/unit/test_detection.py", "-q", "-p", "no:cacheprovider"])
meter.stop()
meter.report(show_missing=True)
raise SystemExit(result)
'@ | & .\.venv\Scripts\python.exe -B - $widsCoverageInit
```

The mutation result applies to the selected variants. The next proposed task is block 4, write privacy-filtered JSON alerts and verify the benign and positive Replay fixtures.

### Day 3 local Replay alerts

Date: December 1, 2026, Asia/Saigon.

Replay optionally loads a detector when `replay.detection_config_path` is configured and writes privacy-filtered security-alert v1 to `alerts.output_path`. The writer validates each line and publishes a completed run as one JSONL snapshot. A run with rejected input lines publishes its valid alerts and returns `1`. A fatal error preserves an existing destination. [PowerShell demo](../collector/README.md#local-security-alert-demo) · [Vietnamese learning note](learning/19-day-3-local-alerts.md)

| Check | Result | Evidence or reason |
| --- | --- | --- |
| Benign PowerShell demo | PASS | 19 accepted records, zero alerts, empty destination, and no raw telemetry file. |
| Positive PowerShell demo | PASS | 20 accepted records, one alert with `event_count = 20`, `threshold = 20`, `window_ms = 10000`, `bssid = null`, and no raw telemetry file. |
| Alert and Replay pytest | PASS | 44 passed. Covers both input formats, schema and privacy, reruns, rejected-line status, and preservation on fatal read, validation, or publication errors. |
| Full host pytest and package dependencies | PASS | 315 passed on Python 3.14.2. `pip check` found no broken requirements. |
| Count-only Replay compatibility | PASS | The existing example reported `Accepted records: 2`. |
| Synthetic fixture identifiers | PASS | Fixture address strings are the two locally administered example addresses and the broadcast destination. |
| Demo artifact, documentation, and diff | PASS | The positive demo file passed alert v1 validation. The benign file was empty and both raw output paths were absent. Local links, the PowerShell recipe, and `git diff --check` passed. |
| Live, RF, and Wazuh | NOT RUN | This milestone covers local Replay and synthetic inputs. |

The demo wrote its outputs under the ignored `.tmp/day-3-alert-demo-672aa1bd` directory. From the repository root in Windows PowerShell, use the linked demo and rerun the test suites.

```powershell
& .\.venv\Scripts\python.exe -B -m pytest tests/unit/test_alerts.py tests/unit/test_replay.py -q -p no:cacheprovider
& .\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider
```

E05, E07, and G03 have supporting evidence. The next proposed workload is Day 4, implement and verify the serial adapter with simulated input.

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
