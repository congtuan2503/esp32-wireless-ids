# F07 · Continuous Live publication to private Wazuh

**Accepted December 23, 2026 (Asia/Saigon).** The [F07 criterion](../ACCEPTANCE_CHECKLIST.md#f--wazuh-and-soc-workflow) requires automatic publication and correlation while Live is running. The observed alert reached the private Dashboard before the operator interrupted the process. The Windows pipeline exit remains a separate limitation.

## Scope and configuration

| Run | Source and destination | What it establishes |
| --- | --- | --- |
| [Physical reception](../PROGRESS.md#live-to-wazuh-block-4-offline-verification) | ESP32 with ESP-IDF 6.1.1, passive channel 11, USB Serial | 126 beacons and 3 probe responses in 15.11 seconds, no rejections or alerts. No physical burst was tested. |
| [Offline integration](../../tests/integration/test_live_offline.py) | Simulated Serial and temporary logs | Independent 19/20 sessions, visibility from a second process, cooldown, reconnect, restart and Replay parity. |
| [Private lab](../PROGRESS.md#live-to-wazuh-block-5-private-lab-verification) | Synthetic Serial through the Live runner, real Windows Agent and private Wazuh | F07 evidence below. Earlier manual Replay publication is excluded. |

The host ran Windows 11 and Python 3.14.2. Agent, Manager, Indexer and Dashboard used Wazuh 4.9.2. The [lab runner](../../scripts/verify_live_wazuh.py) used separate invocations of `live_cli.run` with the [sample rule](../../configs/detection.example.toml). Only the Serial device was replaced. The runner prefixed each synthetic record with `WIDS:`. The ignored local TOML pointed to the existing Agent JSON location with future events enabled. One writer appended to that file. Replay used a separate snapshot.

## Evidence chain

| Observation | Result on December 23 |
| --- | --- |
| Agent readiness | Fresh ACK, active Agent 002, watched location present in logcollector statistics. Deployed XML matched the [repository rule](../../wazuh/rules/esp32-wids_rules.xml). |
| Benign | 19 records. Five lines, 1,560 bytes before and after. Hash unchanged. |
| Positive | 20 records with fresh detector state. The runner checked the old byte prefix before reporting the new line. Six lines, 1,872 bytes after publication. One schema-valid 312-byte addition including LF. No manual append. |
| Source | `2026-12-23T12:46:20.044Z`, `lab-sensor-01`, `WIDS-MGMT-BURST`, severity `medium`, deauthentication count 20, threshold 20, window 10,000 ms. Original JSON BSSID was null. |
| Forwarding | Agent counters increased by one event and 312 bytes, zero drops. |
| Manager | One matching record at `12:46:20.783Z`. Alert ID `1798029980.12275`, rule `110100`, level 7. |
| Dashboard | The owner supplied Events JSON through the private Dashboard. Checked by `12:48:46Z` while the runner was open. The Manager alert ID, both timestamps, Agent, sensor, rule, level and counters matched. Decoded counters and null were strings. The original JSON retained their types. |
| After stop | At `12:49:10Z`, zero runner processes and one matching Manager record. The same six lines remained. No retry. |

Block 6 cross-checked the local summaries, schema and final watched file against the recorded Manager and owner-supplied Dashboard evidence. The pre-append prefix check comes from the running verifier. No new lab event was sent. The 739 ms timestamp difference is one observation, with no throughput or latency guarantee.

## Windows shutdown

The Block 5 terminal returned `0xC000013A` after Ctrl+C. The final Python summary was unavailable. The subsequent [offline test](../../tests/integration/test_windows_shutdown.py) delivered a Windows console Ctrl+C event during the positive hold in a dedicated hidden console.

| Scenario | Evidence |
| --- | --- |
| Direct invocation | PASS. Interpreter and virtual environment launcher exited 0 with the final summary. |
| PowerShell 7.6.9 pipeline | XFAIL. Interpreter exited 0, launcher returned `0xFFFFFFFF`, shell returned 1, final summary missing. The alert remained complete. This reproduces the symptom with a different status from the lab terminal. The original cause remains unconfirmed. |
| Timeout, restart and interrupted write | PASS. Normal expiration completed with exit 0. Restart preserved existing bytes. An injected interrupt at publication reported failure. |

The runner was unchanged. Use a bounded timeout when the caller requires a final status. Never infer successful publication solely from the shell status or retry an uncertain write without inspecting the log.

## Reproduction

From the repository root in Windows PowerShell with the project environment, run these offline checks. The console tests require Windows and the pipeline case requires PowerShell 7.

```powershell
& .\.venv\Scripts\python.exe -B -m pytest tests/integration/test_windows_shutdown.py -s -q -rx -p no:cacheprovider
& .\.venv\Scripts\python.exe -B -m pytest -q -rx -p no:cacheprovider --basetemp ".tmp/pytest-$(New-Guid)"
```

Full regression recorded 436 passed and one expected pipeline failure. The [private procedure](../../wazuh/deployment/README.md#verify-live-ingestion) and [command reference](../../scripts/README.md#verify-a-live-session-in-the-private-lab) describe the original separate benign and positive runs. The positive hold was 420 seconds. A repeat requires an authorized lab and publishes another alert. Keep local configuration, credentials and raw Dashboard exports private.
