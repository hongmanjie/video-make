param(
  [Parameter(Mandatory = $true)]
  [ValidatePattern('^\d{4}-\d{2}-\d{2}$')]
  [string]$Date
)

$projectRoot = Split-Path -Parent $PSScriptRoot
$remotion = Join-Path $projectRoot 'node_modules\.bin\remotion.CMD'
$outputDir = Join-Path $projectRoot "$Date\output"
$dateCompact = $Date.Replace('-', '')

# render_episode has already selected/gated this episode. Do not repeat that
# work, but never silently render the previous episode under today's filename.
$selectedDate = (Get-Content -LiteralPath (Join-Path $projectRoot 'episode.config.json') -Raw | ConvertFrom-Json).activeDate
if ($selectedDate -ne $Date -or ($env:AI_EPISODE_DATE -and $env:AI_EPISODE_DATE -ne $Date)) {
  throw "Cover episode is not selected: $Date. Use scripts/render_episode.ps1 -Date $Date to select and validate it once."
}
$coverImport = Get-Content -LiteralPath (Join-Path $projectRoot 'src\cover-data.ts') -Raw
if ($coverImport -notmatch [regex]::Escape("../$Date/public/cover-data.json")) {
  throw "Cover import does not match $Date; select the correct episode before rendering covers."
}

if (-not (Test-Path -LiteralPath $remotion)) {
  throw "Remotion CLI not found: $remotion"
}
New-Item -ItemType Directory -Force -Path $outputDir | Out-Null

$nodeBin = [Environment]::GetEnvironmentVariable("AI_NODE_BIN")
if ($nodeBin) {
  $env:Path = "{0};{1}" -f $nodeBin, [Environment]::GetEnvironmentVariable("Path")
}

$runtime = Get-Content -LiteralPath (Join-Path $projectRoot 'runtime.paths.json') -Raw | ConvertFrom-Json
$coverData = Get-Content -LiteralPath (Join-Path $projectRoot "$Date/public/cover-data.json") -Raw | ConvertFrom-Json
$artifacts = @(
  @{kind='landscape';output=(Join-Path $outputDir "cover-landscape-$dateCompact.png")},
  @{kind='portrait';output=(Join-Path $outputDir "cover-portrait-$dateCompact.png")}
)
if ($coverData.deliveryProfile -eq 'bilibili-dual-v1') {
  $artifacts = @(@{kind='bilibili43';output=(Join-Path $outputDir "cover-bilibili-4x3-$dateCompact.png")}) + $artifacts
}
$qaDir = Join-Path $projectRoot "$Date/qa"
New-Item -ItemType Directory -Force -Path $qaDir | Out-Null
$jobPath = Join-Path $qaDir 'cover-render-job.json'
$job = @{jobId=[guid]::NewGuid().ToString('N');date=$Date;publicDir=(Join-Path $projectRoot "$Date/public");bundleDir=(Join-Path $projectRoot "$Date/build");artifacts=$artifacts;receipt=(Join-Path $qaDir 'cover-render-batch.json')}
[IO.File]::WriteAllText($jobPath, ($job | ConvertTo-Json -Depth 8), [Text.UTF8Encoding]::new($false))
Push-Location -LiteralPath $projectRoot
try {
  & $runtime.nodeExecutable (Join-Path $PSScriptRoot 'render_cover_batch.cjs') $jobPath
  if ($LASTEXITCODE -ne 0) { throw 'Cover batch render failed.' }
  & $runtime.workflowPython -X utf8 (Join-Path $PSScriptRoot 'check_cover_outputs.py') --date $Date
  if ($LASTEXITCODE -ne 0) { throw 'Actual cover PNG dimensions failed.' }
} finally { Pop-Location }
Write-Output "Rendered native Bilibili 4:3, 16:9 and portrait covers for $Date (legacy episodes retain their declared outputs)."
