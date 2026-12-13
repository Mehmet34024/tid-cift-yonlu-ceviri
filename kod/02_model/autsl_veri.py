"""AUTSL özniteliklerinden (autsl_ozellik.py çıktısı) sabit uzunluklu örnekler üretir.
Girdi : veri_bilgisi/autsl_indeks.csv + $TID_VERI/autsl_ozellik/<bolum>/<ornek>.npy  (316 öznitelik, 12,5 fps)
Çıktı : $TID_VERI/autsl_veriseti.npz   X:(N,T,316) float16, y:(N,) 0..225, kisi, bolum, ornek, siniflar(TR)
        $TID_VERI/autsl_ek_bizim.npz   AUTSL'de bizim sözlükle ortak 6 ifade (+ isteğe bağlı sözlük dışı örnekler -> isaret_yok);
                                       egit.py --ek-veri ile YALNIZCA eğitime eklenir.
Uzunluk: klip T'den kısaysa son kare tekrarlanır (veri_seti.py ile aynı); uzunsa en hareketli T karelik pencere alınır.
"""
import csv, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import veri_seti as vs

VERI, KOK, T = vs.VERI, vs.KOK, vs.T
# AUTSL TR adı -> bizim sınıf adı (yalnızca birebir aynı anlam; "nasil" ve "selam" belirsiz olduğu için YOK)
ESLESME = {"doktor": "doktor", "evet": "evet", "hasta": "hasta", "hayir": "hayir", "ozur_dilemek": "ozur_dilerim", "tesekkur": "tesekkur_ederim"}
DIGER_ADET = 600   # sözlük dışı AUTSL örneklerinden isaret_yok olarak eklenecek sayı (dengesizliği önlemek için sınırlı)

def sabitle(A):
    if len(A) < T:
        return np.concatenate([A, np.repeat(A[-1:], T - len(A), 0)]) if len(A) else np.zeros((T, A.shape[1]), A.dtype)
    if len(A) == T: return A
    h = vs.bilek_hizi(A, 12.5)
    b = int(np.argmax([h[i:i + T].mean() for i in range(len(A) - T + 1)]))
    return A[b:b + T]

if __name__ == "__main__":
    satir = list(csv.DictReader(open(os.path.join(KOK, "veri_bilgisi", "autsl_indeks.csv"), encoding="utf-8-sig")))
    sin_ad = {}
    X, y, kisi, bolum, ornek = [], [], [], [], []
    for r in satir:
        A = np.load(os.path.join(VERI, "autsl_ozellik", r["bolum"], r["ornek"] + ".npy"))
        X.append(sabitle(A).astype(np.float16)); y.append(int(r["sinif_id"])); kisi.append(r["kisi"]); bolum.append(r["bolum"]); ornek.append(r["ornek"])
        sin_ad[int(r["sinif_id"])] = r["tr"]
    X, y, kisi, bolum = np.array(X), np.array(y), np.array(kisi), np.array(bolum)
    siniflar = np.array([sin_ad.get(i, f"sinif_{i}") for i in range(226)])
    np.savez_compressed(os.path.join(VERI, "autsl_veriseti.npz"), X=X, y=y, kisi=kisi, bolum=bolum, ornek=np.array(ornek), siniflar=siniflar)
    print("autsl_veriseti:", X.shape, "| kişi", len(set(kisi)), "| bölüm", {b: int((bolum == b).sum()) for b in ("train", "val", "test")})
    # bizim sözlükle ortak ifadeler (+ sözlük dışı -> isaret_yok)
    ad2id = {a: i for i, a in enumerate(siniflar)}
    ek = [(i, ESLESME[siniflar[c]]) for i, c in enumerate(y) if siniflar[c] in ESLESME]
    rng = np.random.RandomState(0)
    diger = [i for i, c in enumerate(y) if siniflar[c] not in ESLESME and siniflar[c] not in ("nasil", "selam")]
    ek += [(i, "isaret_yok") for i in rng.choice(diger, DIGER_ADET, replace=False)]
    idx = np.array([i for i, _ in ek])
    np.savez_compressed(os.path.join(VERI, "autsl_ek_bizim.npz"), X=X[idx].astype(np.float32), y=np.array([vs.SINIFLAR.index(e) for _, e in ek]),
                        grup=np.array(["autsl_" + k for k in kisi[idx]]), segment=np.array(["autsl__" + ornek[i] for i in idx]), siniflar=np.array(vs.SINIFLAR))
    from collections import Counter
    print("autsl_ek_bizim:", len(idx), "örnek", dict(Counter(e for _, e in ek)))
