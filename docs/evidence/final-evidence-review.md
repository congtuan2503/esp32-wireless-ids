# MVP evidence review

January 1, 2027 · Day 7 Block 4C.1 · [Main baseline 0f13655](https://github.com/congtuan2503/esp32-wireless-ids/commit/0f136552ba364e3a0c184a9c690e8375bf577f20) · [Acceptance](../ACCEPTANCE_CHECKLIST.md)

**Handoff finding.** The offline demo reproduced the detection boundary. Physical reception and automatic publication to a private SIEM were demonstrated in separate sessions with different inputs. No recorded run takes a burst from the ESP32 antenna through to the Dashboard. Keep those claims separate during the [SOC demo](../demos/soc-demo-walkthrough.md).

## Evidence matrix

Fresh checks used the merged tree, identical to PR head `e962a0b`. Historical rows link to prior observations. The EV numbers are references within this review. The checklist still contains 50 items.

| ID | Claim and source | Observation | Limit |
| --- | --- | --- | --- |
| EV01 | [Firmware build and wire contract](../PROGRESS.md#day-5-block-3-clean-build-and-wire-contract) | Historical · ESP-IDF 6.1.1 clean builds for ESP32, synthetic wire output accepted | No new build or RF test |
| EV02 | [Physical sensor](live-to-wazuh-f07.md#scope-and-configuration) | Dec 23 · channel 11, 126 beacons and 3 probe responses | One authorized lab session, no physical burst |
| EV03 | [Live collector](../PROGRESS.md#live-to-wazuh-block-4-offline-verification) | Same session as EV02 · 129 valid USB Serial records, no rejections or alerts | No sustained capture or loss guarantee |
| EV04 | [Schema cases](../../tests/contracts/test_schemas.py) and [parser](../PROGRESS.md#day-1-shared-telemetry-parser) | Jan 1 · offline regression includes contract and invalid input checks | Validation alone cannot anonymize an identifier |
| EV05 | [Burst boundary](#offline-reproduction) | Jan 1 · independent 19 and 20 record sessions produced 0 and 1 alerts | One configured threshold and synthetic group |
| EV06 | [Live and Replay parity](../PROGRESS.md#day-4-live-and-replay-parity) | Dec 2 · matching decisions and filtered alerts with controlled clocks | Simulated Serial, no RF comparison |
| EV07 | [Alert serialization](../../collector/alerts.py) | Jan 1 · 312 bytes including LF, security-alert schema valid, null BSSID, no MAC literal | Local snapshot only |
| EV08 | [Automatic Live publication](live-to-wazuh-f07.md#evidence-chain) | Dec 23 · simulated Serial, real Agent, Manager and Dashboard. One new event matched the source timestamp, alert ID, rule `110100` and level 7 before shutdown | Historical Dashboard evidence supplied by the owner. No current availability check |
| EV09 | [Reconnect](../PROGRESS.md#day-4-live-reconnect), [shutdown](live-to-wazuh-f07.md#windows-shutdown) and [ingestion recovery](../PROGRESS.md#december-11-block-4-soc-triage-and-ingestion-recovery) | Offline timeout and restart coverage, known pipeline XFAIL. Dec 11 Agent recovery used a synthetic Replay event | No unattended reliability guarantee |
| EV10 | [Hosted regression](github-actions-g02.md) | Dec 26 and Jan 1 · PR runs and post-merge push passed with 463 passes and one known XFAIL each | Python on Windows, no hardware or SIEM dependency |
| EV11 | [Publication review](publication-review-g08.md#block-4c1-review) | Jan 1 · checked selected files, local Git history and three public CI runs | Applies to the reviewed content only |

## Offline reproduction

From the Windows repository root, use the existing project environment and the [Windows regression commands](../../tests/README.md#windows-ci-reproduction). Then run the three PowerShell blocks in the [Offline walkthrough](../demos/soc-demo-walkthrough.md#before-the-clock-starts) in order. Use fresh snapshots outside the Agent watch path.

- Python 3.14.2 · dependency check and 27 validator tests passed. The full suite included these tests and reported 463 passed, one known XFAIL in 14.97 s. The JUnit validator confirmed zero failures, errors and unexpected skips.
- Both Replay processes returned 0. The benign snapshot was empty. The positive snapshot contained one schema-valid `WIDS-MGMT-BURST` alert for deauthentication, with count and threshold 20, window 10,000 ms and null BSSID. Neither session wrote raw telemetry.
- The [example configuration](../../configs/detection.example.toml) groups by sensor, BSSID and subtype. The [detector](../../detection/burst.py) expires observations at or before the window start and suppresses repeats for 30 seconds after a trigger. Fresh sessions isolate the boundary. These two snapshots alone do not test cooldown.
- For the historical F07 comparison, the Agent reported one event and 312 additional bytes. The [Wazuh rule](../../wazuh/rules/esp32-wids_rules.xml) maps the project alert to level 7. Today's local output was never forwarded to Wazuh.

## Operational limits and open work

| Risk | Handling |
| --- | --- |
| Coverage depends on channel, BSSID selection and traffic observed | State the capture scope. Avoid extrapolating reception to other networks or a complete physical burst path. |
| A burst can have legitimate causes | Correlate with AP logs, change windows and user impact before declaring an incident. |
| PowerShell pipeline interruption can lose the summary after a write | Use a bounded timeout when a final status is required. Inspect the log before retrying. The original lab exit cause remains unresolved. |
| Capacity, latency and long-running stability remain unmeasured | Agree on G05 workload, metrics and numerical targets before benchmarking. Neither pytest duration nor the single 739 ms F07 timestamp difference establishes a performance target. |

G05 and G09 remain open. The final report must reconcile all 50 items. No new firmware build, physical run, lab access, benchmark or release was part of this review.
