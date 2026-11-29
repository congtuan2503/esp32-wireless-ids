# Unit tests

The telemetry parser suite checks one complete record at the collector boundary. It uses synthetic fixtures and exercises strict JSON decoding, schema validation, and safe error codes.

From the repository root in Windows PowerShell, run `& .\.venv\Scripts\python.exe -m pytest tests/unit/test_parser.py -q` for the focused suite. See [the test index](../README.md) for the full suite.
