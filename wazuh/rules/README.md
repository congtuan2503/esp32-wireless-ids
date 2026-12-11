# ESP32-WIDS Manager rule

[esp32-wids_rules.xml](esp32-wids_rules.xml) maps the management-frame burst alert to Wazuh rule 110100 in the esp32_wids group. The rule was installed in `/var/ossec/etc/rules/` on the lab Manager and tested with Wazuh v4.9.2. Manager activation and live ingestion belong to Block 3. [Block 2 evidence](../../docs/PROGRESS.md#december-11-block-2-wazuh-rule)

## Matching and alert level

| Decoded field | Required value |
| --- | --- |
| project | ESP32-WIDS |
| schema_version | 1.0 |
| rule_id | WIDS-MGMT-BURST |
| event_type | management_frame_burst |
| severity | medium |

All five fields must match exactly. The JSON decoder also extracts the sensor, timestamp, event count, threshold, and window for investigation. Python owns the burst calculation and cooldown. This mapping assigns Wazuh level 7 to the medium alert.

On the lab Manager, bundled rule 86600 matches JSON events with a timestamp and event_type first. The WIDS rule uses it as its parent and then applies the WIDS field checks. The test verified the final rule's esp32_wids group. [Wazuh 4.9.2 parent rule](https://raw.githubusercontent.com/wazuh/wazuh/v4.9.2/ruleset/rules/0475-suricata_rules.xml)

## Reproduce with wazuh-logtest

Run from the repository root in Windows PowerShell. Replace the SSH destination and key path with your lab values. These commands use the installed rule on the Manager and a new logtest session for each one-line fixture. The login needs permission to run wazuh-logtest with sudo.

```powershell
$widsTarget = 'VM_USER@VM_ADDRESS'
$widsKey = 'C:\path\to\your-key.pem'
Get-Content -LiteralPath 'tests/fixtures/alerts/wazuh-burst.positive.jsonl' |
    ssh -i $widsKey $widsTarget 'sudo -n /var/ossec/bin/wazuh-logtest -q -U 110100:7:json'
$LASTEXITCODE

Get-Content -LiteralPath 'tests/fixtures/alerts/wazuh-burst.control.jsonl' |
    ssh -i $widsKey $widsTarget 'sudo -n /var/ossec/bin/wazuh-logtest' 2>&1
```

Expect exit code 0 for the positive check. For the control, Phase 2 should show decoder json and Phase 3 should omit rule 110100. Run the positive command without the `-q` and `-U` options to see the sensor and evidence fields in Phase 2 and the rule, level, and group in Phase 3. The Agent profile and JSONL handoff are documented in [deployment](../deployment/README.md). [Wazuh logtest options](https://documentation.wazuh.com/current/user-manual/reference/tools/wazuh-logtest.html)
