param(
  [Parameter(Mandatory = $true)]
  [ValidatePattern('^\d{4}-\d{2}-\d{2}(-\d+)?$')]
  [string]$Date,
  [switch]$Preview,
  [switch]$Finalize,
  [switch]$Force
)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Push-Location -LiteralPath $projectRoot
try {
$env:AI_TOPIC_DATE = $Date
$remotion = Join-Path $projectRoot 'node_modules\.bin\remotion.CMD'
$tsc = Join-Path $projectRoot 'node_modules\.bin\tsc.CMD'
$dateCompact = $Date.Replace('-', '')
$outputDir = Join-Path $projectRoot "$Date\output"
$runtime = Get-Content -LiteralPath (Join-Path $projectRoot 'runtime.paths.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$pythonCommand = if ($env:AI_PYTHON) { $env:AI_PYTHON } else { $runtime.workflowPython }

$nodeBin = if ($env:AI_NODE_BIN) { $env:AI_NODE_BIN } else { Split-Path -Parent $runtime.nodeExecutable }
if (-not (Test-Path -LiteralPath $nodeBin)) { throw "Bundled Node.js directory not found: $nodeBin" }
$env:Path = "$nodeBin;$env:Path"

if (-not (Test-Path -LiteralPath $remotion)) { throw "Remotion CLI not found: $remotion" }
if (-not (Test-Path -LiteralPath $tsc)) { throw "TypeScript CLI not found: $tsc" }
if (-not (Test-Path -LiteralPath $pythonCommand)) { throw "Workflow Python not found: $pythonCommand" }
if ($Finalize) {
  if ($Preview) { throw 'Preview and Finalize cannot be combined.' }
  & $pythonCommand -X utf8 (Join-Path $PSScriptRoot 'release_check.py') --date $Date --stage final
  if ($LASTEXITCODE -ne 0) { throw 'Final release gate failed.' }
  & $pythonCommand -X utf8 (Join-Path $PSScriptRoot 'package_episode.py') --date $Date
  if ($LASTEXITCODE -ne 0) { throw 'Package failed.' }
  exit 0
}
# The controller performs select/pre-render and TypeScript while holding the
# shared render lock, so another daily episode cannot switch the bundled data.
New-Item -ItemType Directory -Force -Path $outputDir | Out-Null

$renderArgs = @('--date', $Date)
if ($Preview) { $renderArgs += '--preview' }
if ($Force) { $renderArgs += '--force' }
& $pythonCommand -X utf8 (Join-Path $PSScriptRoot 'render_artifacts.py') @renderArgs
if ($LASTEXITCODE -ne 0) { throw 'Artifact render failed; inspect the render pipeline receipt.' }
if ($Preview) { exit 0 }
if (Test-Path -LiteralPath (Join-Path $projectRoot "$Date\data\review_scope.json")) {
  & $pythonCommand -X utf8 (Join-Path $PSScriptRoot 'media_review.py') --date $Date --video-only
  if ($LASTEXITCODE -ne 0) { throw 'Review preparation failed. Check references/episode-review.md.' }
}
Write-Output 'Internal production step: inspect the current MP4, write hash-bound visual_review.json, then run this script with -Finalize. No additional user approval.'

} finally {
  Pop-Location
}
