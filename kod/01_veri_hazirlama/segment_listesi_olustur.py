"""OCR CSV'lerinden sözlük ifadelerinin (video, başlangıç, bitiş, kişi) listesini üretir.
Çıktı: veri_bilgisi/segmentler.csv  (proje klasöründe, küçük metin dosyası)
"""
import csv, glob, os, re

VERI = os.environ.get("TID_VERI", r"C:\TID_proje")
CIKTI = os.path.join(os.path.dirname(__file__), "..", "..", "veri_bilgisi", "segmentler.csv")
KISI = {"titivi": "kisi_A_titivi", "ego": "kisi_B_ego", "ezgi": "kisi_C_ezgi", "gelistirkendini": "kisi_D_gelistirkendini",
        "isaretlerindili": "kisi_E_isaretlerindili", "cuneyt": "kisi_F_cuneyt",
        "ek_safaderin_ad_soyad": "kisi_G_safaderin", "ek_short_karsilikli_tanisma": "kisi_H_gamze",
        "ek_short_merhaba_gunaydin_nasilsin": "kisi_I_atatürk_odasi", "ek_short_merhaba_hosgeldin_nasilsin": "kisi_J_beyaz_onluk",
        "ek_short_tanisma_hizli": "kisi_K_sibel", "ek_short_tid101_nasilsin": "kisi_L_hadi",
        "ek_short_gunaydin_a": "kisi_M_bir_isaret_bir_dunya", "ek_short_gunaydin_b": "kisi_N_dijitaleller",
        "ek2_evet_hayir_sozluk": "kisi_P_sarisin_sozluk", "ek2_lutfen_tesekkur_rica": "kisi_I_atatürk_odasi",
        "ek2_evet_cuneyt": "kisi_F_cuneyt", "ek2_evet_egitimi": "kisi_O_siyah_fon", "ek2_ozur_egitimi": "kisi_O_siyah_fon",
        "ek2_evet_short_a": "kisi_M_bir_isaret_bir_dunya", "ek2_hayir_short": "kisi_Q_bir_isaret_bir_dunya_2",
        "ek2_ozur_short_a": "kisi_R_bir_isaret_bir_dunya_3", "ek2_ozur_pismanlik": "kisi_S_sakalli",
        "ek3_doktor_sarki": "kisi_T_uzun_sac", "ek3_eczane_doktor_recete": "kisi_E_isaretlerindili",
        "ek3_saglik_terimleri1": "kisi_U_basortulu_siyah_fon", "ek3_saglik_terimleri3": "kisi_U_basortulu_siyah_fon",
        "ek3_gun88_hasta": "kisi_V_gun88", "ek3_hastane_saglik_ahmet": "kisi_W_ahmet_tombul"}
def kisi_bul(video):
    return KISI.get(video) or KISI.get(video.split("_")[0]) or "kisi_?_" + video
# ifade -> (OCR metninde aranacak ASCII kalıplar)
SOZLUK = {
    "merhaba": ["MERHABA"], "gunaydin": ["GUNAYDIN"], "tesekkur_ederim": ["TESEKKUR"],
    "ozur_dilerim": ["OZUR DIL", "DILERIM"], "lutfen": ["LUTFEN"], "evet": ["EVET"], "hayir": ["HAYIR"],
    "nasilsin": ["NASILSIN"], "adim_isim": ["ISIM", "ADIM", "ADIN NE"], "hasta": [r"\bHASTA\b"], "agri": ["AGRI"], "doktor": ["DOKTOR"],
}
TR = str.maketrans("çÇğĞıİöÖşŞüÜ", "cCgGiIoOsSuU")
def norm(s): return re.sub(r"[^A-Z ]", "", s.translate(TR).upper().replace("#", " ")).strip()

