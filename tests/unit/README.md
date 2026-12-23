# Unit tests

The telemetry parser suite checks one complete record at the collector boundary. It uses synthetic fixtures and exercises strict JSON decoding, schema validation, and safe error codes.

The [burst detector suite](test_detection.py) loads TOML settings, compares both input formats through `iter_replay`, and covers grouping, session reset, window edges, and cooldown with synthetic metadata. The [boundary inventory](../../docs/learning/17-day-3-boundary-audit.md) maps the approved scenarios to test functions.

The [alert tests](test_alerts.py) check v1 mapping, host UTC, and snapshot publication. The [Replay tests](test_replay.py) exercise both input formats, benign and positive counts, rejected input, and fatal file errors through the CLI entry point.

The [Live suite](test_live.py) simulates serial input, oversized lines, transport failures and reconnects. The [parity check](../../collector/README.md#live-and-replay-parity) compares decisions and filtered alerts for the same synthetic records. Physical reception has [separate evidence](../../docs/PROGRESS.md#december-5-physical-live-lab-run).

From the repository root in Windows PowerShell, run `& .\.venv\Scripts\python.exe -m pytest tests/unit/test_parser.py -q` for the parser suite and `& .\.venv\Scripts\python.exe -B -m pytest tests/unit/test_detection.py -q -p no:cacheprovider` for the detector suite. [Full suite](../README.md)
