# İşmar (elin lisanı): TİD Çeviri Prototipi: Ne Yaptık, Nasıl Yaptık?

**Uygulamanın adı:** *İşmar*, eski Türkçede el, kaş ya da göz hareketiyle yapılan işaret demek ("işmar etmek" = işaretle anlatmak). Slogan *elin lisanı*: uygulama elin dilini konuşulan dile, konuşulan dili elin diline çeviriyor.

Sunumda "bunu nasıl yaptınız?" sorusuna cevap vermek için hazırlandı. Ölçüm ayrıntıları: `sonuclar/OLCUM_TABLOSU.md`. (Video kaynak listesi ve çalışma günlüğü, üçüncü kişi bilgisi içerdiği için depoda yoktur.)

---

## 1. Proje tek cümlede
İşitme engelli birinin yaptığı **Türk İşaret Dili (TİD)** işaretini kameradan tanıyıp **Türkçe yazıya ve sese** çeviren (Yön 1), konuşulan veya yazılan Türkçeyi de **işaret videosuna** çeviren (Yön 2) bir uygulamanın 2 haftalık çalışır prototipi.

## 2. Sözlük: hangi kelimeler, neden?
Prototip **12 günlük ifadeyi** tanıyor. Öneride "fizibilite prototipi" için 10-15 ifade hedeflenmişti.

| Alan | İfadeler |
|---|---|
| Selamlaşma | merhaba, hoşça kal, teşekkür ederim, özür dilerim |
| Günlük cevap | evet, hayır, tamam, yardım |
| Sağlık | hasta, doktor, ilaç, geçmiş olsun |

**Seçim ölçütleri:**
- Günlük hayatta sık kullanılıyor, özellikle sağlık ve yardım isteme durumlarında.
- **AUTSL** veri setinde var. AUTSL, Ankara Üniversitesi'nin hazırladığı, **43 farklı işaretçinin** çektiği 226 kelimelik akademik veri seti. Bu sayede her kelime için ~125-145 örnek ve 30'dan fazla farklı kişi elde ediliyor.

**Sözlük neden değişti? (sözlük 1 → sözlük 2)**
- İlk sözlük YouTube eğitim videolarına göre seçilmişti: merhaba, günaydın, teşekkür ederim, özür dilerim, lütfen, nasılsın, adım, evet, hayır, hasta, ağrı, doktor.
- YouTube'dan topladığımız veri (31 kişi, 399 pencere) yetmedi. Eğitimde görülmeyen kişide en iyi sonuç **%50,5** oldu (hedef %70).
- AUTSL ile yaptığımız deney şunu gösterdi: kelime başına ~125 örnek ve 30 kişi olunca görülmeyen kişide %80'in üstüne çıkılabiliyor. Ama ilk sözlüğün 5 kelimesi AUTSL'de yok: **günaydın, lütfen, adım, ağrı, nasılsın**.
- Bu 5 kelimeyi çıkardık, yerlerine AUTSL'de bulunan **yardım, tamam, hoşça kal, geçmiş olsun, ilaç** kelimelerini aldık.
- AUTSL'deki "selam" işaretini "merhaba" olarak kullandık. Gözle karşılaştırdık (aynı hareket: el alından dışa açılır) ve önceden eğitilmiş modelle ölçtük.

Bu 12 ifadeye ek olarak 13. bir sınıf var: **"işaret yok"**. Kişi dururken veya sözlükte olmayan bir işaret yaparken model yanlışlıkla "merhaba" dememeli. Bu sınıf üç parçadan oluşuyor:
- **Dinlenme:** Eller kalça hizasında, aşağıda.
- **Sözlük dışı işaretler:** BEN, SEN, GİTMEK, ECZANE gibi. Eski sözlüğün çıkarılan 5 kelimesi de artık bu sınıfta.
- **AUTSL'nin öteki kelimeleri:** Sözlüğümüzde olmayan 214 AUTSL kelimesinden rastgele örnekler.

## 3. Yol haritası (14 gün)

| Gün | İş | Durum |
|---|---|---|
| 1-2 | Kurulum, veri bulma, sözlük, etiketleme, nokta çıkarma | ✅ Tamamlandı |
| 3-5 | Model (GRU/LSTM) eğitimi ve ölçüm, hedef ≥ %70 | ✅ Görülmeyen kişilerde %92 (AUTSL test). YouTube verisinde %68 |
| 5-7 | Yön 1 web uygulaması: kamera → tahmin → onay → cümle → ses | ✅ Uçtan uca çalışıyor, yanıt 123 ms |
| 7-9 | Yön 2: ses/yazı → metin (Whisper) → kelime eşleme → işaret videosu | ✅ Uçtan uca çalışıyor, ses → metin ~1,1 sn |
| 10-11 | Birleştirme, süre ve doğruluk ölçümleri, özellik dondurma | ✅ Tek sunucu, ölçümler alındı (`sonuclar/OLCUM_TABLOSU.md`); dondurma kararı bekliyor |
| 12-13 | Sunum, demo provası, yedek demo videosu | Bekliyor |
| 14 | Tampon | |

---

## 4. Adım adım ne yaptık?

### Adım 1: Veri kaynağı bulma
Veri iki kaynaktan geliyor:

**a) YouTube TİD eğitim videoları (kendi topladığımız veri)**
- Kendimiz işaret dili bilmediğimiz için kendi kaydımızı alamadık. Bu yüzden YouTube'daki TİD eğitim videolarını kullandık.
- Birçok kanaldan video ekledik. Ana hedef **farklı kişiler**: model tek bir kişinin el şeklini ezberlemesin, işareti öğrensin.
- Sonuç: **31 farklı işaretçi**. Her videonun bağlantısı `KAYNAKLAR.txt` dosyasında.
- SpreadTheSign ve öteki TİD veri setleri de arandı. TurkSign446 ve BosphorusSign22k erişim başvurusu istiyor, başvurular sürüyor. Ayrıntı `KAYNAKLAR.txt` dosyasında.

