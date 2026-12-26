# Automated tests

| Folder | Responsibility |
| --- | --- |
| [Contracts](contracts/README.md) | Check schema definitions, accepted and rejected records, and example configuration. |
| [Unit](unit/README.md) | Check parsing, both Replay formats, simulated serial, reconnects, detection, error handling and alert snapshots. |
| [Integration](integration/test_live_offline.py) | Run the Live pipeline with simulated Serial and compare local alerts with Replay. |
| [Firmware](firmware/) | Separate native C and synthetic UART checks. See the [firmware guide](../firmware/README.md#offline-sensor-checks). |
| [Fixtures](fixtures/README.md) | Synthetic examples shared by automated checks and documentation. |

Add new contract checks alongside the existing suite. Group unit tests by responsibility and use the shared fixture directory for sample input. Keep real identifiers and captures out of all test data.

From the repository root on Windows, with the project virtual environment installed, run the full offline Python suite. The suite uses synthetic input and simulated serial. It requires neither an ESP32 nor a running SIEM.

```powershell
& .\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --basetemp ".tmp/pytest-$(New-Guid)"
```

The [schema helper](../scripts/README.md) runs the focused contract file.

## Windows CI reproduction

Run in PowerShell 7 from the repository root after [Python setup](../README.md#python-setup-on-windows-11). Use Python 3.14 to match the job. The temporary directory must support hard links. The two console tests require Windows, and the pipeline case also needs `pwsh` on PATH.

```powershell
$python = '.\.venv\Scripts\python.exe'
$root = ".tmp/ci-$(New-Guid)"
New-Item -ItemType Directory -Path $root -ErrorAction Stop | Out-Null
& $python -m pip check
if ($LASTEXITCODE -ne 0) { throw 'Dependency check failed.' }
& $python -B -m pytest -q -ra --tb=short --show-capture=no -p no:cacheprovider --basetemp "$root/tests" --junitxml "$root/results.xml"
$testExit = $LASTEXITCODE
& $python -B -m scripts.check_ci_results "$root/results.xml" --pytest-exit $testExit --summary "$root/summary.md"
if ($LASTEXITCODE -ne 0 -or $testExit -ne 0) { throw 'Review the failing check.' }
Get-Content -LiteralPath "$root/summary.md"
```

See the [workflow guide](../.github/workflows/README.md) for the acceptance policy. Inspect raw XML locally only. It may include hostnames or exception text.

## Live offline verification

Run the five Block 4 cases from the repository root in PowerShell.

```powershell
& .\.venv\Scripts\python.exe -B -m pytest tests/integration/test_live_offline.py -q -p no:cacheprovider --basetemp ".tmp/live-$(New-Guid)"
```

The tests inject a byte stream into `live_cli.run` and use temporary logs. A separate Python process reads the file between Serial batches while the writer is open. Independent 19- and 20-event sessions check the threshold. A longer session checks invalid input, cooldown expiry, privacy and Replay parity. Two more cases cover reconnect and restart, then refusal to append to an incomplete log. The [writer unit tests](unit/test_live_writer.py) inject I/O failures.

Physical observations are recorded separately in [Block 4 evidence](../docs/PROGRESS.md#live-to-wazuh-block-4-offline-verification). No test here contacts Wazuh or opens a physical port.

## Private lab runner tests

[Runner tests](integration/test_verify_live_wazuh.py) use a temporary watched file and replace the observation wait. They check benign and positive sessions, interrupt and timeout handling, competing writes, changed history, missing files and incomplete tails. Run from the repository root in PowerShell.

```powershell
& .\.venv\Scripts\python.exe -B -m pytest tests/integration/test_verify_live_wazuh.py -q -p no:cacheprovider
```

These tests cannot establish Agent collection or private ingestion. The [lab procedure](../wazuh/deployment/README.md#verify-live-ingestion) requires separate authorization and evidence.
