"""Öznitelik dizilerinden sabit uzunluklu pencereler (+ 'isaret_yok' sınıfı) üretir.
Girdi : veri_bilgisi/segmentler.csv, veri_bilgisi/ozellik_indeks.csv, $TID_VERI/ozellik/*.npy
Çıktı : $TID_VERI/veriseti.npz  (X:(N,T,201), y, grup(kişi/hesap), segment)
Sürüm: VERI_SURUM ortam değişkeni ya da "--surum v2" -> ozellik_v2/ + ozellik_indeks_v2.csv -> veriseti_v2.npz (316 öznitelik, bkz. ozellik_cikar_v2.py)
Pencere: T=32 kare (~2,6 sn @12,5 fps), adım 6. Aynı segmentin pencereleri asla hem eğitim hem teste girmez (egit.py segment/kişi bazlı ayırır).
"""
import csv, os, sys
import numpy as np

VERI = os.environ.get("TID_VERI", r"C:\TID_proje")
KOK = os.path.join(os.path.dirname(__file__), "..", "..")
T, ADIM, EL_ESIK = 32, 6, 0.3
SURUM = os.environ.get("VERI_SURUM", "v2")   # varsayılan v2 (12,5 fps ızgara + yedek el); eski: --surum v1
if "--surum" in sys.argv:
    _i = sys.argv.index("--surum"); SURUM = sys.argv[_i + 1]; del sys.argv[_i:_i + 2]
EK = "" if SURUM == "v1" else "_" + SURUM
OZ_KLASOR, OZ_INDEKS, CIKTI_NPZ = "ozellik" + EK, "ozellik_indeks" + EK + ".csv", "veriseti" + EK + ".npz"
IFADELER = ["merhaba", "gunaydin", "tesekkur_ederim", "ozur_dilerim", "lutfen", "evet", "hayir", "nasilsin", "adim_isim", "hasta", "agri", "doktor"]
SINIFLAR = IFADELER + ["isaret_yok"]

def grup(kisi):  # aynı hesaptan farklı kıyafetli kişiler tek grup (sızıntıyı önlemek için)
    return "hesap_bir_isaret_bir_dunya" if kisi.split("_")[1] in ("M", "Q", "R") else kisi

def pencereler(X):
    n = len(X)
    if n < T:
        return [np.concatenate([X, np.repeat(X[-1:], T - n, 0)])]
    return [X[i:i + T] for i in range(0, n - T + 1, ADIM)]

def el_orani(W):
    """El algılama oranı, elin kalkık olduğu (işaret yapılan) karelerde ölçülür.
    Eller aşağıda/kadraj dışındayken el bulunamaması normaldir; eskiden bu kareler de paydaya giriyordu ve kısa sözlük klipleri
    (tid_merhaba, sts_hasta, dikey videolar) haksız yere eleniyordu. Kalkık kare azsa (< T/4) eski ölçüt: tüm kareler."""
    el = np.abs(W[:, 75:201]).sum(1) > 0   # yalnızca el sütunları (v2'de sonrasında yüz var)
    y = lambda i: W[:, i * 3 + 1]
    kalca = (y(23) + y(24)) / 2
    kalkik = (y(15) < kalca - 0.35) | (y(16) < kalca - 0.35)
    return float(el[kalkik].mean()) if kalkik.sum() >= T // 4 else float(el.mean())

def dinleniyor(W):  # iki bilek de kalça hizasına yakın/altında = eller aşağıda (işaret yok)
    y = lambda i: W[:, i * 3 + 1]
    kalca = (y(23) + y(24)) / 2
    return bool(np.all(y(15) > kalca - 0.35) and np.all(y(16) > kalca - 0.35))

# ---- Hareket tabanlı pencere seçimi (etiket temizliği) ----
# Sorun: uzun segmentlerde (OCR/konuşma aralığı 7-36 sn) pencerelerin çoğu açıklama/geçiş/bekleme; hepsi ifade etiketi alıyordu.
# Çözüm: kare başına bilek hızı (beden 15/16, omuz genişliği/sn; el kaybolsa da var) -> yumuşat -> pencere puanı = ort. hız.
# Segment başına en hareketli, en fazla %50 örtüşen K pencere seçilir. "El kalkık" ölçütü ayırt etmiyor (oturan/konuşan eğitmende 1,0), kullanılmadı.
HIZ_MIN = 0.5            # seçilen pencerenin ort. hızı bunun altındaysa işaret yok sayılır (ölçüm: segment medyanı 0,5-3,5)
K_MAX, YUMUSAT = 6, 5    # uzun segmentten en fazla 6 pencere (tek segmentin veri setini domine etmesini önler)

def bilek_hizi(A, fps):
    w = lambda i: A[:, i * 3:i * 3 + 2]
    h = (np.linalg.norm(np.diff(w(15), axis=0), axis=1) + np.linalg.norm(np.diff(w(16), axis=0), axis=1)) * fps
    h = np.concatenate([h[:1], h])
    h = np.array([np.median(h[max(0, i - 1):i + 2]) for i in range(len(h))])   # tekil sıçramaları (yanlış nokta) bastır
    return np.convolve(h, np.ones(YUMUSAT) / YUMUSAT, mode="same")

