# Windows Agent for the ESP32-WIDS lab

Run the Python collector and Wazuh Agent on the Windows 11 host. The Agent reads one local JSONL file and forwards new lines to the private Wazuh Manager. The Manager handles decoding and rule evaluation. The Indexer and Dashboard serve the SOC workflow. [Wazuh architecture](https://documentation.wazuh.com/current/getting-started/architecture.html)

## Prepare the watched file

Run the PowerShell blocks from the repository root with the project virtual environment set up. These paths keep lab artifacts in the ignored project scratch directory. The Agent's Windows service identity needs read access to the file and its parent path. Use a local path on the host. [Wazuh file monitoring](https://documentation.wazuh.com/current/user-manual/capabilities/log-data-collection/monitoring-log-files.html)

```powershell
$widsScratch = [IO.Path]::GetFullPath((Join-Path (Get-Location).Path '.tmp/day-6-block-1'))
$widsLog = Join-Path $widsScratch 'esp32-wids.jsonl'
[IO.Directory]::CreateDirectory($widsScratch) | Out-Null
if (-not [IO.File]::Exists($widsLog)) {
    [IO.File]::Open($widsLog, 'OpenOrCreate', 'Write', 'ReadWrite').Dispose()
}
```

The Agent watches this file for new lines. Replay publishes a fresh snapshot at the end of each run, so the publishing step below appends the validated line to the watched file. [Replay output behavior](../../collector/README.md#local-security-alert-demo) · [Wazuh `only-future-events`](https://documentation.wazuh.com/current/user-manual/reference/ossec-conf/localfile.html#only-future-events)

## Install and configure the Agent

1. Confirm the private Manager address, version, and enrollment method. An administrator can run `sudo /var/ossec/bin/wazuh-control info -v` on a standard Linux Manager. Choose an Agent version matching the Manager when available. The Manager must be at least as new as the Agent. Confirm reachability from Windows on the configured event and enrollment ports, which default to TCP 1514 and 1515 respectively. [Manager version command](https://documentation.wazuh.com/current/user-manual/reference/tools/wazuh-control.html) · [Version compatibility](https://documentation.wazuh.com/current/upgrade-guide/index.html) · [Enrollment troubleshooting](https://documentation.wazuh.com/current/user-manual/agent/agent-enrollment/troubleshooting.html)
2. Install the official Windows MSI as an administrator and keep a copy of that MSI in the lab scratch directory for cleanup. Use the installation method without enrollment variables and leave the service stopped while preparing the profile. [Windows installation](https://documentation.wazuh.com/current/installation-guide/wazuh-agent/wazuh-agent-package-windows.html)
3. For the project Agent, use the [example profile](esp32-wids-agent.example.xml). Replace both occurrences of `WIDS_MANAGER_ADDRESS`, set a unique `WIDS_AGENT_NAME`, and replace `WIDS_ALERT_LOG_PATH` with the absolute `$widsLog` path. Adjust the ports and use the lab's enrollment method if they differ from the example. Keep enrollment credentials local. Save the profile as UTF-8 without a BOM or XML declaration, matching the tested v4.9.2 format. In the default Windows installation, the live configuration is `C:\Program Files (x86)\ossec-agent\ossec.conf`. Work from a copy and back up the installed files before applying the profile. [Windows enrollment configuration](https://documentation.wazuh.com/current/user-manual/agent/agent-enrollment/enrollment-methods/via-agent-configuration/windows-endpoint.html)
4. The profile contains one JSON log source and disables inventory, file integrity monitoring, rootcheck, SCA, and Active Response. Set `agent.remote_conf=0` in the Agent's `local_internal_options.conf` before starting this project Agent so shared configuration does not add other host log sources. Start the service and confirm it connects to the intended Manager and can read the watched file. [Wazuh internal configuration](https://documentation.wazuh.com/current/user-manual/reference/internal-options.html) · [Agent connection](https://documentation.wazuh.com/current/user-manual/agent/agent-management/agent-connection.html)

## Publish a synthetic alert

With the Agent watching the file, run the [local security alert demo](../../collector/README.md#local-security-alert-demo) in the same PowerShell session. The demo sets `$demoRoot` and verifies the benign and positive snapshots against their expected alert counts. Run it afresh for each submission to produce a new timestamp.

```powershell
$widsBenign = @(Get-Content -LiteralPath "$demoRoot/benign.alerts.jsonl" -Encoding utf8 -ErrorAction Stop)
$widsPositive = @(Get-Content -LiteralPath "$demoRoot/positive.alerts.jsonl" -Encoding utf8 -ErrorAction Stop)
if ($widsBenign.Count -ne 0 -or $widsPositive.Count -ne 1) {
    throw 'Expected zero benign alerts and one positive alert.'
}
$widsAlert = $widsPositive[0] | ConvertFrom-Json -ErrorAction Stop
if ($widsAlert.project -cne 'ESP32-WIDS' -or $widsAlert.schema_version -cne '1.0' -or
    $widsAlert.rule_id -cne 'WIDS-MGMT-BURST' -or $null -ne $widsAlert.evidence.bssid) {
    throw 'Expected the synthetic WIDS burst alert with a redacted BSSID.'
}
[IO.File]::AppendAllText($widsLog, $widsPositive[0] + "`n", [Text.UTF8Encoding]::new($false))
Write-Output "Queued $($widsAlert.rule_id) from $($widsAlert.sensor_id) in the Agent file."
```

Use the Agent's `ossec.log` to confirm that Logcollector is watching the file. If the version provides `wazuh-logcollector.state`, compare the watched file's event and target counters with a baseline. The Agent typically refreshes that file once per minute. Record local file output, Agent log collection, Manager receipt, and Dashboard evidence independently. A WIDS-specific Dashboard match needs the rule from Block 2. [Logcollector statistics](https://documentation.wazuh.com/current/user-manual/reference/statistics-files/wazuh-logcollector-state.html)

## Remove the project Agent at closeout

Keep the sanitized evidence you need for the handoff. For a dedicated project Agent, use the original MSI to uninstall it as an administrator. Check that `Get-Service -Name WazuhSvc -ErrorAction SilentlyContinue` returns no service and review any files left in the verified installation directory. Remove the project's ignored scratch folder and any project-specific backup or installer copies when you no longer need them. [Windows Agent uninstallation](https://documentation.wazuh.com/current/installation-guide/uninstalling-wazuh/agent.html#uninstalling-a-windows-wazuh-agent)

If you keep the Agent for another use, restore its pre-project configuration and remove the WIDS log file after the Agent stops watching it. On the Manager, an administrator can remove this project's enrollment by its exact Agent ID. The lab's retention policy governs alert history. [Removing an enrolled Agent](https://documentation.wazuh.com/current/user-manual/agent/agent-management/remove-agents/index.html) · [Indexer retention](https://documentation.wazuh.com/current/user-manual/wazuh-indexer-cluster/index-lifecycle-management.html#index-retention)
