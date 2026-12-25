param(
  [Parameter(Mandatory = $true)]
  [ValidatePattern('^\d{4}-\d{2}-\d{2}(-\d+)?$')]
  [string]$Date
)
$ErrorActionPreference = 'Stop'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }
$projectRoot = Split-Path -Parent $PSScriptRoot
$runtime = Get-Content -LiteralPath (Join-Path $projectRoot 'runtime.paths.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$pythonCommand = if ($env:AI_PYTHON) { $env:AI_PYTHON } else { $runtime.workflowPython }
if (-not (Test-Path -LiteralPath $pythonCommand)) { throw "Workflow Python not found: $pythonCommand" }
& $pythonCommand -X utf8 (Join-Path $PSScriptRoot 'voiceover_pipeline.py') --date $Date
exit $LASTEXITCODE
