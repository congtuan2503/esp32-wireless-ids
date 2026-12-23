# Developer scripts

Use this directory for small, repeatable developer commands. Application logic belongs with the relevant runtime component.

[`Test-Schemas.ps1`](Test-Schemas.ps1) locates the repository from its own path, uses `.venv`, and returns the pytest exit code. From the repository root in Windows PowerShell, run it after completing the [Python setup](../README.md#python-setup-on-windows-11).

```powershell
& .\scripts\Test-Schemas.ps1
```

See the [tests index](../tests/README.md) for the direct Python command.

## Verify a Live session in the private lab

Use [verify_live_wazuh.py](verify_live_wazuh.py) from the repository root with the project environment. First follow the [deployment preflight](../wazuh/deployment/README.md#verify-live-ingestion). The **positive command publishes one synthetic alert to the configured log**. Run it only with the owner’s approval and the private lab ready.

```powershell
$config = ".tmp/live-wazuh-block5/live.lab.toml"
& .\.venv\Scripts\python.exe -B -m collector.live_cli --config $config --check-config
& .\.venv\Scripts\python.exe -B -m scripts.verify_live_wazuh --config $config --scenario benign
# After checking the benign result and confirming the Manager and Dashboard are ready
& .\.venv\Scripts\python.exe -B -m scripts.verify_live_wazuh --config $config --scenario positive --timeout 600
```

Run each command separately. Stop on any failure. The script requires an existing readable and writable log, the sample detection settings and a valid Live config. It feeds the selected fixture as prefixed bytes through the injected Serial adapter. The configured port is never opened. Both sessions retain the original file in memory to check that the entire prefix survives. Use a small dedicated lab log.

The JSON summary appears on stdout while the writer is open. It contains the starting byte and line counts, line delta and, for a positive match, the source UTC and filtered evidence. Capture this output separately from the watched log. The positive hold defaults to 300 seconds (1–1800). Use Ctrl+C after correlation. Timeout or a successful local exit alone provides no SIEM evidence. If publication is uncertain, inspect the log and downstream records before considering another run.

On Windows, prefer a bounded hold and let it expire for an auditable final status. Run the command directly when possible. In [offline Windows tests](../docs/evidence/live-to-wazuh-f07.md#windows-shutdown), direct Ctrl+C during the hold completed cleanly. A PowerShell pipeline lost the final summary even though the interpreter exited 0. The earlier lab terminal reported `0xC000013A`. After interruption, check for remaining runner processes, prior bytes, the added line and the Manager match count before considering another run.
