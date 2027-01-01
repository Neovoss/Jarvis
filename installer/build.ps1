# dist\JarvisKurulum.exe dosyasını üretir.
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$python = Join-Path $root '.venv\Scripts\python.exe'
Set-Location $root

& $python -m pip install --quiet --disable-pip-version-check -r requirements.txt pyinstaller
if ($LASTEXITCODE) { throw 'Paketler kurulamadi.' }

# Ses tanima modeli kurulumla gelsin, ilk konusmada indirme beklenmesin.
if (-not (Test-Path 'models\small\model.bin')) {
    & $python -c "from faster_whisper.utils import download_model; download_model('small', output_dir='models/small')"
    if ($LASTEXITCODE) { throw 'Ses tanima modeli indirilemedi.' }
}

& $python -m PyInstaller --noconfirm --log-level WARN installer\jarvis.spec
if ($LASTEXITCODE) { throw 'Paketleme basarisiz.' }

$iscc = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe" |
    Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw 'Inno Setup 6 bulunamadi: winget install JRSoftware.InnoSetup' }
& $iscc /Qp installer\jarvis.iss
if ($LASTEXITCODE) { throw 'Kurulum dosyasi uretilemedi.' }
Get-Item dist\JarvisKurulum.exe
