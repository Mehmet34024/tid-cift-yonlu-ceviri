# Tek komutla kurulum: Python ortamı + arayüz derlemesi. Proje kökünden: powershell -ExecutionPolicy Bypass -File kur.ps1
$ErrorActionPreference = "Stop"
$veri = if ($env:TID_VERI) { $env:TID_VERI } else { "C:\TID_proje" }
$venv = Join-Path $veri "venv"
if (-not (Test-Path "$venv\Scripts\python.exe")) { python -m venv $venv }
& "$venv\Scripts\python.exe" -m pip install -r "$PSScriptRoot\kod\03_uygulama\requirements.txt"
if ($LASTEXITCODE) { throw "pip kurulumu başarısız" }
Push-Location "$PSScriptRoot\kod\03_uygulama\arayuz"
try { npm ci; if ($LASTEXITCODE) { throw "npm ci başarısız" }; npm run build; if ($LASTEXITCODE) { throw "derleme başarısız" } } finally { Pop-Location }
foreach ($m in "holistic_landmarker.task", "hand_landmarker.task") {
  if (-not (Test-Path (Join-Path $veri "modeller\$m"))) { Write-Warning "Eksik model dosyası: $veri\modeller\$m" }
}
# İşaret modeli: 10 modelin ortak kararı (modeller\gru_tid_topluluk\*.pt) ya da tek model (modeller\gru_tid.pt); biri yeter
$topluluk = @(Get-ChildItem (Join-Path $veri "modeller\gru_tid_topluluk") -Filter *.pt -ErrorAction SilentlyContinue)
if (-not $topluluk.Count -and -not (Test-Path (Join-Path $veri "modeller\gru_tid.pt"))) {
  Write-Warning "Eksik işaret modeli: $veri\modeller\gru_tid_topluluk\*.pt ya da $veri\modeller\gru_tid.pt"
}
Write-Host "Kurulum tamam. Başlatmak için: .\baslat.ps1"
