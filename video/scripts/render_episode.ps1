param(
  [Parameter(Mandatory = $true)]
  [ValidatePattern('^\d{4}-\d{2}-\d{2}$')]
  [string]$Date,
  [switch]$Preview,
  [switch]$Finalize,
  [ValidateRange(1, 450)]
  [int]$PreviewFrames = 450
)

$ErrorActionPreference = 'Stop'
if ($Preview -and $Finalize) { throw 'Preview and Finalize are mutually exclusive.' }
$nodeBin = [Environment]::GetEnvironmentVariable("AI_NODE_BIN")
if ($nodeBin) {
  if (-not (Test-Path -LiteralPath $nodeBin)) { throw "AI_NODE_BIN not found: $nodeBin" }
  $env:Path = "{0};{1}" -f $nodeBin, [Environment]::GetEnvironmentVariable("Path")
}
$projectRoot = Split-Path -Parent $PSScriptRoot
$remotion = Join-Path $projectRoot 'node_modules\.bin\remotion.CMD'
$tsc = Join-Path $projectRoot 'node_modules\.bin\tsc.CMD'
$runPython = Join-Path $PSScriptRoot 'run_python.ps1'
$dateCompact = $Date.Replace('-', '')
$outputDir = Join-Path $projectRoot "$Date\output"

if (-not (Test-Path -LiteralPath $remotion)) { throw "Remotion CLI not found: $remotion" }
if (-not (Test-Path -LiteralPath $tsc)) { throw "TypeScript CLI not found: $tsc" }
if (-not (Test-Path -LiteralPath $runPython)) { throw "Python wrapper not found: $runPython" }

if ($Finalize) {
  # Final QA must bind the newly rendered MP4 before packaging. This resumes
  # the same run after the producer's internal visual review; no user approval.
  # Final validation checks packaged narration and timeline. Stage these
  # first, without copying an old passed QA report into a new package.
  & $runPython 'scripts/package_episode.py' --date $Date --prepare
  if ($LASTEXITCODE -ne 0) { throw 'Deliverable preparation failed.' }
  & $runPython 'scripts/release_check.py' --date $Date --stage final
  if ($LASTEXITCODE -ne 0) { throw 'Final release gate failed.' }
  & $runPython 'scripts/package_episode.py' --date $Date
  if ($LASTEXITCODE -ne 0) { throw 'Deliverable packaging failed.' }
  Write-Output "Release passed: $outputDir"
  exit 0
}

# Selection already runs the complete pre-render gate and writes its report.
# Do not repeat the same expensive checks immediately before selection.
& $runPython 'scripts/select_episode.py' --date $Date
if ($LASTEXITCODE -ne 0) { throw 'Episode selection failed.' }

& $tsc --noEmit
if ($LASTEXITCODE -ne 0) { throw 'TypeScript check failed.' }

New-Item -ItemType Directory -Force -Path $outputDir | Out-Null
if ($Preview) {
  $previewPath = Join-Path $outputDir "preview-$dateCompact.mp4"
  & $remotion render AIResourceBrief $previewPath "--frames=0-$($PreviewFrames - 1)" --codec h264 --audio-codec aac --crf 20 --pixel-format yuv420p --overwrite
  if ($LASTEXITCODE -ne 0) { throw 'Preview render failed.' }
  Write-Output "Preview rendered: $previewPath"
  exit 0
}

& (Join-Path $PSScriptRoot 'render_covers.ps1') -Date $Date
if ($LASTEXITCODE -ne 0) { throw 'Cover render failed.' }

$finalVideo = Join-Path $outputDir "final-ai-news-$dateCompact.mp4"
& $remotion render AIResourceBrief $finalVideo --codec h264 --audio-codec aac --crf 18 --pixel-format yuv420p --overwrite
if ($LASTEXITCODE -ne 0) { throw 'Final video render failed.' }

Write-Output "Rendered for internal visual QA: $finalVideo"
Write-Output "Review this MP4, update qa/visual_review.json with its hash, then continue immediately: scripts/render_episode.ps1 -Date $Date -Finalize"
