# Tek komutla başlatma: sunucu + derlenmiş arayüz tek portta (internetsiz). Proje kökünden: powershell -ExecutionPolicy Bypass -File baslat.ps1
param([int]$Port = 8000)
$ErrorActionPreference = "Stop"
$veri = if ($env:TID_VERI) { $env:TID_VERI } else { "C:\TID_proje" }
if (-not (Test-Path "$PSScriptRoot\kod\03_uygulama\arayuz\dist\index.html")) { throw "Arayüz derlenmemiş: önce .\kur.ps1" }
# Tarayıcı, sunucu /api/bilgi'ye cevap verince açılır (model yüklenmeden açılırsa ERR_CONNECTION_REFUSED veriyordu). En çok 60 sn bekler.
if (-not $env:TID_TARAYICI_ACMA) {
  $url = "http://127.0.0.1:$Port"
  Start-Process powershell -WindowStyle Hidden -ArgumentList "-NoProfile", "-Command",
    "for(`$i=0;`$i -lt 120;`$i++){ try { Invoke-WebRequest -UseBasicParsing '$url/api/bilgi' -TimeoutSec 1 | Out-Null; Start-Process '$url/'; break } catch { Start-Sleep -Milliseconds 500 } }"
}
& "$veri\venv\Scripts\python.exe" -m uvicorn ana:app --app-dir "$PSScriptRoot\kod\03_uygulama\sunucu" --host 127.0.0.1 --port $Port
