# Developer scripts

Use this directory for small, repeatable developer commands. Application logic belongs with the relevant runtime component.

[`Test-Schemas.ps1`](Test-Schemas.ps1) locates the repository from its own path, uses `.venv`, and returns the pytest exit code. From the repository root in Windows PowerShell, run it after completing the [Python setup](../README.md#python-setup-on-windows-11).

```powershell
& .\scripts\Test-Schemas.ps1
```

See the [tests index](../tests/README.md) for the direct Python command.
