$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$env:PYTHONUTF8 = '1'
$python = $env:V5_PYTHON
if (-not $python) {
    $python = Join-Path $env:USERPROFILE '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
    if (-not (Test-Path -LiteralPath $python)) {
        $python = (Get-Command python.exe).Source
    }
}
Push-Location -LiteralPath $PSScriptRoot
try {
    if ($args[0] -eq 'install') {
        & $python -m pip install --only-binary=:all: --target ../tools/video-v5-runtime -r requirements.txt
    } elseif ($args[0] -eq 'test') {
        & $python -B -m unittest discover -s tests
    } else {
        & $python -B make.py @args
    }
    $code = $LASTEXITCODE
} finally { Pop-Location }
exit $code