YASAK = ("TURK", "ISARET", "DIL", "TITI", "TITIY", "AKADEMI", "TURKCELL", "DALYAN", "AHMET", "EGO", "HAREKETLI", "SOZLUK", "CUMLE", "DIJITAL", "SAFA", "DERIN", "KANAL", "ABONE")
# ETİKET TEMİZLİĞİ (gözle kontrolde bulundu): OCR yazısı ifadenin TAM karşılığı olmalı. Eski kural (<=3 kelime, kalıp içeriyor)
# "Başağrısı", "Hepinize merhaba", "Merhaba, benim adım Ece", "Benim adım Sibel" gibi bileşik/cümle yazılarını da alıyordu.
TAM = {"merhaba": {"MERHABA"}, "gunaydin": {"GUNAYDIN"}, "tesekkur_ederim": {"TESEKKUR", "TESEKKUREDERIM", "TESEKKURETMEK", "TESEKKURLER"},
       "ozur_dilerim": {"OZURDILERIM", "OZURDILEMEK", "DILERIM"}, "lutfen": {"LUTFEN"}, "evet": {"EVET"}, "hayir": {"HAYIR"},
       "nasilsin": {"NASILSIN"}, "adim_isim": {"ISIM", "ADIM", "AD", "ADINNE", "SENINADINNE", "ADISIM"}, "hasta": {"HASTA"}, "agri": {"AGRI"}, "doktor": {"DOKTOR"}}
# Aynı anda ekranda başka BÜYÜK bir kelime varsa (ör. "HASTA" + alt satırda "KABUL") yazı bileşik terimdir -> alınmaz.
# İfadenin kendi ikinci satırı (EDERİM, DİLERİM...) ve logo/kanal yazıları (YASAK) çakışma sayılmaz.
# "NE DEMEK?"/"YA DA" ifadeden bağımsız soru/bağlaç yazısı. Hiç büyük harf içermeyen kutular OCR çöpü (ör. "obibu", kareden kareye değişiyor).
EK_SATIR = {"EDERIM", "DILERIM", "DILEMEK", "ETMEK", "NE", "SENIN", "ADIN", "NEDEMEK", "NE DEMEK", "YA DA", "YADA"}
satir = []
for f in sorted(glob.glob(os.path.join(VERI, "ocr", "*.csv"))):
    video = os.path.basename(f)[:-4]
    kisi = kisi_bul(video)
    esik = 20 if video.startswith("ek") else 60  # kısa dikey videolarda altyazı küçük
    kutu = [r for r in csv.DictReader(open(f, encoding="utf-8-sig")) if int(r["yukseklik_px"]) >= esik and float(r["guven"]) >= 0.8]
    for r in kutu:
        n = norm(r["yazi"])
        eslesen = [i for i, kal in SOZLUK.items() if any(re.search(k, n) for k in kal)]
        if len(eslesen) != 1 or n.replace(" ", "") not in TAM[eslesen[0]]:
            continue
        b, e = float(r["baslangic_sn"]), float(r["bitis_sn"])
        cakisan = [o["yazi"] for o in kutu if o is not r and float(o["baslangic_sn"]) < e and float(o["bitis_sn"]) > b
                   and norm(o["yazi"]).replace(" ", "") not in TAM[eslesen[0]] and norm(o["yazi"]) not in EK_SATIR
                   and not any(y in norm(o["yazi"]) for y in YASAK) and len(norm(o["yazi"])) >= 2
                   and any(ch.isupper() for ch in o["yazi"])]
        if cakisan:
            print(f"  bileşik/çakışan yazı, alınmadı: {eslesen[0]} {video} {b}-{e} '{r['yazi']}' + {cakisan[:3]}")
            continue
        satir.append((eslesen[0], video, kisi, r["baslangic_sn"], r["bitis_sn"], r["yazi"]))
