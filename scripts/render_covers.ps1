param(
  [Parameter(Mandatory = $true)]
  [ValidatePattern('^\d{4}-\d{2}-\d{2}(-\d+)?$')]
  [string]$Date,
  [switch]$Force
)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Push-Location -LiteralPath $projectRoot
try {
# The render controller selects and checks this episode under the shared lock.
$env:AI_TOPIC_DATE = $Date
$remotion = Join-Path $projectRoot 'node_modules\.bin\remotion.CMD'
$outputDir = Join-Path $projectRoot "$Date\output"
$dateCompact = $Date.Replace('-', '')
$runtime = Get-Content -LiteralPath (Join-Path $projectRoot 'runtime.paths.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$nodeBin = if ($env:AI_NODE_BIN) { $env:AI_NODE_BIN } else { Split-Path -Parent $runtime.nodeExecutable }
if (-not (Test-Path -LiteralPath $nodeBin)) { throw "Bundled Node.js directory not found: $nodeBin" }
$env:Path = "$nodeBin;$env:Path"

if (-not (Test-Path -LiteralPath $remotion)) { throw "Remotion CLI not found: $remotion" }
New-Item -ItemType Directory -Force -Path $outputDir | Out-Null

$pythonCommand = if ($env:AI_PYTHON) { $env:AI_PYTHON } else { $runtime.workflowPython }
$renderArgs = @('--date', $Date, '--covers-only')
if ($Force) { $renderArgs += '--force' }
& $pythonCommand -X utf8 (Join-Path $PSScriptRoot 'render_artifacts.py') @renderArgs
if ($LASTEXITCODE -ne 0) { throw 'Cover render failed.' }
Write-Output "Rendered AI topic covers for $Date"

} finally {
  Pop-Location
}
