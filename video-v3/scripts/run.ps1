param([Parameter(Position=0)][string]$Action='doctor',[Parameter(ValueFromRemainingArguments=$true)][string[]]$Rest)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$runtime=Get-Content -Raw -LiteralPath (Join-Path $root 'runtime.paths.json') | ConvertFrom-Json
$env:PYTHONUTF8='1'
$env:PYTHONDONTWRITEBYTECODE='1'
& $runtime.workflowPython -X utf8 (Join-Path $PSScriptRoot 'workflow.py') $Action @Rest
exit $LASTEXITCODE
