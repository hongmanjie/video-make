[CmdletBinding()]
param(
  [string]$ProjectRoot = (Split-Path -Parent $PSScriptRoot),
  [switch]$Apply,
  [string]$ReportPath
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath $ProjectRoot).Path.TrimEnd('\')
$allowedRoots = @('D:\CodexProject\video','D:\CodexProject\video-v2','D:\CodexProject\video-v3','D:\CodexProject\video-v4')
if ($allowedRoots -notcontains $root) { throw "Only the four explicitly named production projects are supported: $root" }
$isLearningProject = (Split-Path -Leaf $root) -eq 'video-v4'
$previewRoot = if ($isLearningProject) { Join-Path $root 'archive\project-previews' } else { $root }
$previewQa = Join-Path $previewRoot 'qa'
if (-not (Test-Path -LiteralPath (Join-Path $root 'package.json') -PathType Leaf)) { throw 'Missing necessary project configuration; repair it before any cleanup.' }
if ($Apply) {
  $renderers = @(Get-CimInstance Win32_Process -Filter "Name='node.exe'" | Where-Object {
    $commandLine = $_.CommandLine
    if ($commandLine -notmatch 'scripts[/\\](?:render[^\s]*|inspect-episode)\.cjs') { return $false }
    # Relative or unrecognized paths are ambiguous. An absolute launcher in another
    # known project can be excluded only when its command never refers to this project.
    $launcher = [regex]::Match($commandLine, '(?i)(?:^|\s)(?:"(?<file>[a-z]:[/\\][^"]*[/\\]scripts[/\\](?:render[^"\/\\]*|inspect-episode)\.cjs)"|(?<file>[a-z]:[/\\]\S*[/\\]scripts[/\\](?:render[^"\s\/\\]*|inspect-episode)\.cjs))(?=\s|$)')
    if (-not $launcher.Success) { return $true }
    if ($commandLine.Replace('/', '\').IndexOf($root, [StringComparison]::OrdinalIgnoreCase) -ge 0) { return $true }
    $scriptPath = [IO.Path]::GetFullPath($launcher.Groups['file'].Value)
    $otherProject = $allowedRoots | Where-Object { $_ -ne $root -and $scriptPath.StartsWith($_ + '\scripts\', [StringComparison]::OrdinalIgnoreCase) }
    return -not $otherProject
  })
  if ($renderers.Count -gt 0) { throw 'A production render/inspection process is still running; finish it before cleaning rebuildable bundles.' }
}
if (-not $ReportPath) {
  $reportFolder = if ($isLearningProject) { 'archive\maintenance' } else { 'output' }
  $ReportPath = Join-Path (Join-Path $root $reportFolder) ('cache-cleanup-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.json')
}

$episodeBase = Join-Path $root 'episodes'
$episodeDirs = if ($isLearningProject -and (Test-Path -LiteralPath $episodeBase -PathType Container)) {
  @(Get-ChildItem -LiteralPath $episodeBase -Directory -Force | Where-Object { $_.Name -match '^\d{3}-[a-z0-9]+(?:-[a-z0-9]+)*$' })
} else {
  @(Get-ChildItem -LiteralPath $root -Directory -Force | Where-Object { $_.Name -match '^\d{4}-\d{2}-\d{2}(-\d+)?$' -or $_.Name -eq 'template' })
}

function Assert-Contained([string]$path) {
  $absolute = [IO.Path]::GetFullPath($path)
  if (-not $absolute.StartsWith($root + '\',[StringComparison]::OrdinalIgnoreCase)) { throw "Target leaves project: $absolute" }
  $item = Get-Item -LiteralPath $absolute -Force
  while ($item.FullName -ne $root) {
    if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw "Refusing linked target or ancestor: $absolute" }
    $item = $item.Parent
    if (-not $item) { $item = Get-Item -LiteralPath (Split-Path -Parent $absolute) -Force }
  }
  return $absolute
}

$activeProfiles = @()
try {
  foreach ($process in (Get-CimInstance Win32_Process -Filter "Name='chrome.exe' OR Name='msedge.exe'")) {
    if ($process.CommandLine -match '--user-data-dir(?:=|\s+)(?:"([^"]+)"|([^\s]+))') {
      $value = if ($Matches[1]) { $Matches[1] } else { $Matches[2] }
      $activeProfiles += [IO.Path]::GetFullPath($value.Trim('"')).TrimEnd('\')
    }
  }
} catch { throw 'Cannot inspect running browser profiles; defer cleanup to preserve active sessions.' }

$candidates = New-Object System.Collections.Generic.List[object]
$seen = @{}
function Add-Candidate([string]$path,[string]$reason) {
  if (-not (Test-Path -LiteralPath $path)) { return }
  $full = Assert-Contained $path
  if ($seen.ContainsKey($full)) { return }
  foreach ($active in $activeProfiles) {
    if ($full.Equals($active,[StringComparison]::OrdinalIgnoreCase) -or $full.StartsWith($active + '\',[StringComparison]::OrdinalIgnoreCase)) { return }
  }
  $entry = Get-Item -LiteralPath $full -Force
  $items = if ($entry.PSIsContainer) { @(Get-ChildItem -LiteralPath $full -Recurse -Force -ErrorAction Stop) } else { @($entry) }
  if ($items | Where-Object { ($_.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0 }) { throw "Refusing a tree containing links: $full" }
  $bytes = ($items | Where-Object { -not $_.PSIsContainer } | Measure-Object Length -Sum).Sum
  if (-not $bytes) { $bytes = 0 }
  $seen[$full] = $true
  $candidates.Add([pscustomobject]@{ path=$full; reason=$reason; bytes=[long]$bytes; files=@($items | Where-Object { -not $_.PSIsContainer }).Count })
}

foreach ($relative in @('node_modules\.cache\webpack','.cache\bundle','.cache\numba','scripts\__pycache__')) {
  Add-Candidate (Join-Path $root $relative) 'Rebuildable compiler/bundler or Python bytecode cache; dependencies and models are retained.'
}
foreach ($episode in $episodeDirs) {
  Add-Candidate (Join-Path $episode.FullName 'script\__pycache__') 'Rebuildable episode Python bytecode only; script sources retained.'
}

# Only actual browser disk caches, never Cookies, Local State, Preferences,
# credentials, browser sessions, source downloads or captured media.
$temporary = Join-Path $root 'tmp'
$diskCacheNames = @('Cache','Code Cache','GPUCache','ShaderCache','GrShaderCache','DawnCache','DawnGraphiteCache','DawnWebGPUCache')
if (Test-Path -LiteralPath $temporary -PathType Container) {
  $dirs = @(Get-ChildItem -LiteralPath $temporary -Recurse -Force -Directory -ErrorAction Stop | Where-Object { $diskCacheNames -contains $_.Name })
  foreach ($dir in $dirs) {
    $parent = $dir.Parent
    $isProfile = $false
    while ($parent -and $parent.FullName.StartsWith($temporary + '\',[StringComparison]::OrdinalIgnoreCase)) {
      if (Test-Path -LiteralPath (Join-Path $parent.FullName 'Local State') -PathType Leaf) { $isProfile = $true; break }
      $parent = $parent.Parent
    }
    if ($isProfile) { Add-Candidate $dir.FullName 'Inactive project browser disk cache only; login/session and captured sources retained.' }
  }
}


# Browser component/model downloads in inactive project profiles are rebuildable;
# never remove Cookies, Login Data, Local State, Preferences or session storage.
$profileBases = @((Join-Path $root 'tmp'), $previewQa)
foreach ($episode in $episodeDirs) {
  $profileBases += Join-Path $episode.FullName 'input'
  $profileBases += Join-Path $episode.FullName 'qa'
}
$componentCacheNames = @('component_crx_cache','extensions_crx_cache','GPUPersistentCache','EdgeLanguageDetectionModel','EdgeOptimizationGuideModelsManifest','OptimizationGuidePredictionModels','OnDeviceHeadSuggestModel','ProvenanceDataTensors')
foreach ($base in $profileBases) {
  if (-not (Test-Path -LiteralPath $base -PathType Container)) { continue }
  foreach ($state in (Get-ChildItem -LiteralPath $base -Filter 'Local State' -File -Recurse -Force -ErrorAction Stop)) {
    $profileRoot = $state.Directory.FullName
    foreach ($name in $componentCacheNames) {
      Add-Candidate (Join-Path $profileRoot $name) 'Rebuildable component/model download cache in an inactive project browser profile; login/session files retained.'
    }
    foreach ($name in $diskCacheNames) {
      Add-Candidate (Join-Path (Join-Path $profileRoot 'Default') $name) 'Inactive project browser disk cache; login/session and original sources retained.'
    }
  }
}

# Historical QA bundles are only removable when structurally recognizable as
# generated webpack output. Their QA frames, receipts and final MP4 stay put.
$output = Join-Path $previewRoot 'output'
if (Test-Path -LiteralPath $output -PathType Container) {
  foreach ($dir in (Get-ChildItem -LiteralPath $output -Recurse -Force -Directory -ErrorAction Stop | Where-Object { $_.Name -match '^(bundle(?:-.+)?|build(?:-\d{4}-\d{2}-\d{2})?)$' })) {
    if ((Test-Path -LiteralPath (Join-Path $dir.FullName 'index.html') -PathType Leaf) -and (Test-Path -LiteralPath (Join-Path $dir.FullName 'bundle.js') -PathType Leaf)) {
      Add-Candidate $dir.FullName 'Generated historical webpack bundle; source code, production assets and review outputs retained.'
    }
  }
}


# Review bundles contain generated copies of source assets. Only recognizable
# Remotion HTML + JS output inside compiler/QA locations may be rebuilt/removed.
# QA frames, receipts, approval records and original input/public media survive.
$bundleBases = @((Join-Path $root '.cache'), $previewQa)
foreach ($episode in $episodeDirs) {
  $bundleBases += Join-Path $episode.FullName 'qa'
}
foreach ($base in $bundleBases) {
  if (-not (Test-Path -LiteralPath $base -PathType Container)) { continue }
  foreach ($dir in (Get-ChildItem -LiteralPath $base -Directory -Recurse -Force -ErrorAction Stop)) {
    $htmlFile = Join-Path $dir.FullName 'index.html'
    $jsFile = Join-Path $dir.FullName 'bundle.js'
    if ((Test-Path -LiteralPath $htmlFile -PathType Leaf) -and (Test-Path -LiteralPath $jsFile -PathType Leaf)) {
      $html = [IO.File]::ReadAllText($htmlFile)
      if ($html -match 'remotion' -and $html -match 'bundle\.js') {
        Add-Candidate $dir.FullName 'Rebuildable Remotion review bundle; original assets, QA frames/receipts and delivered videos retained.'
      }
    }
  }
}

# Known root-only probes contain no production inputs.
foreach ($name in @('_tmp_probe.txt','_probe.txt','_probe2.txt','_grid_news2.png','_huawei_logo_check.png','_huawei_logo_check2.png','_hw_edge.png','$null','_probe_create.txt','_probe_dim.py','_probe_dim.txt','_probe_heya.txt','_probe_img.txt','_probe_intake.txt','_probe_pack.py','_probe_pack.txt','_probe_scan.py','_probe_scan.txt','_p_dbs.txt','_p_export.txt','_p_intake.txt','_p_rev.txt','_p_topic.txt')) {
  Add-Candidate (Join-Path $root $name) 'Root diagnostic probe; production source and episode files retained.'
}

# De-duplicate nested candidates before measuring/deleting anything.
$selected = @()
foreach ($candidate in ($candidates | Sort-Object { $_.path.Length })) {
  if (-not ($selected | Where-Object { $candidate.path.StartsWith($_.path + '\',[StringComparison]::OrdinalIgnoreCase) })) { $selected += $candidate }
}
$report = [ordered]@{ projectRoot=$root; mode=$(if($Apply){'apply'}else{'dry-run'}); createdAt=(Get-Date).ToString('o'); protected='Dependencies, models, login/session state, original media, narration, alignment, approval/QA receipts and finished outputs'; candidates=$selected; plannedBytes=[long](($selected | Measure-Object bytes -Sum).Sum); removedBytes=0; removed=@(); skipped=@() }
$reportParent = Split-Path -Parent ([IO.Path]::GetFullPath($ReportPath))
New-Item -ItemType Directory -Path $reportParent -Force | Out-Null
$report | ConvertTo-Json -Depth 7 | Set-Content -LiteralPath $ReportPath -Encoding UTF8
if ($Apply) {
  foreach ($candidate in $selected) {
    # Re-resolve every exact absolute target immediately before native removal.
    $target = Assert-Contained $candidate.path
    try {
      Remove-Item -LiteralPath $target -Recurse -Force -ErrorAction Stop
      $report.removedBytes += $candidate.bytes
      $report.removed += $candidate.path
    } catch { $report.skipped += [pscustomobject]@{path=$target;reason=$_.Exception.Message} }
  }
  $report | ConvertTo-Json -Depth 7 | Set-Content -LiteralPath $ReportPath -Encoding UTF8
}
[pscustomobject]@{projectRoot=$root;mode=$report.mode;targets=$selected.Count;plannedBytes=$report.plannedBytes;removedBytes=$report.removedBytes;skipped=$report.skipped.Count;report=[IO.Path]::GetFullPath($ReportPath)} | ConvertTo-Json -Compress
