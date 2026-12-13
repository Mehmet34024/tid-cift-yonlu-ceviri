# TİD Çift Yönlü Çeviri: Türk İşaret Dili ↔ Türkçe (Prototip)

Türk İşaret Dili (TİD) işaretlerini kameradan tanıyıp Türkçe yazı ve sese çeviren, konuşulan ya da yazılan Türkçeyi de işaret videosuna çeviren **çift yönlü** bir web uygulamasının çalışır prototipi.

Fırat Üniversitesi YMÜ403 Yazılım Proje Yönetimi dersi kapsamında, TÜBİTAK 2209-A önerisi *"Yapay Zeka Destekli Çift Yönlü Türk İşaret Dili, Ses ve Metin Çeviri Uygulaması"* için iki haftada geliştirilmiştir.

| İşaret → Türkçe | Ses / Metin → İşaret |
|---|---|
| ![İşaret → Türkçe](docs/ekran/1_isaret_turkce.png) | ![Ses / Metin → İşaret](docs/ekran/2_ses_metin_isaret.png) |

> Ekran görüntülerindeki videolar, içlerindeki kişilerin gizliliği için bulanıklaştırılmıştır. Üzerlerindeki iskelet, uygulamanın kendi çizimidir.

## Öne çıkanlar

- **Görüntü bilgisayardan çıkmaz.** Kamera görüntüsü tarayıcıda MediaPipe ile eklem noktalarına çevrilir; sunucuya yalnızca sayılar gider.
- **İnternetsiz çalışır.** Nokta modeli, işaret modeli, konuşma tanıma (Whisper) ve Türkçe seslendirme yerel olarak çalışır.
- **Onaylı mod.** Model ilk 3 tahmini gösterir, kullanıcı doğrusunu seçer. Konuşma tanımada da tanınan metin düzeltilebilir. Yanlış çeviri kullanıcıya fark ettirilmeden gösterilmez.
- **Dürüst ölçüm.** Her sonuç **eğitimde görülmeyen kişilerle** ölçülmüştür; tutmayan hedefler aşağıda açıkça yazılıdır.

## Sözlük

12 ifade ve bir "işaret yok" sınıfı:

| Selamlaşma | Günlük cevap | Sağlık |
|---|---|---|
| merhaba · hoşça kal · teşekkür ederim · özür dilerim | evet · hayır · tamam · yardım | hasta · doktor · ilaç · geçmiş olsun |

## Mimari

```
Yön 1: Kamera ─► MediaPipe Holistic (tarayıcı) ─► eklem noktaları ─► FastAPI ─► GRU (13 sınıf) ─► ilk 3 tahmin
          ─► kullanıcı onayı ─► şablonla Türkçe cümle ─► Türkçe seslendirme (Web Speech, yerel ses)

Yön 2: Mikrofon ─► FastAPI ─► faster-whisper small (CPU int8, tr) ─► metin (kullanıcı düzeltebilir)
          ─► kök + kalıp eşleme ─► işaret videoları sırayla + aynı videodan iskelet animasyonu
```

| Katman | Teknoloji |
|---|---|
| Arayüz | Vite + sade JavaScript, `@mediapipe/tasks-vision` |
| Sunucu | Python 3.12, FastAPI, Uvicorn |
| İşaret modeli | PyTorch GRU: AUTSL'nin 226 sınıfıyla ön eğitim, ardından 13 sınıfa ince ayar |
| Konuşma tanıma | faster-whisper (Whisper small, CTranslate2, int8) |

## Sonuçlar

Ayrıntılı tablo: [`sonuclar/OLCUM_TABLOSU.md`](sonuclar/OLCUM_TABLOSU.md) · Yöntem anlatımı: [`HOCAYA_ANLATIM.md`](HOCAYA_ANLATIM.md)

