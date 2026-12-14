"""Sözlük 2 (AUTSL'ye kaydırılmış sözlük) veri setleri.
Sözlük 2 (12 ifade + isaret_yok): AUTSL'de de olan 7 eski ifade + AUTSL'den 5 yeni ifade (Mehmet'in seçimi, 13.12.2026).
Çıktılar ($TID_VERI):
  veriseti_s2.npz      kendi verimiz (veriseti_v2.npz) yeni etiketlerle; çıkan 5 ifade (günaydın, lütfen, adım, ağrı, nasılsın) -> isaret_yok
  autsl_s2_egitim.npz  AUTSL train+val bölümü: 12 ifade + sözlük dışı AUTSL örnekleri (isaret_yok)  -> egit.py --ek-veri
  autsl_s2_test.npz    AUTSL test bölümü (6 görülmeyen kişi), aynı kurallarla               -> egit.py --ek-test
Kullanım: python autsl_sozluk.py          (sözlük 2)
          python autsl_sozluk.py s3       (sözlük 3: 24 ifade; çıktılar veriseti_s3.npz, autsl_s3_*.npz)
"""
import os
from collections import Counter
import numpy as np

VERI = os.environ.get("TID_VERI", r"C:\TID_proje")
SINIFLAR_S2 = ["merhaba", "tesekkur_ederim", "ozur_dilerim", "evet", "hayir", "hasta", "doktor",
               "yardim", "tamam", "hoscakal", "gecmis_olsun", "ilac", "isaret_yok"]
# AUTSL TR adı -> sözlük 2 sınıfı (selam = merhaba: gözle + model ölçümüyle doğrulandı, DEVIR.txt "KAYNAK 2")
AUTSL_ESLESME = {"selam": "merhaba", "tesekkur": "tesekkur_ederim", "ozur_dilemek": "ozur_dilerim", "evet": "evet", "hayir": "hayir",
                 "hasta": "hasta", "doktor": "doktor", "yardim": "yardim", "tamam": "tamam", "hoscakal": "hoscakal",
                 "gecmis_olsun": "gecmis_olsun", "ilac": "ilac"}
# kendi verimiz: eski sınıf adı -> sözlük 2 (listede olmayan eski ifadeler sözlük dışı işaret = isaret_yok)
BIZIM_ESLESME = {"merhaba": "merhaba", "tesekkur_ederim": "tesekkur_ederim", "ozur_dilerim": "ozur_dilerim", "evet": "evet",
                 "hayir": "hayir", "hasta": "hasta", "doktor": "doktor", "isaret_yok": "isaret_yok"}
# Sözlük 3 (14.12.2026): sözlük 2 + AUTSL'de ayırt edilmesi kolay (226 sınıflı testte val+test >= 0,86) 12 iletişim/sağlık ifadesi.
EK_S3 = {"hastane": "hastane", "eczane": "eczane", "tuvalet": "tuvalet", "acikmak": "acikmak", "yorgun": "yorgun",
         "beklemek": "beklemek", "anne": "anne", "baba": "baba", "afiyet_olsun": "afiyet_olsun", "memnun_olmak": "memnun_olmak",
         "nerede": "nerede", "kaza": "kaza"}
SOZLUK = "s3" if len(__import__("sys").argv) > 1 and __import__("sys").argv[1] == "s3" else "s2"
if SOZLUK == "s3":
    AUTSL_ESLESME = {**AUTSL_ESLESME, **EK_S3}
    SINIFLAR_S2 = SINIFLAR_S2[:-1] + list(EK_S3.values()) + ["isaret_yok"]
ISARET_YOK_ADET = {"egitim": 600, "test": 150}   # sözlük dışı AUTSL örneği sayısı (sınıf başına ~125 / ~16 ile dengeli kalsın)

def autsl_parca(D, bolumler, adet, rng):
    sin, y, bolum = list(D["siniflar"]), D["y"], D["bolum"]
    icinde = np.isin(bolum, bolumler)
    hedef = [i for i in np.where(icinde)[0] if sin[y[i]] in AUTSL_ESLESME]
    diger = [i for i in np.where(icinde)[0] if sin[y[i]] not in AUTSL_ESLESME]
    diger = list(rng.choice(diger, adet, replace=False))
    idx = np.array(hedef + diger)
    etiket = np.array([SINIFLAR_S2.index(AUTSL_ESLESME[sin[y[i]]]) for i in hedef] + [SINIFLAR_S2.index("isaret_yok")] * len(diger))
    return dict(X=D["X"][idx].astype(np.float32), y=etiket, grup=np.array(["autsl_" + k for k in D["kisi"][idx]]),
                segment=np.array(["autsl__" + o for o in D["ornek"][idx]]), siniflar=np.array(SINIFLAR_S2))

if __name__ == "__main__":
    rng = np.random.RandomState(0)
    # 1) kendi verimiz
    B = np.load(os.path.join(VERI, "veriseti_v2.npz"))
    eski = list(B["siniflar"])
    y2 = np.array([SINIFLAR_S2.index(BIZIM_ESLESME.get(eski[c], "isaret_yok")) for c in B["y"]])
    np.savez_compressed(os.path.join(VERI, f"veriseti_{SOZLUK}.npz"), X=B["X"], y=y2, grup=B["grup"], segment=B["segment"], siniflar=np.array(SINIFLAR_S2))
    print(f"veriseti_{SOZLUK}:", B["X"].shape, {SINIFLAR_S2[c]: n for c, n in sorted(Counter(y2).items())})
    # 2) AUTSL
    D = np.load(os.path.join(VERI, "autsl_veriseti.npz"))
    eksik = set(AUTSL_ESLESME) - set(D["siniflar"])
    assert not eksik, f"AUTSL'de olmayan sınıf: {eksik}"
    for ad, bolumler in (("egitim", ["train", "val"]), ("test", ["test"])):
        P = autsl_parca(D, bolumler, ISARET_YOK_ADET[ad], rng)
        np.savez_compressed(os.path.join(VERI, f"autsl_{SOZLUK}_{ad}.npz"), **P)
        print(f"autsl_{SOZLUK}_{ad}:", P["X"].shape, "| kişi", len(set(P["grup"])), {SINIFLAR_S2[c]: n for c, n in sorted(Counter(P["y"]).items())})
