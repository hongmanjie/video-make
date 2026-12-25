$ErrorActionPreference='Stop'
$V4Root=Split-Path -Parent $PSScriptRoot
$V4Runtime=Get-Content -LiteralPath (Join-Path $V4Root 'runtime.paths.json') -Raw | ConvertFrom-Json
$V4Cache=Join-Path $V4Root '.cache'
$V4PreviewUrl='http://localhost:3044/FirstLessonPreview'
New-Item -ItemType Directory -Path $V4Cache -Force | Out-Null
$V4Listening=Get-NetTCPConnection -LocalPort 3044 -State Listen -ErrorAction SilentlyContinue
if ($V4Listening) {
    $V4Process=Get-CimInstance Win32_Process -Filter ('ProcessId='+$V4Listening[0].OwningProcess)
    if ($V4Process.CommandLine -notmatch 'remotion' -or $V4Process.CommandLine -notmatch 'video-v4') {
        throw 'Port 3044 is occupied by a different service; no process was stopped.'
    }
    Write-Output "Preview already running: $V4PreviewUrl"
    exit 0
}
$V4Cli=Join-Path $V4Root 'node_modules/@remotion/cli/remotion-cli.js'
$V4Entry=Join-Path $V4Root 'src/index.ts'
$V4Server=Start-Process -FilePath $V4Runtime.nodeExecutable -ArgumentList @($V4Cli,'studio',$V4Entry,'--no-open','--port','3044') -WorkingDirectory $V4Root -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $V4Cache 'studio.log') -RedirectStandardError (Join-Path $V4Cache 'studio-error.log')
Set-Content -LiteralPath (Join-Path $V4Cache 'studio.pid') -Value $V4Server.Id
for($V4Attempt=0;$V4Attempt -lt 25;$V4Attempt++) {
    Start-Sleep -Milliseconds 200
    if($V4Server.HasExited){throw 'Preview exited; inspect .cache/studio-error.log'}
    try {
        $V4Response=Invoke-WebRequest -Uri $V4PreviewUrl -UseBasicParsing -TimeoutSec 2
        if($V4Response.StatusCode -eq 200){Write-Output "Preview ready: $V4PreviewUrl";exit 0}
    } catch {}
}
Write-Output "Server started; bundle may still be building. Open $V4PreviewUrl"