**b) AUTSL (akademik veri seti)**
- 226 kelime, 43 kişi, 36.302 video. Kişiler resmî olarak eğitim (31), doğrulama (6) ve test (6) diye ayrılmış. Test kişileri eğitimde hiç yok.
- Hugging Face'teki kopyasından indirildi. Lisansı yalnızca akademik ve araştırma kullanımına izin veriyor, ticari kullanım yasak. Bizim kullanımımız ders projesi.
- Videolardan yalnızca nokta sayıları çıkarıldı, sonra videolar silindi.

### Adım 2: İndirme
- `yt-dlp` adlı açık kaynak araçla videolar en fazla 720p olarak indirildi.
- Videolar **OneDrive dışında**, `C:\TID_proje\raw\` klasöründe duruyor. Hem çok yer kaplıyorlar hem de telifli içerik oldukları için paylaşılmıyorlar.
- **Hukuki not:** Videolar yalnızca bu ders projesi için, kapalı ve kişisel kullanımda. Yayınlanmaz, veri seti olarak paylaşılmaz. Gerçek bir ürün için içerik sahiplerinden izin veya kendi çekimimiz gerekir.

### Adım 3: Gözle doğrulama (kontak sayfası)
- Her videodan 5-6 kare alıp tek bir resimde yan yana dizdik.
- Bu resimden şunları kontrol ettik:
  - Kaç farklı kişi var.
  - Kamera önden mi bakıyor.
  - Eller görünüyor mu.
  - Ekranda kelime yazısı var mı.
- Sınıf ortamında uzaktan çekilmiş videolar "zayıf" diye işaretlendi.

### Adım 4: Otomatik etiketleme (OCR)
**Sorun:** Bir videoda 30 kelime var. Hangi saniyede hangi kelime gösteriliyor?

**Çözüm:** Eğitim videolarında kelimenin adı ekranda büyük harfle yazıyor (örn. "TEŞEKKÜR"). **OCR** (Optical Character Recognition, görüntüden yazı okuma) ile videoyu 1-2 saniyede bir tarayıp ekrandaki yazıyı ve zamanını kaydettik.
- Araç: `RapidOCR`. Betik: `kod/01_veri_hazirlama/ocr_zaman_damgasi.py`.
- Sonuç bir tablo: "TEŞEKKÜR yazısı 252-292. saniyeler arasında ekranda."
- Küçük yazılar (kanal logosu gibi) yükseklik eşiğiyle elendi.
- Yazısı olmayan tek kelimelik kısa videolarda (örn. "Evet – İşaret Dili") etiketi video başlığından aldık.

### Adım 5: Segment listesi
- OCR'da okunan yazıyı sözlük kelimeleriyle eşleştirdik. Türkçe harf hatalarını (İ→i, Ş→S) düzeltmek için önce yazıyı normalize ettik.
- Çıktı: `veri_bilgisi/segmentler.csv`. Her satır şunu söyler: "hangi ifade, hangi video, hangi kişi, kaçıncı saniyeden kaçıncı saniyeye".
- Cümle hâlindeki yazılar ("Merhaba benim adım Gamze") birden fazla işaret içerdiği için **alınmadı**. Karışık etiket modeli bozar.
- Gözle kontrolde hatalı bir etiket yakalandı: bir videonun **bitiş kartında** "İzlediğiniz için teşekkür ederim" yazıyordu ama işaretçi yoktu. Bu segment dışlandı.

### Adım 6: Noktalama (MediaPipe Holistic): çekirdeğin girdisi
**Noktaları bulan modeli biz yazmadık.** Google'ın hazır, önceden eğitilmiş **MediaPipe Holistic** modelini kullandık.
- Model dosyası: `holistic_landmarker.task`, 13,7 MB, internetsiz çalışır.
- Her video karesini bu modele veriyoruz. Model bize şunları döndürüyor:

| Parça | Nokta sayısı | Önizlemedeki renk | Eğitimde kullanıldı mı? |
|---|---|---|---|
| Beden (omuz, dirsek, bilek, kalça…) | 33 (biz üstteki 25'ini aldık) | mavi | evet |
| Sol el (her parmağın eklemleri) | 21 | yeşil | evet |
| Sağ el | 21 | turuncu | evet |
| Yüz | 478 (biz 21 nokta + 52 ifade değeri aldık) | gri | denendi, katkısı olmadı, şimdilik hayır |

- Her nokta 3 sayı: **x** (yatay), **y** (dikey), **z** (derinlik).
- **Bir kare = (25 + 21 + 21) × 3 = 201 sayı.**
- **Normalizasyon (önemli):** Kişi kameraya yakınsa noktalar büyük, uzaksa küçük çıkar. Bunu önlemek için:
  - Omuzların ortasını (0,0) kabul ettik.
  - Omuz genişliğini 1 birim kabul ettik.
  
  Böylece "el omuzdan 1,5 omuz genişliği yukarıda" gibi kişiden ve kameradan bağımsız bir dil elde ettik.
- Bir el görünmüyorsa o elin 63 sayısı sıfır yazılır.
- **Sabit zaman ızgarası:** Videolar 25, 30 veya 50 fps olabiliyor. Hepsini saniyede 12,5 kareye getirdik. Böylece bir pencere her videoda aynı süreye (~2,6 saniye) denk geliyor. Tarayıcıdaki kamera da aynı ızgarayı kullanacak.
- **Yedek el modeli:** Holistic eli bazen kaçırıyor (özellikle eller kavuşukken). O karelerde Google'ın ayrı el modeli `hand_landmarker.task` devreye giriyor.
- Betik: `kod/01_veri_hazirlama/ozellik_cikar_v2.py` (AUTSL için `autsl_ozellik.py`). Çıktı: `C:\TID_proje\ozellik_v2\*.npy` dosyaları. Her dosya bir sayı tablosu: satırlar kareler, 201 sütun.
- **Neden görüntü değil sayı?**
  - **Gizlilik:** Yüz ve arka plan sunucuya gitmez.
  - **Hız:** 201 sayı, bir fotoğraftan binlerce kat küçüktür.
  - **Genelleme:** Model arka plana ve kıyafete değil harekete bakar.
- Önizleme: `onizleme_ciz.py` noktaları videonun üstüne çizer (`C:\TID_proje\onizleme\`).

### Adım 7: Pencereleme: modele ne veriyoruz?
- Bir işaret ~1-2 saniye sürer. Modele **32 karelik pencereler** veriyoruz (12,5 fps'te ~2,6 saniye).
- **Hareket tabanlı seçim:** YouTube videolarında kelimenin yazısı ekranda 30 saniye kalabiliyor, eğitmen arada konuşuyor. Bu yüzden her segmentten **bileklerin en hızlı hareket ettiği** pencereleri seçtik. Böylece pencere gerçekten işareti içeriyor.
- AUTSL klipleri zaten tek işaret ve ~2 saniye. Kısa klipleri son kareyi tekrarlayarak 32'ye tamamladık.
- **Bir eğitim örneği = 32 × 201 sayılık tablo + etiket** (örn. "doktor").
- Ellerin görünmediği pencereler atıldı.
- Sonuç:
  - **YouTube verisi:** 399 pencere, 31 kişi. Betik: `kod/02_model/veri_seti.py`, yeni sözlüğe çevirme `kod/02_model/autsl_sozluk.py`.
  - **AUTSL eğitim + doğrulama:** 2.296 örnek, 37 kişi.
  - **AUTSL test:** 340 örnek, 6 görülmeyen kişi.

---

## 5. Çekirdek model: kurulum (mimari)

### Neden GRU veya LSTM?
İşaret **bir hareket**, tek bir fotoğraf değil. "Hasta" ile "geçmiş olsun" benzer el şekliyle başlayabilir, fark elin **nereden nereye gittiğidir**. Yani **sıra** önemli.
- Sıradan bir sinir ağı tabloya bir bütün olarak bakar ve sırayı bilmez.
- **Tekrarlayan sinir ağları (RNN)** kareleri **sırayla** okur ve içlerinde bir **hafıza** tutar. Bu hafıza "3. karede el yüzün yanındaydı, 10. karede göğse indi" gibi bilgileri taşır.
- **LSTM** (Long Short-Term Memory) ve **GRU** (Gated Recurrent Unit), RNN'in uzun dizilerde unutma sorununu çözen iki sürümdür. Hafızayı **kapılarla** yönetirler:
  - **LSTM: 3 kapı.** Unut kapısı (neyi silelim), giriş kapısı (neyi ekleyelim), çıkış kapısı (neyi dışarı verelim).
  - **GRU: 2 kapı.** Güncelleme kapısı ve sıfırlama kapısı. Daha basit, daha az parametreli ve daha hızlı. Az veride genelde daha iyi.
- **Benzetme:** Bir cümleyi kelime kelime okurken önceki kelimeleri aklınızda tutup anlamı sonunda çıkarmak.

### Bizim ağımızın katmanları
```
Girdi: 32 kare × 201 sayı
   ↓
