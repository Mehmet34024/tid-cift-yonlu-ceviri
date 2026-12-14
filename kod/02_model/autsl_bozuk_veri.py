"""Kötü koşul benzetimli AUTSL noktalarından (autsl_bozuk.py çıktısı) eğitim/test dosyaları.
Aynı örnekler, aynı etiket ve kişiler; yalnızca X bozuk görüntüden çıkarılmış noktalar.
Çıktılar ($TID_VERI), SOZLUK = s3 (varsayılan) ya da komut satırından:
  autsl_<s>_bozuk_test.npz    bozuk test (6 görülmeyen kişi)              -> egit.py --ek-test-bozuk  (C_bozuk ölçütü)
  autsl_<s>_karma_egitim.npz  orijinal + bozuk eğitim (örnek sayısı 2 kat) -> egit.py --ek-veri
Kullanım: python autsl_bozuk_veri.py [s3]
"""
import os, sys
from collections import Counter
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from autsl_veri import sabitle, VERI

SOZLUK = sys.argv[1] if len(sys.argv) > 1 else "s3"
KOK_BOZUK = os.path.join(VERI, "autsl_ozellik_bozuk")
BOLUM = {}
for b in ("train", "val", "test"):
    d = os.path.join(KOK_BOZUK, b)
    if os.path.isdir(d): BOLUM.update({f[:-4]: b for f in os.listdir(d) if f.endswith(".npy") and not f.endswith(".tmp.npy")})

def bozuk_kopya(P):
    X, eksik = [], 0
    for s in P["segment"]:
        o = s.split("__", 1)[1]
        if o not in BOLUM: eksik += 1; X.append(None); continue
        X.append(sabitle(np.load(os.path.join(KOK_BOZUK, BOLUM[o], o + ".npy"))).astype(np.float32))
    assert eksik == 0, f"bozuk çıkarımı eksik: {eksik} örnek (autsl_bozuk.py bitmemiş olabilir)"
    return dict(X=np.array(X), y=P["y"], grup=P["grup"], segment=np.array([s + "__bozuk" for s in P["segment"]]), siniflar=P["siniflar"])

if __name__ == "__main__":
    E = dict(np.load(os.path.join(VERI, f"autsl_{SOZLUK}_egitim.npz"))); T = dict(np.load(os.path.join(VERI, f"autsl_{SOZLUK}_test.npz")))
    TB = bozuk_kopya(T)
    np.savez_compressed(os.path.join(VERI, f"autsl_{SOZLUK}_bozuk_test.npz"), **TB)
    EB = bozuk_kopya(E)
    K = {k: np.concatenate([E[k], EB[k]]) for k in ("X", "y", "grup", "segment")}; K["siniflar"] = E["siniflar"]
    np.savez_compressed(os.path.join(VERI, f"autsl_{SOZLUK}_karma_egitim.npz"), **K)
    el = lambda X: float(((np.abs(X[:, :, 75:138]).sum(2) > 0).mean() + (np.abs(X[:, :, 138:201]).sum(2) > 0).mean()) / 2)
    print(f"bozuk test: {TB['X'].shape} | el dolu orijinal {el(T['X']):.3f} -> bozuk {el(TB['X']):.3f}")
    print(f"karma eğitim: {K['X'].shape} | kişi {len(set(K['grup']))} | {dict(Counter(K['y'].tolist()))}")