# Tek kelimelik videolar: etiket yok, video başlığı ifadeyi veriyor (intro/outro ve baş/son kırpıldı)
MANUEL = [("doktor", "cuneyt_doktor", 5, 28), ("gunaydin", "ek_short_gunaydin_a", 2, 10),
          ("evet", "ek2_evet_cuneyt", 5, 31), ("evet", "ek2_evet_egitimi", 0.3, 3.8), ("evet", "ek2_evet_short_a", 0.3, 3.8),
          ("hayir", "ek2_hayir_short", 0.3, 2.0), ("ozur_dilerim", "ek2_ozur_egitimi", 0.3, 4.0),
          ("ozur_dilerim", "ek2_ozur_pismanlik", 0.5, 8.5), ("ozur_dilerim", "ek2_ozur_short_a", 0.3, 2.0)]
for ifade, video, b, e in MANUEL:
    satir.append((ifade, video, kisi_bul(video), str(b), str(e), "(etiket yok; video başlığı)"))
# Uzun dersler: etiket = YouTube Türkçe otomatik KONUŞMA altyazısı (tr-orig, kelime zamanlı); eğitmen kelimeyi söylerken işaret ediyor.
# Aralıklar altyazı kümelerinden seçildi ve kare şeritleriyle gözle kontrol edildi (işaretçi aktif). Başka ifadeyle karışan yerler alınmadı
# (KOMEK lütfen 643-653: "teşekkür ederim" ile iç içe; Bilgehaneler lütfen: cümle içinde; hayır 81: "hayırlısını versin").
# KOMEK ve Bilgehaneler eğitmenleri aynı kurum (Konya) ve benzer -> aynı kişi olma ihtimaline karşı tek grup.
KONUSMA = [("gunaydin", "komek_02_iletisim", 56, 66), ("gunaydin", "komek_02_iletisim", 282, 289),
           ("nasilsin", "komek_02_iletisim", 155, 170), ("tesekkur_ederim", "komek_02_iletisim", 210, 226),
           ("adim_isim", "komek_02_iletisim", 339, 360), ("merhaba", "komek_02_iletisim", 369, 382),
           ("gunaydin", "bilgehaneler_27_iletisim", 385, 398), ("merhaba", "bilgehaneler_27_iletisim", 630, 634),
           ("nasilsin", "bilgehaneler_27_iletisim", 636, 641), ("adim_isim", "bilgehaneler_27_iletisim", 746, 762),
           ("tesekkur_ederim", "bilgehaneler_27_iletisim", 866, 880)]
for ifade, video, b, e in KONUSMA:
    satir.append((ifade, video, "kisi_Z3_konya_komek_bilgehaneler", str(b), str(e), "(konuşma altyazısı)"))
# Ezgi Tutkun dersleri (liste C:\TID_proje\ids8.txt): ekranda kelime listesi var ama okunan kelime işaretlenmiyor.
# Zaman: 30/35 konuşma altyazısı; 34/44 ses enerjisi patlamaları (ders 30'da altyazıyla 12/12 aynı zaman) + açıklamadaki kelime sırası
# + komşu kelime işaretleri (ör. 44 elveda = el sallama) ; her aralık sözlük klipleriyle (tid_/sts_) kare şeridinde gözle karşılaştırıldı.
# 35 ağrı: pençe el çene önünde aç-kapa ("açıp kapatıyoruz"); 35 doktor: nabız (102,5-105) ve steteskop (105,5-111) varyantları ayrı.
# 34 evet ve 44 evet aynı biçim (iki avuç yukarı); "baş/karın ağrısı" gibi bileşikler alınmadı.
EZGI = [("doktor", "ezgi_30_meslekler", 11.5, 14.6), ("agri", "ezgi_35_saglik", 66.5, 71.0),
        ("doktor", "ezgi_35_saglik", 102.4, 105.0), ("doktor", "ezgi_35_saglik", 105.4, 111.0),
        ("evet", "ezgi_34_zit_anlamlilar", 8.9, 9.9), ("hayir", "ezgi_34_zit_anlamlilar", 9.9, 11.5),
        ("hasta", "ezgi_34_zit_anlamlilar", 324.3, 327.8), ("evet", "ezgi_44_kisa_ifadeler", 83.5, 85.1),
        ("hayir", "ezgi_44_kisa_ifadeler", 99.0, 100.9), ("lutfen", "ezgi_44_kisa_ifadeler", 149.3, 151.0)]
