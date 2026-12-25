param(
  [Parameter(Mandatory = $true)]
  [ValidatePattern('^\d{4}-\d{2}-\d{2}(-\d+)?$')]
  [string]$Date,
  [string[]]$ChunkId,
  [switch]$Force,
  [string]$Voice
)

$ErrorActionPreference = 'Stop'
if ($Voice -and $ChunkId) { throw 'Voice selection applies to the whole narration. Run without -ChunkId.' }
# voice_profiles.py emits UTF-8 JSON; without this PowerShell decodes native-command
# stdout with the console OEM codepage and ConvertFrom-Json chokes on CJK bytes.
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }
$projectRoot = Split-Path -Parent $PSScriptRoot
$episodeDir = Join-Path $projectRoot $Date
$numbaCache = Join-Path $projectRoot '.cache\\numba'
New-Item -ItemType Directory -Force -Path $numbaCache | Out-Null
$env:NUMBA_CACHE_DIR = $numbaCache
$runtime = Get-Content -LiteralPath (Join-Path $projectRoot 'runtime.paths.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$pythonCommand = if ($env:AI_PYTHON) { $env:AI_PYTHON } else { $runtime.workflowPython }
if (-not (Test-Path -LiteralPath $pythonCommand)) { throw "Workflow Python not found: $pythonCommand" }
& $pythonCommand -X utf8 (Join-Path $PSScriptRoot 'review_narration.py') --date $Date
if ($LASTEXITCODE -ne 0) { throw 'Narration gate failed.' }
$generationMode = @('--date', $Date)
if ($Voice) { $generationMode += @('--voice', $Voice) }
foreach ($id in $ChunkId) { $generationMode += @('--chunk-id', $id) }
if ($Force) { $generationMode += '--force' }
& $pythonCommand -X utf8 -u (Join-Path $PSScriptRoot 'routed_audio.py') @generationMode
if ($LASTEXITCODE -ne 0) { throw 'Narration generation did not complete; inspect the backend and section logs.' }

# Both first generation and recovery use the same logged downstream pipeline.
& $pythonCommand -X utf8 (Join-Path $PSScriptRoot 'voiceover_pipeline.py') --date $Date
if ($LASTEXITCODE -ne 0) {
  throw "Audio downstream incomplete. Read $episodeDir\qa\audio_pipeline.json and its stage log, then resume with scripts/voiceover_downstream.ps1 -Date $Date. Do not regenerate all TTS."
}
