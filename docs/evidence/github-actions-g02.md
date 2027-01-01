# G02 · Windows offline CI

Accepted January 1, 2027 · [Workflow](../../.github/workflows/ci.yml) · [Job policy](../../.github/workflows/README.md) · [Local reproduction](../../tests/README.md#windows-ci-reproduction)

## Scope

Run the Python suite on Windows with Python 3.14 and PowerShell 7. Use synthetic fixtures and simulated Serial. No project secrets, ESP32, Azure lab, Wazuh connection or deployment steps are required. The Python environment is installed from `pyproject.toml`. The test phase has no external service dependency.

## Local evidence

The first Block 4B regression used Python 3.14.2 and pytest 9.1.1. All 27 [validator cases](../../tests/unit/test_ci_results.py) passed. The full suite collected 464 tests with 463 passing and one [known PowerShell XFAIL](live-to-wazuh-f07.md#windows-shutdown). The validator reported zero failures, errors and unexpected skips. Raw JUnit XML remains local.

## Remote evidence

**PASS with one known XFAIL.** On December 26, 2026, [PR #2](https://github.com/congtuan2503/esp32-wireless-ids/pull/2) triggered [run 51939515326](https://github.com/congtuan2503/esp32-wireless-ids/actions/runs/51939515326). The [Windows job](https://github.com/congtuan2503/esp32-wireless-ids/actions/runs/51939515326/job/160586616475) checked out the temporary merge shown below. The PR remained open.

| Revision | SHA |
| --- | --- |
| Base on main | `29fe03c7a8510719739b2017ee78b9effd959577` |
| PR head for this run | `faa65913223880698ea50b5f36aa5a318fbb69a2` |
| Tested checkout | `cbf71bf802e3d7905dda829fa3f268757d4d2a0f` |

Windows Server 2025, PowerShell 7.6.11 and Python 3.14.11. Dependency checks passed. Pytest reported 463 passes and one XFAIL in 16.71 seconds. The [validator](../../scripts/check_ci_results.py) confirmed required Windows coverage across 464 cases with zero failures, errors or unexpected skips. Only `test_console_ctrl_c[pwsh-pipeline]` matched the known launcher interruption. Automation can lose the final summary even after a clean Python exit.

## Subsequent runs

On January 1, 2027, the [updated PR run](https://github.com/congtuan2503/esp32-wireless-ids/actions/runs/53128340157) tested head `e962a0b` via temporary merge `8ac17b4`. PR #2 then merged. The [push run on main](https://github.com/congtuan2503/esp32-wireless-ids/actions/runs/53130930329) tested `0f136552ba364e3a0c184a9c690e8375bf577f20`. Both jobs passed with 463 passes, the known pipeline XFAIL and zero unexpected skips. See the [public log and artifact review](publication-review-g08.md#block-4c1-review).

**Scope of acceptance.** The job used synthetic data, read-only repository access and no project secrets. It uploaded no raw test artifacts. This evidence covers offline Python regression for the revisions above. Check the latest PR run for later revisions. Firmware, live ingestion and performance targets require separate evidence.
