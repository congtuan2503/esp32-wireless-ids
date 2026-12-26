# G02 · Windows offline CI

December 26, 2026 · [Workflow](../../.github/workflows/ci.yml) · [Job policy](../../.github/workflows/README.md) · [Local reproduction](../../tests/README.md#windows-ci-reproduction)

## Scope

Run the Python suite on Windows with Python 3.14 and PowerShell 7. Use synthetic fixtures and simulated Serial. No project secrets, ESP32, Azure lab, Wazuh connection or deployment steps are required. The Python environment is installed from `pyproject.toml`. The test phase has no external service dependency.

## Local evidence

The first Block 4B regression used Python 3.14.2 and pytest 9.1.1. All 27 [validator cases](../../tests/unit/test_ci_results.py) passed. The full suite collected 464 tests with 463 passing and one [known PowerShell XFAIL](live-to-wazuh-f07.md#windows-shutdown). The validator reported zero failures, errors and unexpected skips. Raw JUnit XML remains local.

## Remote evidence

G02 is pending a successful GitHub Actions run. Verify the PR head, tested merge SHA, run URL, job result, Windows coverage and reported exceptions before accepting. A local pass alone leaves G02 open.
