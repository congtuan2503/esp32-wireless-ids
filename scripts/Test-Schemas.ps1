# Run from any working directory after installing the development dependencies.
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$pythonPath = Join-Path $projectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $pythonPath)) {
    throw 'Create .venv and install .[dev,live] from the repository root first.'
}
Push-Location -LiteralPath $projectRoot
try {
    & $pythonPath -m pytest tests/contracts/test_schemas.py -q
    $testExitCode = $LASTEXITCODE
}
finally {
    Pop-Location
}
exit $testExitCode
