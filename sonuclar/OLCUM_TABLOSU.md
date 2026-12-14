# Ölçüm Tablosu — TİD Çift Yönlü Çeviri Prototipi (13.12.2026)

Hedefler öneri dokümanından. Her satırdaki değer, belirtilen dosyadan / komuttan ölçülmüştür. Tutmayan hedefler gizlenmemiştir.

## 1. Özet: öneri hedefleri

| Hedef (öneri) | Ölçülen | Durum | Kaynak |
|---|---|---|---|
| İşaret tanıma ilk tahmin ≥ %85 | **%92,1** (C: görülmeyen 6 AUTSL kişisi, stüdyo) · **%67,4** (B: kendi verimizde görülmeyen kişi, YouTube) | C'de tutuyor, B'de **tutmuyor** | `model_sonuclari_gru.json` |
| İşaret tanıma top-3 | %99,1 (C) · %92,5 (B) | — | aynı |
| Yön 1 yanıt süresi < 3 sn (onay hariç) | **123 ms** (sunucu 13 ms, model 11,6 ms) | Tutuyor | DEVIR, uçtan uca test (tek ölçüm) |
| Ses → metin < 4 sn | **~1,1 sn** (normal oda, 40 kayıtta 1,06–1,22 sn). Ağır gürültüde eski ayarla 2/10 kayıtta 5,2–5,3 sn → **ayar düzeltildi** (yeniden çözme kapalı): sentetik gürültüde en çok 3,7 sn | Tutuyor (düzeltmeden sonra gerçek ağır gürültüde henüz ölçülmedi) | `wer_mehmet_*.json`, `whisper_sicaklik_karsilastirma.json` |
| Mini WER | Normal oda (4 tur, SNR 26–30 dB): toplam **%7,6**, sözlük **51/52** · Ağır gürültü (SNR medyan 16,6 dB): **%32,6** (konuşmacı tekrarı hariç %27,9), sözlük **8/13** | Ölçüldü | aşağıda |

## 2. İşaret → Türkçe (Yön 1): model doğruluğu

Model: MediaPipe Holistic eklem noktaları → GRU, AUTSL ön eğitimi + ince ayar, 13 sınıf (12 ifade + işaret_yok).

| Protokol | Test kümesi | n | Doğruluk | Makro F1 | Top-3 |
|---|---|---|---|---|---|
| **C** (ana ölçüt) | AUTSL, eğitimde görülmeyen 6 kişi, 13 sınıfın hepsi | 340 | **%92,1** | 0,921 | %99,1 |
| **B** | Kendi verimiz (YouTube), eğitimde görülmeyen kişi, 7 ifade + işaret_yok | 399 | %67,4 | 0,602 | %92,5 |
| **A** | Kendi verimiz, kayıt bazlı ayrım (kişi eğitimde görülmüş olabilir) | 105 | %64,8 | 0,595 | %94,3 |

- Zayıf sınıflar: C'de evet 0,80 · tamam 0,81 · ilaç 0,88; B'de evet 0,16 · doktor 0,33 · hasta 0,42.
- 5 tohum taraması (aynı ayar): C 0,918 ± 0,013 · B 0,681 ± 0,010. Kararlı.
- **C ile B farkının anlamı:** Veri yeterli olunca (AUTSL, sınıf başına ~125 örnek) görülmeyen kişide %90 üstü. B'de ifade başına 2–5 kişi ve gürültülü YouTube kesimleri var. Darboğaz model değil, veri.

**Tarayıcı ve Python hattı tutarlılığı** (`tutarlilik_testi.json`, 7 klip): kare sayıları 7/7 aynı, poz noktası medyan farkı 0,005–0,007 omuz genişliği, top-1 tahmin 6/7 aynı. Ayrışan klip sınırdaydı (doktor 0,92 ↔ işaret_yok).

**Canlı kamera:** Proje sahibi (işaret dili bilmiyor; veri seti örneğini taklit etti) merhaba ve hasta işaretlerinde ilk tahminde doğru sonuç aldı. n = 2, istatistik değil; yalnızca uçtan uca çalıştığını gösterir.

### Kötü koşul deneyi ve yeni demo (14.12.2026)
Sözlük 3: 25 sınıf (24 ifade + işaret_yok). C_bozuk = C test videolarının yapay bozulmuş kopyası (karanlık / düşük çözünürlük / JPEG sıkıştırma / loş webcam; el bulunma %91 → %54). Karma eğitim = orijinal + bozuk AUTSL eğitim örnekleri (4.019 → 8.038). Tek model satırları 5 tohum ort ± std; ortak karar = olasılık ortalaması (tek sayı). Dosyalar: `sonuclar/tohum/gru_s3b_*`.