def hareket_pencereleri(A, fps, el_kontrol=False):
    """(secilen [(W, puan)], dinlenme [W], en_iyi_puan)
    el_kontrol: sözlük ifadelerinde el eşiğini geçemeyen pencere SEÇİM SIRASINDA atlanır (sonraki en hareketli denenir).
    Neden: el kaybolunca bilek noktası titreyip yapay hız üretiyor; eskiden en "hızlı" ama elsiz pencere seçilip sonra
    eleniyordu ve eli görünen iyi pencerelere sıra gelmiyordu (ör. ek2_lutfen_tesekkur_rica)."""
    n, h = len(A), bilek_hizi(A, fps)
    if n <= T:   # kısa klip: tek pencere, sona son kare tekrarı
        W = np.concatenate([A, np.repeat(A[-1:], T - n, 0)]) if n < T else A
        return ([(W, float(h.mean()))] if h.mean() >= HIZ_MIN else []), [], float(h.mean())
    bas = list(range(0, n - T + 1, 2))
    puan = np.array([h[b:b + T].mean() for b in bas])
    k = int(np.clip(round(n / (2 * T)), 1, K_MAX))
    secilen, kullanilan = [], []
    for j in np.argsort(-puan):
        if len(secilen) == k or puan[j] < HIZ_MIN:
            break
        if el_kontrol and el_orani(A[bas[j]:bas[j] + T]) < EL_ESIK:
            continue
        if all(abs(bas[j] - b) >= T // 2 for b in kullanilan):
            secilen.append((A[bas[j]:bas[j] + T], float(puan[j]))); kullanilan.append(bas[j])
    dinlenme = [A[b:b + T] for b, p in zip(bas[::T // 2], puan[::T // 2]) if p < HIZ_MIN * 0.6 and dinleniyor(A[b:b + T])]
    return secilen, dinlenme, float(puan.max())

def uret_hareket():
    seg = {}
    for dosya in ("segmentler.csv", "diger_segmentler.csv"):
        for r in csv.DictReader(open(os.path.join(KOK, "veri_bilgisi", dosya), encoding="utf-8-sig")):
            seg[(r["ifade"], r["video"], f'{float(r["baslangic_sn"]):.1f}')] = r
    X, y, g, s, rapor = [], [], [], [], []
    for r in csv.DictReader(open(os.path.join(KOK, "veri_bilgisi", OZ_INDEKS), encoding="utf-8-sig")):
        if (r["ifade"], r["video"], r["dosya"].rsplit("__", 1)[1][:-4]) not in seg or r["ifade"] not in IFADELER + ["diger"]:
            continue
        A = np.load(os.path.join(VERI, OZ_KLASOR, r["dosya"]))
        secilen, dinlenme, en_iyi = hareket_pencereleri(A, float(r["etkin_fps"]), el_kontrol=r["ifade"] != "diger")
        if r["ifade"] == "diger":   # sözlük dışı işaret -> reddetme sınıfı (yalnızca hareketli kısmı)
            etiketli = [(W, "isaret_yok") for W, _ in secilen]
        else:
            etiketli = [(W, r["ifade"]) for W, _ in secilen if el_orani(W) >= EL_ESIK]
            rapor.append((r["dosya"], r["ifade"], r["kisi"], len(A), len(etiketli), f"{en_iyi:.2f}", f'{float(r["el_dolu_orani"]):.2f}'))
        etiketli += [(W, "isaret_yok") for W in dinlenme[:2]]
        for W, e in etiketli:
            X.append(W); y.append(SINIFLAR.index(e)); g.append(grup(r["kisi"])); s.append(r["dosya"])
    with open(os.path.join(KOK, "veri_bilgisi", "pencere_raporu.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f); w.writerow(["dosya", "ifade", "kisi", "kare", "secilen_pencere", "en_iyi_hiz", "el_dolu"]); w.writerows(sorted(rapor, key=lambda x: (x[4], float(x[5]))))
    np.savez_compressed(os.path.join(VERI, CIKTI_NPZ), X=np.array(X, np.float32), y=np.array(y), grup=np.array(g), segment=np.array(s), siniflar=np.array(SINIFLAR))
    return np.array(y), np.array(g), rapor

def uret():
    seg = set()
    for dosya in ("segmentler.csv", "diger_segmentler.csv"):
        seg |= {(r["ifade"], r["video"], f'{float(r["baslangic_sn"]):.1f}') for r in csv.DictReader(open(os.path.join(KOK, "veri_bilgisi", dosya), encoding="utf-8-sig"))}
    X, y, g, s = [], [], [], []
    for r in csv.DictReader(open(os.path.join(KOK, "veri_bilgisi", OZ_INDEKS), encoding="utf-8-sig")):
        if (r["ifade"], r["video"], r["dosya"].rsplit("__", 1)[1][:-4]) not in seg or r["ifade"] not in IFADELER + ["diger"]:
            continue
        A = np.load(os.path.join(VERI, OZ_KLASOR, r["dosya"]))
        for W in pencereler(A):
            if r["ifade"] == "diger" or dinleniyor(W):   # sözlük dışı işaret veya dinlenme -> reddetme sınıfı
                etiket = "isaret_yok"
            elif el_orani(W) >= EL_ESIK:
                etiket = r["ifade"]
            else:
                continue
            X.append(W); y.append(SINIFLAR.index(etiket)); g.append(grup(r["kisi"])); s.append(r["dosya"])
    np.savez_compressed(os.path.join(VERI, CIKTI_NPZ), X=np.array(X, np.float32), y=np.array(y), grup=np.array(g), segment=np.array(s), siniflar=np.array(SINIFLAR))
    return np.array(y), np.array(g)

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "kaygan":   # eski yöntem: tüm segment boyunca kayan pencere
        y, g = uret()
    else:
        y, g, rapor = uret_hareket()
        bos = [x for x in rapor if x[4] == 0]
        print(f"segment {len(rapor)} | pencere seçilemeyen {len(bos)} (rapor: veri_bilgisi/pencere_raporu.csv)")
    print("toplam pencere", len(y))
    for i, c in enumerate(SINIFLAR):
        print(f"{c:16s} pencere={int((y == i).sum()):4d} grup={len(set(g[y == i]))}")