| Öneri hedefi | Ölçülen | Durum |
|---|---|---|
| İşaret tanıma, ilk tahmin ≥ %85 | **%92,1** (AUTSL, eğitimde görülmeyen 6 kişi) · **%67,4** (YouTube verisi, eğitimde görülmeyen kişi) | AUTSL'de tutuyor, YouTube verisinde tutmuyor |
| İşaret tanıma, top-3 | %99,1 · %92,5 | |
| Yön 1 yanıt süresi < 3 sn | 123 ms | Tutuyor |
| Ses → metin < 4 sn | ~1,1 sn (gürültüde en çok 3,7 sn, sentetik test) | Tutuyor |
| Konuşma tanıma (mini WER) | Normal oda: %7,6, sözlük isabeti 51/52 · Ağır gürültü: %27,9, sözlük isabeti 8/13 | Ölçüldü |

**Sınırlar:**
- AUTSL stüdyoda çekilmiştir. Kendi topladığımız YouTube verisinde doğruluk %67'ye düşüyor; darboğaz model değil, ifade başına düşen kişi sayısı.
- WER tek konuşmacıyla ve 10 cümleyle ölçüldü.
- Sağır kullanıcılarla test yapılmadı; bu, gelecek çalışma.

## Kurulum ve çalıştırma (Windows)

Gerekenler: Python 3.12, Node.js 24, PowerShell.

```powershell
# 1) Python ortamı + arayüz derlemesi
powershell -ExecutionPolicy Bypass -File kur.ps1

# 2) Başlatma: http://127.0.0.1:8000 adresinde açılır
powershell -ExecutionPolicy Bypass -File baslat.ps1
```

Model ve veri dosyaları depoda **yoktur** (lisans ve boyut). `TID_VERI` ortam değişkeninin gösterdiği klasörde (varsayılan `C:\TID_proje`) şunlar beklenir:

| Dosya | Kaynak |
|---|---|
| `modeller/holistic_landmarker.task`, `modeller/hand_landmarker.task` | Google MediaPipe model dosyaları |
| `modeller/gru_tid.pt` | `kod/02_model/egit.py` ile eğitilir (AUTSL verisi gerekir) |
| `modeller/whisper-small/` | Hugging Face `Systran/faster-whisper-small` |

İsteğe bağlı "proje sahibi test bölümü" için `.env.example` dosyasını `.env` olarak kopyalayın ve şifre özetini `kod/03_uygulama/sunucu/sifre.py` ile üretin.

## Klasör yapısı

```
kod/
  01_veri_hazirlama/   video → OCR ile etiket → MediaPipe öznitelik çıkarma (YouTube + AUTSL)
  02_model/            veri seti, GRU/LSTM eğitimi, AUTSL ön eğitimi, A/B/C test protokolleri
  03_uygulama/         sunucu/ (FastAPI: tahmin, ses, eşleme) · arayuz/ (Vite + MediaPipe Tasks)
  04_degerlendirme/    mini WER + gürültü (SNR) ölçümü, Whisper ayar karşılaştırması
sonuclar/              ölçüm tabloları, karışıklık matrisleri, ham sonuç JSON'ları
docs/ekran/            ekran görüntüleri
HOCAYA_ANLATIM.md      yöntemin adım adım anlatımı ve olası sorular
```

## Veri, lisans ve etik

- **Kod:** MIT lisansı ([LICENSE](LICENSE)).
- **AUTSL** (Ankara Üniversitesi, 43 işaretçi, 226 işaret) yalnızca akademik amaçla kullanıldı; veri ve bu veriyle eğitilen model ağırlıkları paylaşılmaz.
- **YouTube TİD eğitim videoları** yalnızca ders amaçlı, kapalı prototipte kullanıldı. Videolar, bunlardan çıkarılan noktalar ve kişi/segment listeleri paylaşılmaz. Ürünleşme için içerik sahiplerinden izin ya da etik kurul onaylı kendi çekimlerimiz gerekir.
- Uygulama görüntü ve ses **saklamaz**. İsteğe bağlı kayıt özelliği yalnızca eklem noktası sayılarını, yalnızca proje sahibinin açık onayıyla tutar.

## Gelecek çalışma

50 ifadeye genişleme · ifade başına daha çok kişiden veri (TurkSign446, BosphorusSign22k) · sağır kullanıcılarla test · onaysız (anlık) mod · mobil uygulama · avatar ile işaret üretimi.
