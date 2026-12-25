param(
  [Parameter(Position = 0, ValueFromRemainingArguments = $true)]
  [string[]]$PnpmArguments
)

$ErrorActionPreference = 'Stop'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }
$projectRoot = Split-Path -Parent $PSScriptRoot
$runtime = Get-Content -LiteralPath (Join-Path $projectRoot 'runtime.paths.json') -Raw -Encoding UTF8 | ConvertFrom-Json

if (-not (Test-Path -LiteralPath $runtime.nodeExecutable)) {
  throw "Bundled Node.js is unavailable: $($runtime.nodeExecutable)"
}
if (-not (Test-Path -LiteralPath $runtime.pnpmModule)) {
  throw "Bundled pnpm module is unavailable: $($runtime.pnpmModule)"
}

$nodeBin = Split-Path -Parent $runtime.nodeExecutable
$savedPath = $env:Path
Push-Location $projectRoot
try {
  $env:Path = "$nodeBin;$savedPath"
  & $runtime.nodeExecutable $runtime.pnpmModule @PnpmArguments
  $resultCode = $LASTEXITCODE
} finally {
  $env:Path = $savedPath
  Pop-Location
}
exit $resultCode
