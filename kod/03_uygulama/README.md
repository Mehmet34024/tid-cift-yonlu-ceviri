# Yön 1: TİD işareti → Türkçe metin ve ses (onaylı mod)

## Kurulum ve başlatma (proje kökünden, PowerShell)
```powershell
powershell -ExecutionPolicy Bypass -File kur.ps1
```
```powershell
powershell -ExecutionPolicy Bypass -File baslat.ps1
```
`kur.ps1`: `C:\TID_proje\venv` ortamını kurar (`requirements.txt`), arayüzü `npm ci` ve `npm run build` ile derler.
`baslat.ps1`: http://127.0.0.1:8000 adresinde tek bir FastAPI süreci açar; arayüz, API ve MediaPipe model dosyaları aynı porttan sunulur.
Gereken model dosyaları: `C:\TID_proje\modeller\{holistic_landmarker.task, hand_landmarker.task}` ve tanıma modeli: `gru_tid_topluluk\*.pt` (varsa 10 modelin ortak kararı; yoksa tek model `gru_tid.pt`; `TID_MODEL` ortam değişkeniyle seçilebilir). Demo internetsiz çalışır: WASM paketin içinden gelir, Türkçe ses Windows'un yerel "Microsoft Tolga" sesidir. Ses → metin için `C:\TID_proje\modeller\whisper-small\` (Systran/faster-whisper-small, 486 MB; yoksa `/api/ses` 503 döner, gerisi çalışır).
Tarayıcı olarak Chrome kullanın (kamera izni gerekir).

## Akış
Kamera → MediaPipe Holistic (+ yedek el modeli), 12,5 fps ızgara (tarayıcı) → **yalnızca ham eklem noktaları** → `POST /api/tahmin` → eğitimdeki öznitelik hattı (`ozellik_cikar_v2.vektor_ham`), pencere seçimi (`veri_seti`) ve GRU → top-3 → kullanıcı onayı → şablonlu cümle → metinden sese.

| Dosya | İş |
|---|---|
| `sunucu/ana.py` | FastAPI uçları: bilgi, tahmin, tutarlılık testi; `dist/` ve `/modeller/*.task` sunumu |
| `sunucu/ses.py` | Ses → metin: faster-whisper small, CPU int8, `language=tr`, VAD; ses yalnızca bellekte işlenir (`POST /api/ses`) |
| `sunucu/cikarim.py` | Izgara, öznitelik, pencere seçimi, model (tek kaynak: `kod/01_veri_hazirlama/ozellik_cikar_v2.py`, `kod/02_model/veri_seti.py`) |
| `arayuz/src/noktalar.js` | Tarayıcıda nokta çıkarma; Python hattıyla aynı modeller ve ızgara kuralı |
| `arayuz/src/main.js` | Onaylı mod arayüzü (Başlat/Bitir veya boşluk tuşu, en fazla 8 sn) |
| `arayuz/src/sablon.js` | Türkçe adlar ve cümle şablonları (8 çok kelimeli şablon + tek ifadeler) |
| `arayuz/tutarlilik.html` | Risk 4 testi: aynı klip Python ve tarayıcı hattından geçirilir → `sonuclar/tutarlilik_testi.json` |

## Seçenekler (adres çubuğu)
- `/?video=<klip>`: kamera yerine test klibi (kamerasız test / yedek demo). Klipler `/api/test/klipler` listesinde.
- `?delegate=GPU`: MediaPipe'ı GPU'da çalıştırır. Bu makinede CPU daha hızlı ölçüldü (93 ms ve 124 ms/kare).
- `/tutarlilik.html?klip=doktor`: tek klip testi.

Geliştirme: `cd arayuz; npm run dev` (5173) komutu `/api` ve `/modeller` isteklerini 8000'deki sunucuya yönlendirir.
