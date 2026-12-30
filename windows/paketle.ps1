# Nobet Planlayici'yi Windows kurulum dosyasi (.exe) olarak paketler.
# Kullanim (depo kokunde, Windows'ta):  powershell -File windows\paketle.ps1
# Gerekenler: Python 3.12+ ve Inno Setup 6. Cikti: dist\NobetPlanlayici-Kurulum.exe
# Not: Windows PowerShell 5 icin bu dosya bilerek yalniz ASCII karakter icerir.
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

function Calistir($komut, [string[]]$argumanlar) {
    & $komut @argumanlar
    if ($LASTEXITCODE -ne 0) { throw "$komut hata verdi (kod $LASTEXITCODE)" }
}

$ad = "Nobet Planlayici"
$surum = (& python -c "import nobet; print(nobet.SURUM)").Trim()
if (-not $surum) { throw "Surum okunamadi" }

Calistir python @("-m", "pip", "install", "-q", "pyinstaller")
foreach ($yol in "build", "dist") { if (Test-Path $yol) { Remove-Item -Recurse -Force $yol } }

Calistir python @("-m", "PyInstaller", "--noconfirm", "--windowed", "--name", $ad,
    "--collect-all", "ortools", "--collect-submodules", "keyring",
    "--collect-submodules", "win32ctypes", "--exclude-module", "tkinter", "uygulama.py")

$iscc = Get-Command iscc -ErrorAction SilentlyContinue
$iscc = if ($iscc) { $iscc.Source } else { "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" }
Calistir $iscc @("/Qp", "/DSurum=$surum", "windows\kurulum.iss")
Write-Host "Hazir: dist\NobetPlanlayici-Kurulum.exe ($surum)"
