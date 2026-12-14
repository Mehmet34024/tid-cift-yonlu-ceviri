# İşmar · elin lisanı: Türk İşaret Dili ↔ Türkçe Çift Yönlü Çeviri (Prototip)

*İşmar*: eski Türkçede el, kaş ya da göz hareketiyle yapılan işaret.

Türk İşaret Dili (TİD) işaretlerini kameradan tanıyıp Türkçe yazı ve sese çeviren, konuşulan ya da yazılan Türkçeyi de işaret videosuna çeviren **çift yönlü** bir web uygulamasının çalışır prototipi.

Fırat Üniversitesi YMÜ403 Yazılım Proje Yönetimi dersi kapsamında, TÜBİTAK 2209-A önerisi *"Yapay Zeka Destekli Çift Yönlü Türk İşaret Dili, Ses ve Metin Çeviri Uygulaması"* için iki haftada geliştirilmiştir.

| İşaret → Türkçe | Ses / Metin → İşaret |
|---|---|
| ![İşaret → Türkçe](docs/ekran/1_isaret_turkce.png) | ![Ses / Metin → İşaret](docs/ekran/2_ses_metin_isaret.png) |

> Ekran görüntülerindeki videolar, içlerindeki kişilerin gizliliği için bulanıklaştırılmıştır. Üzerlerindeki iskelet, uygulamanın kendi çizimidir.
>
> İlk tasarımla son hâlin karşılaştırması: [`docs/arsiv`](docs/arsiv/README.md).

## Öne çıkanlar

- **Görüntü bilgisayardan çıkmaz.** Kamera görüntüsü tarayıcıda MediaPipe ile eklem noktalarına çevrilir; sunucuya yalnızca sayılar gider.
- **İnternetsiz çalışır.** Nokta modeli, işaret modeli, konuşma tanıma (Whisper) ve Türkçe seslendirme yerel olarak çalışır.
- **Onaylı mod.** Model ilk 3 tahmini gösterir, kullanıcı doğrusunu seçer. Konuşma tanımada da tanınan metin düzeltilebilir. Yanlış çeviri kullanıcıya fark ettirilmeden gösterilmez.
- **Dürüst ölçüm.** Her sonuç **eğitimde görülmeyen kişilerle** ölçülmüştür; tutmayan hedefler aşağıda açıkça yazılıdır.

## Sözlük

