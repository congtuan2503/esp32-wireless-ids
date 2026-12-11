# Verify Wazuh ingestion recovery

The lab flow is Replay JSONL → Windows Logcollector and Agent → Wazuh Manager → Filebeat → Wazuh Indexer → Dashboard. Identify the last stage that contains the expected event before changing a service. [Wazuh alert forwarding](https://documentation.wazuh.com/current/user-manual/manager/alert-management.html)

## Locate the missing alert

| Evidence at the current stage | Next check |
| --- | --- |
| Replay output is missing or has an unexpected count | Check its exit code, the approved fixture, the detector configuration, and the alert snapshot. A benign run yields zero WIDS alerts and a positive run yields one. |
| Replay produced a valid alert | Confirm exactly one LF-terminated UTF-8 line was appended to the configured watched file. Check the service identity's read access and recent Logcollector messages in `ossec.log`. |
| Logcollector read the line | Check the Agent's status and recent keepalive on the Manager. From Windows, verify the configured data port, which is TCP `1514` in the lab. A successful TCP probe verifies reachability. |
| The Agent is connected but `alerts.json` has no match | Check the exact Agent ID and source timestamp, Manager logs, and the active rule. Run `wazuh-logtest` on the sanitized JSON to verify decoder/rule behavior separately. |
| Manager wrote the alert but the Indexer has no match | Check Filebeat status and journal, run `filebeat test output` and search `wazuh-alerts-*` for the exact alert ID. The output test checks connectivity and authentication. |
| The Indexer has the alert | Check Dashboard time range and timezone, Agent and rule filters, the selected data view, and read permissions. |

Read-only checks on Windows PowerShell, from the repository root. Set the Manager address and override the log path if the deployment uses a different location.

```powershell
$managerAddress = '<lab-manager-address>'
$watchedLog = Join-Path (Get-Location).Path '.tmp/day-6-block-1/esp32-wids.jsonl'
Get-Service -Name WazuhSvc
Get-Item -LiteralPath $watchedLog
Get-Acl -LiteralPath $watchedLog
Test-NetConnection -ComputerName $managerAddress -Port 1514
```

Read-only checks from the Linux Manager over authenticated SSH. Replace the lab Agent ID for another deployment. Review output locally before sharing.

```bash
sudo /var/ossec/bin/agent_control -i 002
systemctl is-active wazuh-manager filebeat wazuh-indexer wazuh-dashboard
sudo journalctl -u filebeat --since '15 minutes ago'
sudo filebeat test output
```

## Exercise an approved Agent interruption

1. Verify the Windows service is the dedicated project Agent, check the Manager keepalive, and confirm Logcollector watches the configured JSONL. Run the benign and positive fixtures. Publish the positive alert once. Confirm exactly one Dashboard hit by source timestamp and record its Manager alert ID. [Replay publishing instructions](../../wazuh/deployment/README.md#publish-a-synthetic-alert)
2. In an elevated Windows PowerShell session, run the block below during the approved test window. It records the stop and starts the Agent immediately after observation. Check service state on any error and restore `Running` before proceeding.

```powershell
$service = Get-Service -Name WazuhSvc -ErrorAction Stop
if ($service.Status -ne 'Running') { throw 'The project Agent must be running at baseline.' }
try {
    Stop-Service -Name WazuhSvc -ErrorAction Stop
    $service.WaitForStatus('Stopped', [TimeSpan]::FromSeconds(30))
    Get-Service -Name WazuhSvc | Select-Object Name, Status
} finally {
    $service.Refresh()
    if ($service.Status -eq 'StopPending') {
        $service.WaitForStatus('Stopped', [TimeSpan]::FromSeconds(30))
        $service.Refresh()
    }
    if ($service.Status -eq 'Stopped') {
        Start-Service -Name WazuhSvc -ErrorAction Stop
        $service.WaitForStatus('Running', [TimeSpan]::FromSeconds(30))
    }
}
```

3. Verify `Running` on Windows, `Active` with a keepalive after startup on the Manager, and a fresh Logcollector message for the watched file. An immediate start after a short stop may occur before the Manager reports `Disconnected`.
4. Run fresh benign and positive Replay fixtures, then append the new positive line once. Look up the source timestamp in `alerts.json`, record the Manager alert ID, and find that same ID in Dashboard Events. The lab profile monitors new lines after startup. Publish after Logcollector resumes. [Logcollector startup behavior](https://documentation.wazuh.com/current/user-manual/reference/ossec-conf/localfile.html#only-future-events)
5. Record the baseline and recovery alert IDs, UTC timestamps, service states, and pass or fail. A pass requires exactly one new alert for the recovery Replay with matching Agent, rule, severity, and source timestamp. This exercise covers collection of new events after startup. Backlog recovery requires its own test.

Use a read-only status and connectivity check for shared Azure services during this Agent exercise. For a short interruption, establish recovery with the full synthetic event path even if the connection checks pass. [Dashboard troubleshooting](https://documentation.wazuh.com/current/user-manual/wazuh-dashboard/troubleshooting.html#no-alerts-on-the-wazuh-dashboard-error)

## Verify private Dashboard access

Confirm the VM NIC's effective rules in Azure Portal. In the lab, the NSG denies inbound TCP `443` from any source to the Dashboard VM's private IPv4 address, while SSH is available from the authorized source on TCP `22`. Open a fresh SSH connection so the check exercises the current rules. [Azure effective security rules](https://learn.microsoft.com/azure/virtual-network/diagnose-network-traffic-filter-problem)

From Windows PowerShell, set the VM address, SSH username, existing private key path, and an available local port.

```powershell
$vmPublicAddress = '<lab-vm-public-address>'
$sshUser = '<ssh-user>'
$sshKey = '<path-to-existing-private-key>'
$localPort = 8443
Test-NetConnection -ComputerName $vmPublicAddress -Port 443
ssh -o ExitOnForwardFailure=yes -i $sshKey -N `
    -L "127.0.0.1:${localPort}:127.0.0.1:443" "$sshUser@$vmPublicAddress"
```

The public TCP probe should report `TcpTestSucceeded: False`. With the tunnel running, open HTTPS on the chosen Windows loopback port, sign in, and confirm a known synthetic alert by rule ID and source timestamp. Compare the outcome with the Azure effective rule, and record evidence without resource identifiers or credentials. [F05 verification evidence](../PROGRESS.md#december-11-f05-private-dashboard-access)