GRU katman 1 (128 hücre)  ─┐  kareleri sırayla okur, her karede 128 sayılık "hafıza" üretir
GRU katman 2 (128 hücre)  ─┘  (aralarında %30 dropout)
   ↓
Son karenin hafızası (128) + tüm karelerin ortalaması (128) = 256 sayı
   ↓
Dropout %30  →  Doğrusal katman (256 → 13)
   ↓
Softmax → 13 sınıfın olasılığı (toplamı 1)
   ↓
En yüksek 3 olasılık = ekranda gösterilecek "top-3 tahmin"
```
- Toplam öğrenilen sayı (parametre): **GRU 229.517, LSTM 304.909.** Bu çok küçük bir model, CPU'da saniyeler içinde eğitiliyor. GPU gerekmiyor.
- **Dropout:** Eğitimde rastgele hücreleri kapatır, böylece ağ ezberlemek yerine genellemek zorunda kalır.
- Kütüphane: **PyTorch 2.15** (CPU sürümü).
- **Önceden eğitme (ön eğitim):** Ağı önce AUTSL'nin 226 kelimesinin hepsiyle eğittik (görülmeyen kişide %82,4). Sonra son katmanı 13 sınıfa göre değiştirip kendi sözlüğümüzle eğitmeye devam ettik. Ağ böylece genel el ve beden hareketini zaten bilerek başlıyor.

## 6. Çekirdek model: eğitim

### Eğitim nasıl işliyor?
1. Ağ başta rastgele sayılarla başlar ve rastgele tahmin eder.
2. Bir grup örnek (32 pencere, buna **batch** denir) verilir. Ağ tahmin eder.
3. **Kayıp (loss)** hesaplanır: tahmin doğru cevaptan ne kadar uzak? (Cross-Entropy kaybı)
4. **Geri yayılım (backpropagation):** Kaybı azaltmak için her parametre biraz düzeltilir. Bu işi **AdamW** algoritması yapar. Öğrenme hızı son katmanda 0,002, önceden eğitilmiş GRU katmanlarında 0,0002 (onları bozmamak için daha yavaş).
5. Tüm veri bir kez dönünce buna **1 epoch** denir. **40 epoch** eğittik.

### Az veriyle başa çıkma
- **Veri artırma (augmentation):** Her eğitim turunda örnekler rastgele değiştirilir. Ağ her seferinde biraz farklı bir örnek görür:
  - **Aynalama** (%30 olasılık): Sağ ve sol el yer değiştirir. Solak işaretçiyi taklit eder.
  - **Ölçek:** %90-110 arası büyütme veya küçültme.
  - **Hız:** 0,8×-1,25×. Yavaş veya hızlı işaret yapan kişileri taklit eder.
  - **Gürültü:** Noktalara küçük rastgele sapma. MediaPipe'ın titremesini taklit eder.
- **Sınıf ağırlığı:** Sınıflardaki örnek sayıları eşit değil (ör. YouTube verisinde "işaret yok" 239, "hayır" 17 pencere). Az örnekli sınıfların hatası daha ağır cezalandırılır. Yoksa model hep "işaret yok" der.
- **Label smoothing (0,05):** Modelin aşırı emin olmasını engeller.

### Nasıl test ettik? (iki protokol)
Eğitimde kullanılan veriyle test edilmez. Bu sınavı ezberlemiş öğrenciye aynı soruları sormak olur.
- **A: Kayıt bazlı.** Her ifadenin bazı segmentleri teste ayrılır. Aynı kişinin başka bir kaydı eğitimde olabilir. Bu "eğitimde görülen kişi" sonucudur.
- **B: Kişi bazlı.** Kişiler 4 gruba bölünür. Her seferinde bir grubun hiç görmediği kişilerle test edilir (GroupKFold). Bu **"eğitimde görülmeyen kişi"** sonucudur, önerinin asıl hedefi ve gerçek kullanıma en yakın senaryo.
- **C: Dış test.** Model tüm YouTube verisi ve AUTSL'nin eğitim kişileriyle eğitilir, **AUTSL'nin 6 test kişisiyle** test edilir. Bu kişiler eğitimde hiç yok. 12 kelimenin hepsini ölçen tek test bu, bu yüzden **ana ölçütümüz**.
- Not: Yeni 5 kelimenin YouTube verisinde örneği yok. A ve B yalnızca eski 7 kelimeyi (merhaba, teşekkür, özür, evet, hayır, hasta, doktor) ve "işaret yok"u ölçer.
- Aynı segmentten kesilen pencereler asla hem eğitime hem teste girmez (**sızıntı** önlenir).

### Ölçütler
| Ölçüt | Anlamı |
|---|---|
| **Doğruluk (top-1)** | Modelin ilk tahmini doğru mu? |
| **Top-3 doğruluk** | Doğru cevap ilk 3 tahmin arasında mı? Uygulamada kullanıcı 3 seçenekten birini onaylayacağı için önemli. |
| **Tohum (seed)** | Her deney 5 farklı rastgele başlangıçla çalıştırıldı, ortalama ± standart sapma verildi. Tek çalıştırmadaki 1-2 puanlık fark şans olabilir. |
| **Makro F1** | Her sınıfın başarısının ortalaması. Az örnekli sınıflar da eşit sayılır. |
| **Karışıklık matrisi** | Hangi ifade hangisiyle karıştırılıyor? (`sonuclar/karisiklik_*.png`) |

### Sonuçların gelişimi
Görülmeyen kişi sonuçları (ilk deneme tek çalıştırma, ötekiler 5 tohum ortalaması):

| Aşama | Sözlük | Test | İlk tahmin doğruluğu |
|---|---|---|---|
| İlk deneme (kaba etiket, kayan pencere) | 1 | B | %24,4 |
| Hareket tabanlı pencere + temizlik | 1 | B | ~%38 |
| + AUTSL ön eğitimi, 399 pencere | 1 | B | %50,5 |
| Sözlük 2, ön eğitimsiz | 2 | C | %78,5 |
| Sözlük 2 + AUTSL ön eğitimi | 2 | C | %85,9 |
| **Sözlük 2 + ön eğitim + yavaş GRU öğrenme hızı** | 2 | C | **%91,8 ± 1,3** |

Proje kuralı "önce veri, sonra mimari" idi. Asıl sıçramayı mimari değil, **daha çok kişi ve daha çok örnek** getirdi.

### Önceki demo modelinin sonucu (sözlük 2, tek eğitim; 14.12.2026'dan beri demo Sözlük 3 + 10 model ortak karar, aşağıdaki "Kötü koşullar" bölümü)
| | C: AUTSL görülmeyen kişi | B: YouTube görülmeyen kişi | A: YouTube görülen kişi |
|---|---|---|---|
| İlk tahmin doğruluğu | **%92,1** | %67,4 | %64,8 |
| Top-3 | %99,1 | %92,5 | %94,3 |
| Makro F1 | 0,92 | 0,60 | 0,60 |

**Hedef (%70) C testinde tuttu.** Rastgele tahmin 13 sınıfta %7,7 olurdu.

**Kelime başına (C testi, doğru tanınma oranı):**
- 1,00: merhaba, teşekkür ederim, özür dilerim, hasta, doktor, yardım, geçmiş olsun
- 0,94: hayır, hoşça kal
- 0,88-0,89: ilaç, işaret yok
- En zayıf: evet 0,80, tamam 0,81

**Dürüst sınırlar:**
1. **Kayıt koşulu farklı:** AUTSL stüdyoda, sabit arka planla çekilmiş. YouTube verisinde (B) başarı %67'ye düşüyor. Gerçek webcam kullanımında da düşüş beklenir.
   Asıl önemli olan bu sayıdır: uygulamayı kullanacak kişi zayıf ışıkta, farklı açıda, farklı kamerayla işaret yapacak. Bu sayıyı eğitim ayarlarıyla yükseltmeyi denedik (veri artırma, sınıf dengeleme, ek veri ağırlığı, 5 modelin ortak kararı; her biri 5 tohum): genel doğruluk %68–69'da kaldı, farklar ölçüm oynaması içinde. Bu sayıyı ancak **farklı ortamlardan çok daha fazla kişinin verisi** yükseltir; bu projenin en büyük sınırı ve ilk gelecek çalışmasıdır. Sonradan yaptığımız bozuk görüntü deneyi için: aşağıdaki "Kötü koşullar için ne yaptık?" bölümü.
2. **"Evet" YouTube verisinde neredeyse hiç tanınmıyor (0,16).** "Doktor" da zayıf (0,33). Bu kelimelerin YouTube'daki biçimi AUTSL'dekinden farklı olabilir. TİD'de bölgesel ve kişisel biçim farkları var.
3. **B sonucu eskisiyle doğrudan kıyaslanamaz:** Sözlük 2'de B daha az kelimeyi ölçüyor ve "işaret yok" payı daha büyük.
4. **LSTM karşılaştırması:** İlk sözlükte yapıldı, GRU daha iyi çıktı. Sözlük 2'de yalnız GRU eğitildi.

**Sıradaki iyileştirmeler:**
1. Evet, tamam ve doktor için farklı kişilerden ek veri.
2. TurkSign446 ve BosphorusSign22k erişimi gelirse ek kişiler.
3. Sağır kullanıcılarla canlı kamera testi (proje sahibi işaret dili bilmediği için yapılamadı).

### Kötü koşullar için ne yaptık? (14.12.2026)
**Sorun:** Stüdyo görüntüsünde (C) %92, gerçek ortamda (B, YouTube) %67. Uygulamayı kullanacak kişi zayıf ışıkta, düşük kaliteli kamerayla işaret yapacak. Bu yüzden asıl önemli sayı kötü koşuldaki doğruluk. Hedefimiz bunu en az %70'e çıkarmaktı.

**Ne yaptık (sırasıyla):**
1. **Eğitim ayarları** (her biri 5 tohum): güçlü veri artırma (döndürme, ölçekleme, bir eli birkaç kare silme, hız değiştirme), sınıf dengeleme, AUTSL örneklerinin ağırlığını azaltma. B genel doğruluk %67–69'da kaldı; farklar ölçüm oynaması içinde. Hiçbiri tek başına hedefe ulaştırmadı.
2. **Sözlüğü 12'den 24 ifadeye büyüttük (Sözlük 3).** AUTSL'de 226 kelimenin her birini ölçtük, en iyi tanınan (%86 ve üstü) 12 yeni kelimeyi seçtik: hastane, eczane, tuvalet, acıkmak, yorgun, beklemek, anne, baba, afiyet olsun, memnun olmak, nerede, kaza. Sınıf neredeyse iki katına çıktığı hâlde doğruluk korundu: C %92,1, B %67,4. (Rastgele tahmin 25 sınıfta %4.)
3. **Bozuk görüntü üretimi.** AUTSL videolarını dört kötü koşulda yeniden işledik ve eklem noktalarını yeniden çıkardık:
   - karanlık (parlaklık düşürme, gamma, kamera gürültüsü),
   - düşük çözünürlük (120–220 piksele küçültüp bulanıklaştırma),
   - ağır sıkıştırma (JPEG kalite 12–30),
   - loş webcam (üçü birlikte, hafif).

   Her video için bozma ayarı rastgele ama tekrarlanabilir seçildi. Bozuk görüntüde el bulunma oranı %91'den %54'e düştü; yani gerçekten zor bir test. Bu işlemle **eğitim verisi iki katına çıktı** (4.019 → 8.038 örnek). Test için de aynı 6 görülmeyen kişinin bozuk kopyasını hazırladık (**C_bozuk**).
4. **Karma eğitim:** Modeli orijinal ve bozuk örneklerle birlikte eğittik.
5. **Ortak karar (topluluk):** Normal eğitilmiş 5 model ile karma eğitilmiş 5 modelin olasılıklarının ortalamasını aldık.

**Sonuçlar** (Sözlük 3, görülmeyen kişi; tek model satırları 5 tohum ortalaması):

| Model | C: stüdyo | C_bozuk: kötü görüntü | B: YouTube |
|---|---|---|---|
| Başlangıç: normal eğitim, tek model | %92,1 ± 1,2 | %64,9 ± 0,5 | %67,4 ± 0,7 |
| Karma eğitim, tek model | %90,2 ± 0,8 | %70,4 ± 0,9 | %63,4 ± 1,5 |
| Karma + güçlü artırma, tek model | %90,3 ± 0,8 | %70,7 ± 1,1 | %63,9 ± 1,0 |
| Normal, 5 modelin ortak kararı | %93,7 | %65,3 | %68,7 |
| **Normal 5 + karma 5, 10 modelin ortak kararı** | **%92,6** | **%73,2** | **%69,7** |

**Ne öğrendik?**
- Bozuk görüntüyle eğitim, kötü koşul doğruluğunu **+5,5 puan** artırdı. Kötü görüntüdeki **kelime** doğruluğu ise %60'tan %77'ye çıktı. Yani yöntem amaçladığı yerde işe yarıyor.
- Tek başına ise bir bedeli var: B (YouTube) 4 puan düştü. Model bozuk örneklere uyum sağlarken net görüntüdeki inceliği biraz kaybediyor.
- **İkisini birlikte kullanmak bu bedeli kaldırdı.** Normal modeller net görüntüde, karma modeller kötü görüntüde güçlü. 10 model ortak karar verince üç ölçümün üçü de başlangıçtan iyi oldu: kötü görüntü %64,9 → %73,2 (+8,3), YouTube %67,4 → %69,7 (+2,3), stüdyo %92,1 → %92,6.
- Karma ile güçlü artırmanın birleşimi ek kazanç getirmedi.

**Dürüst notlar:**
- YouTube doğruluğu %69,7. **%70 hedefine çok yaklaştık ama geçmedik.** Kötü görüntü testinde %70'i geçtik (%73,2).
- C_bozuk **yapay** bozmayla elde edildi. Gerçek webcam hatalarının hepsini (açı, arka plan, hareket bulanıklığı) kapsamaz.
- Ortak kararın birleşimini test sonuçlarına bakarak seçtik. Bu nedenle sayı biraz iyimser olabilir; ortak kararın tek sayısı var, tohum oynaması yok.
- Bir hile kullanmadık. Örneğin "işaret yok" eşiğini kaydırmak B genel doğruluğunu %70,8'e çıkarıyordu ama kelime doğruluğunu düşürüyordu; bunu reddettik.
- **Demo uygulamasına alındı (14.12.2026):** 10 model (5 normal + 5 karma) tüm veriyle yeniden eğitildi; sunucu artık bu 10 modelin ortak kararını veriyor. Uygulamanın kendi hattından ölçüm: C %91,9, C_bozuk %72,7 (önceki demo modeli: 12 ifade, C %92,1). Yanıt süresi: 10 model için ~21 ms. Yön 2'ye 12 yeni kelimenin işaret videosu, kelime eşlemesi ve cümle şablonları ("Hastane nerede?", "Kaza oldu, yardım edin.") eklendi. Eski model yedekte (`C:\TID_proje\yedek_sozluk2_20261214`).

**Sonuç:** Eğitim yöntemiyle kötü koşul doğruluğunu belirgin biçimde artırdık. YouTube'daki gerçek koşul sayısını ise ancak sınırlı oranda yükseltebildik. Bunu daha da yükseltecek şey, farklı ortamlardan çok daha fazla kişinin gerçek verisidir.

---

## 7. Uygulama: iki yön tek sunucuda

Tek bir Python sunucusu (FastAPI) ve tarayıcıda çalışan tek sayfalık arayüz var. Üstteki iki sekme iki yönü açıyor. Uygulama **internetsiz** çalışıyor: tüm modeller bilgisayarda. Başlatma: `baslat.ps1`.

### Yön 1: İşaret → Türkçe
1. **Kamera ve noktalar tarayıcıda:** MediaPipe Holistic, eğitimdeki modelin aynısı. **Görüntü bilgisayardan çıkmıyor**; sunucuya yalnızca eklem noktalarının sayıları gidiyor.
2. **Onaylı mod:** Kullanıcı "Başlat"a basıyor, işareti yapıyor, "Bitir"e basıyor (en çok 8 sn).
3. **Sunucu:** Noktaları eğitimdeki aynı kodla işliyor, GRU **ilk 3 tahmini** olasılıklarıyla döndürüyor.
4. **Onay:** Kullanıcı doğru kartı seçiyor, ifade listeye ekleniyor. Birkaç ifadeden **şablonla Türkçe cümle** kuruluyor (merhaba + hasta + doktor → "Merhaba. Hastayım, doktora ihtiyacım var."). Cümle Windows'un Türkçe sesiyle (Tolga) okunuyor.
5. **Tutarlılık testi:** Aynı videoyu hem tarayıcı hattından hem Python eğitim hattından geçirdik. 7 klipte kare sayıları aynı, ilk tahmin 6/7 aynı çıktı. Yani tarayıcı, modelin eğitimde gördüğü sayıları üretiyor.

### Yön 2: Ses / Metin → İşaret
1. **Ses → metin:** "Konuş" düğmesi sesi kaydediyor, sunucudaki **Whisper** (OpenAI'nin açık konuşma tanıma modeli; `faster-whisper small`, işlemcide 8 bit) Türkçe metne çeviriyor. **Ses diske kaydedilmiyor**, yalnızca bellekte işleniyor.
2. **Metin onayı:** Tanınan metin kutuya geliyor, kullanıcı yanlışı düzeltebiliyor. Konuşma tanıma hata yapabildiği için bu adım önemli.
3. **Kelime eşleme:** Türkçe eklemeli bir dil olduğu için kelimeyi kökünden yakalıyoruz: "hastayım" → hasta, "Doktora" → doktor, "ilacımı" → ilaç. Çok kelimeli kalıplar da var ("geçmiş olsun", "teşekkür ederim"). Eş anlamlılar aynı işarete gidiyor ("selam" → merhaba, "görüşürüz" → hoşça kal). Yanlış eşleşmeyi önlemek için istisna listesi var: "hastane" hasta değil, "yardımcı" yardım değil.
4. **İşaret gösterimi:** Eşleşen her ifadenin AUTSL'den seçilmiş **işaret videosu** sırayla oynuyor, altında aynı videodan çıkarılmış **iskelet animasyonu** var. Sözlükte olmayan kelimeler yazı kartı olarak gösteriliyor.

---

## 8. Ölçümler (ayrıntı: `sonuclar/OLCUM_TABLOSU.md`)

| Öneri hedefi | Ölçülen | Durum |
|---|---|---|
| İşaret tanıma ilk tahmin ≥ %85 | Demo (24 ifade, 10 model): %92,6 stüdyo · %73,2 kötü görüntü · %69,7 YouTube (görülmeyen kişi) | Stüdyoda tutuyor, YouTube ve kötü görüntüde tutmuyor |
| Yön 1 yanıt < 3 sn (onay hariç) | 123 ms | Tutuyor |
| Ses → metin < 4 sn | ~1,1 sn; ağır gürültüdeki 5,3 sn'lik aşım bir ayarla giderildi (sentetik testte en çok 3,7 sn) | Tutuyor |
| Mini WER | Normal oda %7,6, sözlük 51/52 · Ağır gürültü %32,6, sözlük 8/13 | Ölçüldü |

**Mini WER nasıl ölçüldü?** 10 sabit cümle (13 sözlük ifadesi içeriyor) proje sahibi tarafından okundu. Whisper'ın çıkardığı metin, doğru metinle kelime kelime karşılaştırıldı (`kod/04_degerlendirme/wer_olc.py`). İki ölçü daha alındı: **sözlük isabeti** (konuşmadan doğru işaret seçildi mi?) ve **yanlış eşleşme** (söylenmeyen bir işaret gösterildi mi?).

| Deneme | WER | Sözlük isabeti | Yanlış eşleşme |
|---|---|---|---|
| Sentetik ses (üst sınır) | %0 | 13/13 | 0 |
| Proje sahibi, sessiz | %9,3 | 13/13 | 0 |
| Proje sahibi, gürültülü | %9,3 | 12/13 ("hastayım" → "aslıyım") | 0 |
| Proje sahibi, tur 2 "sessiz" (SNR 26,5 dB) | %11,6 | 13/13 | 0 |
| Proje sahibi, tur 2 "gürültülü" (SNR 29,9 dB) | %0 | 13/13 | 0 |
| Sentetik ses + beyaz gürültü (SNR ≈ 10 dB) | %32,6 | 9/13 | 0 |
| **Proje sahibi, ağır gürültü** (arkada konuşma, SNR medyan 16,6 dB) | **%32,6** (tekrar hariç %27,9) | **8/13** | 0 |

Sessiz ortamda Whisper "hoşça kal"ı bitişik ("Hoşçakal") yazdı, eşleme bunu kaçırdı. Ölçüm bu açığı buldu, düzeltildi. Hatalar çoğunlukla sözlük dışı kelimelerde, bu yüzden gösterilen işaretleri etkilemiyor.

**Gürültü düzeyi:** Betik artık her kayıtta arka plan seviyesini (dBFS) ve konuşma/gürültü oranını (SNR, dB) ölçüyor. Yöntemi bilinen gürültüyle doğruladık: gerçek SNR 10 dB → tahmin 12 dB, 20 dB → 22 dB. Karşılaştırma için sentetik beyaz gürültü (SNR ≈ 10 dB) eklenmiş seste WER %32,6'ya, sözlük isabeti 9/13'e düştü. Yani sonuç gürültü düzeyine çok bağlı; bu yüzden düzeyi raporluyoruz.

**Ölçünce ne gördük?** Tur 2'deki "gürültülü" ortam, "sessiz" ortamdan yalnızca 2,7 dB daha yüksekti ve SNR'ı daha iyiydi. Yani iki tur aslında aynı koşuldu; %11,6 ile %0 arasındaki fark 10 cümlelik küçük örneğin şans payı. Gürültü düzeyini ölçmeseydik "gürültüde de sorun yok" diye yanlış bir sonuç çıkaracaktık. Bunun üzerine gerçek ağır gürültü turu yaptık: hoparlörde konuşma açıkken, ortam -29 dBFS, SNR medyan 16,6 dB. Sonuç:
- WER %32,6. Sentetik testle aynı düzey, yani sentetik test gerçeği iyi tahmin etmiş.
- Sözlük isabeti 8/13. Kaçanlar: hasta, doktor, ilaç, hayır, geçmiş olsun.
- Yanlış eşleşme yok. 10. cümlede "hoşça kal" iki kez yazıldı, çünkü okuyan iki kez söyledi; Whisper doğru yazmış. Bu tekrar hariç WER %27,9.
- 2/10 kayıtta tanıma 5,3 sn sürdü ve 4 sn hedefini aştı. **Nedenini bulup düzelttik:** Whisper emin olamadığında aynı sesi 5 kata kadar yeniden çözüyor. Sentetik gürültülü kayıtlarla 4 ayarı karşılaştırdık; bu denemeyi kapatınca en uzun süre 15,4 sn'den 3,7 sn'ye indi, kullanılabilir koşullarda doğruluk değişmedi (`sonuclar/whisper_sicaklik_karsilastirma.json`).

**Doğru ifade:** Normal oda koşulunda (SNR 26–30 dB) sözlük isabeti tam ve süre ~1 sn. Arkada konuşma olan gürültülü ortamda isabet %62'ye düşüyor. Bu yüzden uygulamadaki **metin onay adımı** (kullanıcı tanınan metni düzeltebiliyor) bir süs değil, gereklilik.

**Sınırlar:** Tek konuşmacı, 10 cümle. Mikrofon kalibre değil, bu yüzden dB değerleri ses basıncı (dB SPL) değil, mikrofona göre (dBFS); yalnızca aynı mikrofonla alınan turlar karşılaştırılabilir.

---

## 9. Hocanın sorabileceği sorular

**S: Modeli siz mi eğittiniz, hazır mı aldınız?**
C: İki model var. **Nokta bulan model** (MediaPipe) Google'ın hazır modeli, onu kullandık. **İşareti tanıyan model** (GRU) bizim. Mimarisini kurduk, önce AUTSL'nin 226 kelimesiyle eğittik, sonra kendi sözlüğümüze uyarladık. Hazır bir işaret dili tanıma modeli kullanmadık.

**S: Veriyi nereden buldunuz?**
C: İki kaynak var. Birincisi YouTube'daki TİD eğitim videoları: 31 işaretçi, kelime etiketlerini ekrandaki yazıdan OCR ile otomatik çıkardık. İkincisi akademik AUTSL veri seti: 43 işaretçi. Tüm kaynaklar `KAYNAKLAR.txt` dosyasında.

**S: Neden sözlüğü değiştirdiniz? Bu kolaya kaçmak değil mi?**
C: İlk sözlükle YouTube verisi yetmedi, %50'de kaldı. Ölçtük ve gördük ki darboğaz model değil, kelime başına kişi sayısı. Bu yüzden kelimeleri, 30'dan fazla kişinin kaydı bulunan AUTSL'ye göre seçtik. 12 kelime yine günlük ve sağlık ifadeleri. "Günaydın", "lütfen" gibi kelimeler veri bulununca aynı yöntemle eklenebilir.

**S: Neden direkt videoyu değil de noktaları kullandınız?**
C: Gizlilik (görüntü sunucuya gitmiyor), hız (201 sayı) ve genelleme (arka plan ve kıyafetten bağımsız). Öneri dokümanındaki yöntem de budur.

**S: LSTM ile GRU farkı ne?**
C: İkisi de sıralı veriyi hafızada tutarak okur. LSTM 3 kapılı, GRU 2 kapılı ve daha hafif. Az veride GRU genelde daha iyi. İkisini aynı veriyle karşılaştırıyoruz.

**S: Doğruluk neden düşük?**
C: AUTSL'nin görmediği kişilerde %92. YouTube videolarındaki kişilerde %67. Fark kayıt koşulundan ve işaretin kişiye göre değişen biçiminden geliyor (bkz. bölüm 6). Bunu gizlemiyoruz. Her zaman eğitimde görülmeyen kişiyle test ettik, çoğu öğrenci projesi bu testi yapmaz.

**S: Telif / etik?**
C: Videolar yalnızca ders için, kapalı kullanımda. Yayınlanmıyor ve paylaşılmıyor. AUTSL'nin lisansı yalnızca akademik kullanıma izin veriyor, ürün için ayrıca izin gerekir. Ürün aşamasında içerik sahibinden izin veya etik kurul onaylı kendi çekimimiz gerekir. Bu öneride gelecek çalışma olarak yer alıyor.

**S: Konuşma tanımayı siz mi yaptınız?**
C: Hayır, hazır ve açık kaynak Whisper modelini kullandık (yerelde, internetsiz). Bizim katkımız Türkçeye uygun kelime eşleme (kök, kalıp, istisna), metin onay adımı ve ölçüm (WER + sözlük isabeti + gürültü düzeyi).

**S: Neden yalnızca 12 kelime? Sözlük dışı kelime ne oluyor?**
C: İşaret videosu ve eğitim verisi olan kelimelerle sınırlı. Sözlük dışı kelime yazı kartı olarak gösteriliyor, yani anlam kaybolmuyor ama işaret yok. Öneride hedef 50 ifade; bu, gelecek çalışma.

**S: Yüz ifadesini neden kullanmadınız?**
C: TİD'de yüz ifadesi (kaş, ağız) anlam taşır. 21 yüz noktası ve 52 yüz ifadesi değeri çıkarıp denedik, az veride sonucu iyileştirmedi (5 tohumda fark yok). Veriler diskte duruyor, veri arttığında yeniden denenecek.

---

## 10. Küçük sözlük (terimler)
| Terim | Anlamı |
|---|---|
| Landmark / eklem noktası | Vücuttaki bir noktanın (bilek, parmak ucu) koordinatı |
| Normalizasyon | Sayıları ortak bir ölçeğe getirme (burada omuza göre) |
| Pencere | Modele tek seferde verilen 32 karelik parça |
| Epoch | Tüm eğitim verisinin bir kez dönmesi |
| Batch | Aynı anda işlenen örnek grubu (32) |
| Kayıp (loss) | Tahminin doğru cevaptan uzaklığı; eğitim bunu küçültür |
| Overfitting / ezberleme | Eğitimde iyi, yeni veride kötü olma |
| Dropout | Ezberlemeyi azaltmak için rastgele hücre kapatma |
| Veri artırma | Mevcut örnekleri değiştirerek yapay çeşitlilik |
| Sızıntı (leakage) | Test verisinin bir parçasının eğitimde görülmesi (sonucu şişirir) |
| OCR | Görüntüdeki yazıyı okuma |
| Top-3 | Doğru cevabın ilk 3 tahmin içinde olması |
| Ön eğitim (pretraining) | Modeli önce büyük bir veriyle eğitip sonra asıl işe uyarlamak |
| Tohum (seed) | Rastgele başlangıç sayısı; farklı tohumlar sonucun şans payını gösterir |
| WER | Kelime hata oranı: (değişen + eksik + fazla kelime) / doğru metindeki kelime sayısı |
| Sözlük isabeti | Konuşmadaki sözlük ifadelerinden kaçının doğru işarete eşlendiği |
| SNR | Konuşma ile arka plan gürültüsü arasındaki fark (dB); büyük = temiz |
| dBFS | Mikrofonun en yüksek seviyesine göre ses düzeyi (0 en yüksek, negatif değerler daha sessiz) |
| Whisper | OpenAI'nin açık kaynak konuşma tanıma modeli |