24 ifade ve bir "işaret yok" sınıfı (ilk sürümde 12 ifadeydi; yeni 12 ifade, AUTSL'de en iyi tanınan kelimelerden seçildi):

| Selamlaşma ve nezaket | Günlük cevap ve ihtiyaç | Sağlık ve acil durum | Aile ve yer |
|---|---|---|---|
| merhaba · hoşça kal · teşekkür ederim · özür dilerim · afiyet olsun · memnun olmak | evet · hayır · tamam · yardım · acıkmak · yorgun · beklemek | hasta · doktor · ilaç · geçmiş olsun · hastane · eczane · kaza | anne · baba · tuvalet · nerede |

## Mimari

```
Yön 1: Kamera ─► MediaPipe Holistic (tarayıcı) ─► eklem noktaları ─► FastAPI ─► 10 GRU modelinin ortak kararı (25 sınıf) ─► ilk 3 tahmin
          ─► kullanıcı onayı ─► şablonla Türkçe cümle ─► Türkçe seslendirme (Web Speech, yerel ses)

Yön 2: Mikrofon ─► FastAPI ─► faster-whisper small (CPU int8, tr) ─► metin (kullanıcı düzeltebilir)
          ─► kök + kalıp eşleme ─► işaret videoları sırayla + aynı videodan iskelet animasyonu
```

| Katman | Teknoloji |
|---|---|
| Arayüz | Vite + sade JavaScript, `@mediapipe/tasks-vision` |
| Sunucu | Python 3.12, FastAPI, Uvicorn |
| İşaret modeli | PyTorch GRU: AUTSL'nin 226 sınıfıyla ön eğitim, ardından 25 sınıfa ince ayar; 5'i normal, 5'i yapay olarak bozulmuş (karanlık, bulanık, sıkıştırılmış) görüntülerle de eğitilmiş 10 modelin ortak kararı |
| Konuşma tanıma | faster-whisper (Whisper small, CTranslate2, int8) |

## Sonuçlar

Ayrıntılı tablo: [`sonuclar/OLCUM_TABLOSU.md`](sonuclar/OLCUM_TABLOSU.md) · Yöntem anlatımı: [`HOCAYA_ANLATIM.md`](HOCAYA_ANLATIM.md)

| Öneri hedefi | Ölçülen | Durum |
|---|---|---|
| İşaret tanıma, ilk tahmin ≥ %85 | **%92,6** (AUTSL, eğitimde görülmeyen 6 kişi) · **%73,2** (aynı kişiler, kötü görüntü: karanlık / bulanık / sıkıştırılmış) · **%69,7** (YouTube verisi, eğitimde görülmeyen kişi) | Stüdyoda tutuyor; kötü görüntüde ve YouTube verisinde tutmuyor |
| Kötü koşul iyileştirmesi | Kötü görüntü %64,9 → %73,2 · YouTube %67,4 → %69,7 (aynı 24 ifade, tek model → 10 model ortak karar) | Ölçüldü |
| Yön 1 yanıt süresi < 3 sn | ~140 ms (10 modelin ortak kararı ~21 ms) | Tutuyor |
| Ses → metin < 4 sn | ~1,1 sn (gürültüde en çok 3,7 sn, sentetik test) | Tutuyor |
| Konuşma tanıma (mini WER) | Normal oda: %7,6, sözlük isabeti 51/52 · Ağır gürültü: %27,9, sözlük isabeti 8/13 | Ölçüldü |

**Sınırlar:**
- AUTSL stüdyoda çekilmiştir. Kendi topladığımız YouTube verisinde doğruluk %70'in hemen altında; darboğaz model değil, ifade başına düşen kişi sayısı. Kötü görüntü testi yapay bozmayla yapıldı, gerçek webcam koşullarının hepsini kapsamaz.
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
| `modeller/gru_tid_topluluk/*.pt` (ya da tek model `modeller/gru_tid.pt`) | `kod/02_model/egit.py` ile eğitilir (AUTSL verisi gerekir; `--model-cikti`) |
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
docs/ekran/            ekran görüntüleri (son hâl)
docs/arsiv/            ilk tasarımın ekran görüntüleri, ilk ve son hâl karşılaştırması
HOCAYA_ANLATIM.md      yöntemin adım adım anlatımı ve olası sorular
```

## Veri, lisans ve etik

- **Kod:** MIT lisansı ([LICENSE](LICENSE)).
- **AUTSL** (Ankara Üniversitesi, 43 işaretçi, 226 işaret) yalnızca akademik amaçla kullanıldı; veri ve bu veriyle eğitilen model ağırlıkları paylaşılmaz.
- **YouTube TİD eğitim videoları** yalnızca ders amaçlı, kapalı prototipte kullanıldı. Videolar, bunlardan çıkarılan noktalar ve kişi/segment listeleri paylaşılmaz. Ürünleşme için içerik sahiplerinden izin ya da etik kurul onaylı kendi çekimlerimiz gerekir.
- Uygulama görüntü ve ses **saklamaz**. İsteğe bağlı kayıt özelliği yalnızca eklem noktası sayılarını, yalnızca proje sahibinin açık onayıyla tutar.

## Gelecek çalışma

50 ifadeye genişleme · gerçek webcam koşullarında çekilmiş veri · ifade başına daha çok kişiden veri (TurkSign446, BosphorusSign22k) · sağır kullanıcılarla test · onaysız (anlık) mod · mobil uygulama · avatar ile işaret üretimi.