for ifade, video, b, e in EZGI:
    satir.append((ifade, video, kisi_bul(video), str(b), str(e), "(Ezgi dersi: konuşma/ses + sıra + gözle)"))
# Güncel TİD Sözlüğü (tidsozluk.aile.gov.tr) tek kelimelik klipleri: raw/tid_<ifade>_<no>-<değişke>.mp4, klibin tamamı = ifade.
# Sözlükte birkaç işaretçi var; kişi ayrımında sızıntı olmasın diye hepsi tek grup sayılır.
import cv2
# SpreadTheSign (tr.tr) klipleri: raw/sts_<ifade>_<video id>.mp4, aynı kural; tek grup kisi_Y_spreadthesign.
# sts_adim_isim_318328 ("ad") ile 318329 ("isim") kare kare aynı (ölçüldü) -> biri alınmaz.
# YouTube tek kelime/video kanalları (Kaynak 6, liste C:\TID_proje\ids5.txt): raw/<önek><ifade>_<youtube id>.mp4, etiket = başlık.
# Gruplar kanal kimliğine göre (info.json) eski kayıtlarla eşlendi: yt1 = ek2_evet_hayir_sozluk kanalı, yt2 = Cüneyt,
# yt3ide = siyah fonlu "İşaret Dili Eğitim"/"isaret dili eğitimi" kanalları (ek2_evet/ozur_egitimi ile aynı grup).
# (önek, kişi grubu, açıklama, baştan kırpma sn, sondan kırpma sn)
# yt2: kırmızı "Hareketli Sözlük" girişi ilk ~3,3 sn, çıkışı son ~3,7 sn (18 videoda ölçüldü).
SOZLUK_KLIP = [("tid_", "kisi_X_tidsozluk", "(TİD Sözlüğü maddesi)", 0, 0),
               ("sts_", "kisi_Y_spreadthesign", "(SpreadTheSign maddesi)", 0, 0),
               ("yt1_", "kisi_P_sarisin_sozluk", "(YouTube başlığı)", 0, 0),
               ("yt2_", "kisi_F_cuneyt", "(YouTube başlığı)", 4.0, 4.2),
               ("yt3ide_", "kisi_O_siyah_fon", "(YouTube başlığı)", 0.3, 0.3),
               ("yt3keg_", "kisi_Z1_konusan_eller", "(YouTube başlığı)", 0, 0),
               ("yt3yaz_", "kisi_Z2_mesut_yazici", "(YouTube başlığı)", 0, 0),
               # Kaynak 8 (liste C:\TID_proje\ids7.txt): yeni kanallar, kişi kontrolü küçük resim + kare şeridiyle (sheet_yt4.png)
               ("yt4eng_", "kisi_Z4_engelsiz_egitim", "(YouTube başlığı)", 0, 0),
               ("yt4ieef_", "kisi_Z5_ieef", "(YouTube başlığı)", 0, 0),
               ("yt4adu_", "kisi_Z6_isaret_adu", "(YouTube başlığı)", 0, 0),
               ("yt4soz2_", "kisi_Z7_sozluk2_kizil", "(YouTube başlığı)", 0, 0),
               # yt4khu: jenerik ilk 9,9 sn, kapanış (reklam + abone kartı) son 5,1 sn (iki videoda sahne geçişiyle ölçüldü)
               ("yt4khu_", "kisi_Z8_beyaz_ceket", "(YouTube başlığı)", 10.0, 5.2),
               # yt4ide2: yt3ide ile aynı siyah fon biçimi ama farklı (koyu saçlı) kadın(lar); sızıntı olmasın diye kendi içinde tek grup
               ("yt4ide2_", "kisi_Z9_siyah_fon_2", "(YouTube başlığı)", 0.3, 0.3)]
