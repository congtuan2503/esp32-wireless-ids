# Contract tests

[`test_schemas.py`](test_schemas.py) exercises the three bundled schemas, the expected validity of synthetic records, and the TOML examples. It also checks that the sample Replay configuration points to an existing fixture.

Use [shared fixture data](../fixtures/README.md) for stable examples. Build variations inside tests for focused boundary checks. These tests exercise the current schema code and fixtures. Runtime checks for serial framing, detection, and Wazuh belong with the corresponding implementation when it exists.

From the repository root in Windows PowerShell:

```powershell
& .\.venv\Scripts\python.exe -m pytest tests/contracts -q
```
