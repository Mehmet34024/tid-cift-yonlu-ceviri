# Tek komutla kurulum: Python ortamı + arayüz derlemesi. Proje kökünden: powershell -ExecutionPolicy Bypass -File kur.ps1
$ErrorActionPreference = "Stop"
$veri = if ($env:TID_VERI) { $env:TID_VERI } else { "C:\TID_proje" }
$venv = Join-Path $veri "venv"
if (-not (Test-Path "$venv\Scripts\python.exe")) { python -m venv $venv }
& "$venv\Scripts\python.exe" -m pip install -r "$PSScriptRoot\kod\03_uygulama\requirements.txt"
if ($LASTEXITCODE) { throw "pip kurulumu başarısız" }
Push-Location "$PSScriptRoot\kod\03_uygulama\arayuz"
try { npm ci; if ($LASTEXITCODE) { throw "npm ci başarısız" }; npm run build; if ($LASTEXITCODE) { throw "derleme başarısız" } } finally { Pop-Location }
foreach ($m in "holistic_landmarker.task", "hand_landmarker.task", "gru_tid.pt") {
  if (-not (Test-Path (Join-Path $veri "modeller\$m"))) { Write-Warning "Eksik model dosyası: $veri\modeller\$m" }
}
Write-Host "Kurulum tamam. Başlatmak için: .\baslat.ps1"
