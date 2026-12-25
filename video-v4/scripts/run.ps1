param([Parameter(Position=0)][string]$Action='check',[Parameter(ValueFromRemainingArguments=$true)][string[]]$Rest)
$ErrorActionPreference='Stop'
$ProjectRoot=Split-Path -Parent $PSScriptRoot
$Runtime=Get-Content -LiteralPath (Join-Path $ProjectRoot 'runtime.paths.json') -Raw | ConvertFrom-Json
& $Runtime.workflowPython -B -X utf8 (Join-Path $PSScriptRoot 'workflow.py') $Action @Rest
exit $LASTEXITCODE