| Model | C | C_bozuk | B | B sözlük |
|---|---|---|---|---|
| Normal (tek) | 0,921 ± 0,012 | 0,649 ± 0,005 | 0,674 ± 0,007 | 0,531 |
| Karma (tek) | 0,902 ± 0,008 | 0,704 ± 0,009 | 0,634 ± 0,015 | 0,488 |
| Karma + güçlü artırma (tek) | 0,903 ± 0,008 | 0,707 ± 0,011 | 0,639 ± 0,010 | 0,511 |
| Normal ×5 ortak karar | 0,937 | 0,653 | 0,687 | 0,537 |
| **Normal ×5 + karma ×5 ortak karar** | **0,926** | **0,732** | **0,697** | 0,537 |
| Normal ×5 + güçlü karma ×5 | 0,934 | 0,736 | 0,682 | 0,525 |

- C_bozuk kelime doğruluğu (işaret_yok hariç): normal 0,597 → karma 0,769.
- Birleşim test sonuçlarına bakılarak seçildi; sayı biraz iyimser olabilir.
- **Demoya alındı:** normal ×5 + karma ×5, tüm veriyle yeniden eğitildi (`C:\TID_proje\modeller\gru_tid_topluluk\`). Uygulama hattıyla ölçüm: C 0,919 · C_bozuk 0,727; tek üyeler C 0,895–0,928. Model süresi ~21 ms (10 model, 3 pencere). Yukarıdaki tablo (sözlük 2, tek model) önceki demodur; yedek `C:\TID_proje\yedek_sozluk2_20261214`.

## 3. Ses / Metin → İşaret (Yön 2)

Ses tanıma: faster-whisper small, CPU int8, Türkçe, VAD açık, `temperature=0.0` (13.12.2026 akşamından itibaren; önceki turlar varsayılan ayarla yapıldı), internetsiz. Eşleme: kök + çok kelimeli kalıp sözlüğü (`eslestir.py`, birim test 12/12).

| Deneme | Cümle | WER | CER | Tam doğru cümle | Sözlük isabeti | Yanlış eşleşme | Ort. tanıma |
|---|---|---|---|---|---|---|---|
| Sentetik ses (Windows Tolga TTS), üst sınır | 10 | %0 | %0 | 10/10 | 13/13 | 0 | 1129 ms |
| Proje sahibi, sessiz ortam | 10 | **%9,3** | %1,75 | 7/10 | **13/13**\* | 0 | 1131 ms |
| Proje sahibi, gürültülü ortam | 10 | **%9,3** | %2,45 | 6/10 | **12/13** | 0 | 1126 ms |
| Proje sahibi, "sessiz" (tur 2, dB ölçümlü): ortam -44,3 dBFS, SNR medyan 26,5 dB | 10 | %11,6 | %4,2 | 7/10 | 13/13 | 0 | 1123 ms |
| Proje sahibi, "gürültülü" (tur 2, dB ölçümlü): ortam -41,6 dBFS, SNR medyan 29,9 dB | 10 | %0 | %0 | 10/10 | 13/13 | 0 | 1110 ms |
| Sentetik ses + beyaz gürültü, SNR ≈ 10 dB (tahmin 12,1 dB) | 10 | %32,6 | %10,8 | 5/10 | 9/13 | 0 | 1116 ms |
| **Proje sahibi, ağır gürültü** (arka planda konuşma; ortam -28,9 dBFS, SNR medyan 16,6 dB, aralık 12–23) | 10 | **%32,6** (tekrar hariç %27,9) | %18,5 | 4/10 (tekrar hariç 5/10) | **8/13** | 1 → **0** (konuşmacı tekrarı) | 1937 ms |

\* Ölçüm sırasında 12/13'tü: Whisper "Hoşçakal"ı bitişik yazdı, eşleme bunu tanımıyordu. Eşleme düzeltildi; kaydedilmiş tanınan metinlerle yeniden sayınca 13/13 çıktı.

- Gürültüde kaçan ifade: "hastayım" → "aslıyım", yani **hasta** işareti gösterilmez. Uygulamada tanınan metin ekranda düzeltilebildiği için bu hata kullanıcı tarafından giderilebilir.
- Diğer hatalar sözlük dışı kelimelerde ("ağrımıyor" → "ağırmıyor", "iyileşirsiniz" → "iyilekirsiniz"). Gösterilen işaretleri etkilemiyor.
- Metin → işaret eşleme süresi: 8–25 ms.
- **Gürültü ölçümü** (`wer_olc.py`, 13.12.2026'dan sonraki turlarda): 20 ms çerçeve seviyesi (dBFS). Arka plan = 10. yüzdelik, konuşma = 90. yüzdelik, SNR = fark. Turun başında 3 sn ortam sesi de ölçülür.
  Bilinen gürültüyle doğrulandı: gerçek SNR 20 / 10 / 0 dB → tahmin 22,0 / 12,0 / 4,3 dB. 5–25 dB aralığında ~+2 dB sapma var; 0 dB civarında tahmin yükseğe kayıyor.
  Mikrofon açılışındaki ~0,4 sn dijital sıfır atılıyor (atılmasa gürültü tabanı -106 dBFS görünüyordu; düzeltmeden sonra bu odada -69 dBFS).
  İlk iki gerçek turda dB yok (ölçüm eklenmeden önce yapıldı); dB ölçümlü ikinci turlar eklendi.
- **Tur 2 yorumu:** "Gürültülü" ortam "sessiz"den yalnızca **2,7 dB** daha yüksek, SNR'ı ise daha iyi (29,9 > 26,5; konuşmacı muhtemelen daha yüksek sesle konuştu). Yani iki tur **aynı koşul** sayılmalı. %11,6 ile %0 arasındaki fark gürültüden değil, 10 cümlelik küçük örneğin rastlantısal değişkenliğinden. Hatalar ek ve yazımda: "hastayim", "ilacımın sabahı", "başımı ağrıyor. Ağrımıyor." (Whisper tekrar etti).
- **Sonuç:** SNR 26–30 dB aralığında (normal oda, hafif arka plan) WER %0–12, sözlük isabeti tam. Ağır gürültüde (gerçek: SNR medyan 16,6 dB, arka planda konuşma; sentetik: SNR ≈ 10 dB beyaz gürültü) WER iki durumda da %33, sözlük 8–9/13.
- **Ağır gürültü turu ayrıntısı** (`wer_mehmet_agir_gurultu_20261213_194211.json`):
  - Kaçan işaretler: hasta, doktor ("Bugün çok astıymış. Başkara…"), ilaç ("günecimiz"), hayır ("Ağır, başım ağırım ya"), geçmiş olsun ("Neyse ofsin"). Doğru kalanlar: merhaba, teşekkür, özür, evet, yardım, tamam, hoşça kal (×2).
  - **Yanlış eşleşme yok:** 10. cümlede "Hoşça kal, hoşça kal" çıktı, çünkü proje sahibi ifadeyi dalgınlıkla iki kez söyledi (kendi beyanı). Whisper doğru yazmış; betik bunu 2 kelime hatası ve 1 fazla eşleşme olarak saydı. Söylenene göre WER 12/43 = %27,9, yanlış eşleşme 0. Ham dosya değiştirilmedi.
  - **Süre:** 8 kayıtta ~1,1 sn, 2 kayıtta 5,2–5,3 sn (1. ve 9. cümle) → **4 sn hedefini aşıyor**. Neden ve düzeltme aşağıda ("Whisper yeniden çözme ayarı").
  - Cümle başına SNR ile hata birebir ilişkili değil: SNR 12 dB'deki 1. ve 4. cümle tam doğru, 21 dB'deki 9. cümle 4/5 hatalı. Arka plandaki konuşmanın o anki içeriği de etkili.
  - Anlamı: gürültüde **metin onay adımı şart**; kullanıcı yanlış metni düzeltmeden işaret oynatılmamalı.

### Whisper iş parçacığı ayarı (14.12.2026)
Canlı denemede 5,6 sn'lik seste tanıma 5,9 sn sürdü (hedef < 4 sn). Neden: varsayılan ayarda Whisper işlemcinin az çekirdeğini kullanıyor ve süre çok oynuyor. 8 iş parçacığıyla aynı 5,5 sn'lik ses **1,4–1,6 sn**'de tanındı (önce 3,4–5,0 sn). İş parçacığı sayısı çıktıyı değiştirmez: 11 klipte WER ve sözlük isabeti birebir aynı.

### Whisper yeniden çözme ayarı (temperature fallback)
Whisper çıktıdan emin olmadığında (düşük olasılık veya kendini tekrar eden metin) aynı sesi daha yüksek "sıcaklıkla" 5 kata kadar yeniden çözüyor; her deneme süreyi uzatıyor. Ağır gürültü turundaki 5 sn'lik kayıtların muhtemel nedeni buydu; ses saklanmadığı için o kayıtlarda doğrulanamadı.
Ölçüm: aynı 10 TTS cümlesi × 5 sentetik gürültü koşulu × 4 ayar (`kod/04_degerlendirme/sicaklik_karsilastir.py` → `whisper_sicaklik_karsilastirma.json`). "Kalabalık" = arkada 3 başka cümle konuşuyor.

| Koşul | Varsayılan (WER · sözlük · en uzun) | **temperature = 0** (seçilen) | Yeniden çözmeyi gösteren kayıt |
|---|---|---|---|
| Beyaz gürültü, SNR 10 | %27,9 · 11/13 · **4,0 sn** | %25,6 · 11/13 · 1,2 sn | 1/10 |
| Beyaz gürültü, SNR 5 | %53,5 · 5/13 · **5,6 sn** | %53,5 · 5/13 · 1,1 sn | 2/10 |
| Kalabalık, SNR 10 | %27,9 · 10/13 · 1,3 sn | aynı | 0/10 |
| Kalabalık, SNR 5 | %114 · 7/13 · 1,4 sn | aynı | 0/10 |
| Kalabalık, SNR 0 | %119 · 3/13 · **15,4 sn** | %223 · 3/13 · 3,7 sn | 3/10 |

- Uzun sürelerin hepsi yeniden çözme olan kayıtlarda. Kapatınca en uzun süre 15,4 → **3,7 sn**.
- Kullanılabilir koşullarda doğruluk aynı ya da daha iyi. Yalnızca SNR 0 kalabalıkta WER kötüleşiyor (tekrar eden metin); orada her ayar zaten başarısız (WER > %100: Whisper arkadaki konuşmayı da yazıyor).
- Denenen öteki ayarlar: `no_repeat_ngram_size=3` (SNR 0 kalabalıkta 33 yanlış eşleşme, daha kötü) ve tek yeniden deneme `(0.0, 0.4)` (en uzun 6,6 sn, hedefi aşıyor). Elendiler.
- Temiz seste regresyon yok: TTS 10 cümle WER %0, sözlük 13/13 (`wer_tts_tolga_sicaklik0_*.json`).
- **Kalabalık bulgusu:** SNR ≤ 5 dB kalabalıkta Whisper arkadaki konuşmacıların sözlük kelimelerini de yazıyor → 8–12 yanlış eşleşme. Sentetik testte arka plan aynı cümle listesinden olduğu için bu etki abartılı olabilir; gerçek risk ise var: başkasının söylediği kelime işarete çevrilebilir. Metin onay adımı bunu da önler.

## 4. Sınırlar (sunumda söylenecek)

- **Kişi çeşitliliği:** C'nin %92'si stüdyo koşulunda (AUTSL), webcam değil. Kendi verimizde görülmeyen kişide %67. Öneri hedefi olan "her ortamda %85" kanıtlanmadı. Eğitim ayarlarıyla (veri artırma, sınıf dengeleme, ek veri ağırlığı, 5 modelin ortak kararı; 5'er tohum) B genel doğruluğu %68–69'u geçmedi; gerçek koşul (zayıf ışık, farklı kamera ve açı) başarısını yalnızca farklı ortamlardan çok daha fazla kişinin verisi yükseltir. Projenin en büyük sınırı budur.
- **Kapsam:** 12 ifade (öneri 50). Yön 2'de sözlük dışı kelimeler yazı kartı olarak gösteriliyor.
- **WER:** Tek konuşmacı, 10'ar cümle; 4 normal oda turu (SNR 26–30 dB), 1 ağır gürültü turu (SNR 12–23 dB) ve 2 sentetik tur. Genelleme yapılamaz. dB değerleri mikrofona göre (dBFS); kalibre mikrofon olmadığı için ses basıncı (dB SPL) değil.
- **Yanıt süreleri:** Tek makinede ölçüldü (RTX 4050'li dizüstü, işlemler CPU'da). Yön 1 süresi tek uçtan uca ölçüm.
- **Canlı kamera:** Proje sahibi işaret dili bilmediği için anlamlı bir canlı doğruluk ölçümü yapılamadı. Sağır kullanıcılarla test = gelecek çalışma.
- **Hukuk ve etik:** YouTube ve AUTSL verileri yalnızca ders amaçlı ve kapalı prototipte kullanıldı; yayın için izin veya kendi çekimimiz gerekir.
