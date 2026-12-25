[CmdletBinding()]
param(
  [string]$ProjectRoot,
  [switch]$Apply,
  [string]$ReportPath
)

if (-not $ProjectRoot) { $ProjectRoot = Split-Path -Parent $PSScriptRoot }
$workspace = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$cleaner = Join-Path $workspace 'tools/maintenance/clean_production_cache.ps1'
& $cleaner -ProjectRoot $ProjectRoot -Apply:$Apply -ReportPath $ReportPath