KLIP_KOPYA = {"sts_adim_isim_318328"}
for onek, grup, aciklama, kb, ks in SOZLUK_KLIP:
    for f in sorted(glob.glob(os.path.join(VERI, "raw", onek + "*.mp4"))):
        # YouTube kimliği "_" içerebilir (ör. mh_0XHG3tQU) -> son "_"tan bölmek yerine sözlük anahtarıyla önek eşleşmesi
        video = os.path.basename(f)[:-4]; kalan = video[len(onek):]
        ifade = next((i for i in sorted(SOZLUK, key=len, reverse=True) if kalan.startswith(i + "_")), None)
        if video in KLIP_KOPYA:
            continue
        c = cv2.VideoCapture(f); sure = c.get(cv2.CAP_PROP_FRAME_COUNT) / (c.get(cv2.CAP_PROP_FPS) or 25); c.release()
        if ifade in SOZLUK:
            satir.append((ifade, video, grup, f"{kb:.2f}", f"{sure - ks:.2f}", aciklama))
# Önizleme ile gözle kontrolde işaretçi içermediği görülen segmentler (ör. kapanış ekranı) dışlanır
DISLA = {("tesekkur_ederim", "ezgi_26_selamlasma"),   # "İzlediğiniz için teşekkür ederim" bitiş kartı, işaretçi yok
         ("agri", "yt2_agri_zsCaxZ4WpvA")}             # başlık "Ağrı ( il )": Ağrı İLİ işareti (dağ biçimi), acı/ağrı değil (pencere_serit.py ile görüldü)
satir = [x for x in satir if (x[0], x[1]) not in DISLA]
satir = sorted(set(satir))
os.makedirs(os.path.dirname(CIKTI), exist_ok=True)
with open(CIKTI, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["ifade", "video", "kisi", "baslangic_sn", "bitis_sn", "ocr_yazi"]); w.writerows(satir)
from collections import defaultdict
oz = defaultdict(lambda: [0, set(), 0.0])
for i, v, k, b, s, _ in satir:
    oz[i][0] += 1; oz[i][1].add(k); oz[i][2] += float(s) - float(b)
for i in SOZLUK:
    n, kk, sn = oz[i]; print(f"{i:16s} segment={n:2d} kisi={len(kk)} toplam_sn={sn:.0f}")

# ---- Sözlük DIŞI işaretler (ekran yazısıyla etiketli) -> 'isaret_yok' reddetme sınıfı için ----
diger = []
for f in sorted(glob.glob(os.path.join(VERI, "ocr", "*.csv"))):
    video = os.path.basename(f)[:-4]
    esik = 20 if video.startswith("ek") else 60
    sayac = 0
    for r in csv.DictReader(open(f, encoding="utf-8-sig")):
        n = norm(r["yazi"])
        harf = n.replace(" ", "")
        if int(r["yukseklik_px"]) < esik or float(r["guven"]) < 0.85 or len(harf) < 4 or len(n.split()) > 2:
            continue
        if any(re.search(k, n) for kal in SOZLUK.values() for k in kal) or any(y in n for y in YASAK):
            continue
        b, e = float(r["baslangic_sn"]), float(r["bitis_sn"])
        if e - b < 2 or sayac >= 6:
            continue
        diger.append(("diger", video, kisi_bul(video), str(b), str(min(e, b + 6)), r["yazi"])); sayac += 1
with open(os.path.join(os.path.dirname(CIKTI), "diger_segmentler.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["ifade", "video", "kisi", "baslangic_sn", "bitis_sn", "ocr_yazi"]); w.writerows(diger)
print("sozluk disi segment:", len(diger), "| kisi:", len({d[2] for d in diger}))
