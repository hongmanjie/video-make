param(
  [Parameter(Position = 0, ValueFromRemainingArguments = $true)]
  [string[]]$PythonArguments
)

$ErrorActionPreference = 'Stop'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }
$projectRoot = Split-Path -Parent $PSScriptRoot
$runtimePath = Join-Path $projectRoot 'runtime.paths.json'
$runtime = Get-Content -LiteralPath $runtimePath -Raw -Encoding UTF8 | ConvertFrom-Json
$pythonExecutable = if ($env:AI_PYTHON) { $env:AI_PYTHON } else { $runtime.workflowPython }

if (-not $pythonExecutable -or -not (Test-Path -LiteralPath $pythonExecutable)) {
  throw "Workflow Python is unavailable. Set AI_PYTHON or repair runtime.paths.json: $pythonExecutable"
}

Push-Location -LiteralPath $projectRoot
try {
  & $pythonExecutable -X utf8 @PythonArguments
  $pythonExitCode = $LASTEXITCODE
} finally {
  Pop-Location
}
exit $pythonExitCode
