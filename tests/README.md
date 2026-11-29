# Automated tests

| Folder | Responsibility |
| --- | --- |
| [Contracts](contracts/README.md) | Check schema definitions, accepted and rejected records, and example configuration. |
| [Unit](unit/README.md) | Check strict telemetry parsing and safe error reporting through the public parser interface. |
| [Fixtures](fixtures/README.md) | Synthetic examples shared by automated checks and documentation. |

Add new contract checks alongside the existing suite. As executable components are added, group their tests by responsibility and use the shared fixture directory for sample input. Keep real identifiers and captures out of all test data.

From the repository root on Windows, with the project virtual environment installed, run the full suite:

```powershell
& .\.venv\Scripts\python.exe -m pytest -q
```

The [schema helper](../scripts/README.md) runs the focused contract file.
