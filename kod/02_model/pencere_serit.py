"""Bir ifadenin veri setine giren (hareket tabanlı seçilen) pencerelerini kare şeridi olarak çizer: etiket kontrolü için.
Kullanım: python pencere_serit.py <ifade> [cikti_klasoru]   -> <klasör>/serit_<ifade>_<n>.jpg + ekrana pencere zamanları
Her satır bir pencere (T=32 kare, ~2,6 sn): 6 eşit aralıklı video karesi; sol üstte segment + saniye aralığı.
"""
import csv, os, sys
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import veri_seti as vs

IFADE = sys.argv[1]; CIK = sys.argv[2] if len(sys.argv) > 2 else os.path.join(vs.VERI, "onizleme"); os.makedirs(CIK, exist_ok=True)
seg = {}
for r in csv.DictReader(open(os.path.join(vs.KOK, "veri_bilgisi", "segmentler.csv"), encoding="utf-8-sig")):
    seg[(r["ifade"], r["video"], f'{float(r["baslangic_sn"]):.1f}')] = r
satirlar = []
for r in csv.DictReader(open(os.path.join(vs.KOK, "veri_bilgisi", vs.OZ_INDEKS), encoding="utf-8-sig")):
    anahtar = (r["ifade"], r["video"], r["dosya"].rsplit("__", 1)[1][:-4])
    if r["ifade"] != IFADE or anahtar not in seg: continue
    A = np.load(os.path.join(vs.VERI, vs.OZ_KLASOR, r["dosya"])); fps = float(r["etkin_fps"]); b0 = float(seg[anahtar]["baslangic_sn"])
    secilen, _, _ = vs.hareket_pencereleri(A, fps, el_kontrol=True)
    for W, puan in secilen:
        i = next(k for k in range(len(A) - vs.T + 1) if np.array_equal(A[k:k + vs.T], W)) if len(A) > vs.T else 0
        t0 = b0 + i / fps; t1 = t0 + min(vs.T, len(A)) / fps
        print(f"{r['video']:45} {t0:7.1f}-{t1:6.1f} sn  hız {puan:.2f}  el {vs.el_orani(W):.2f}")
        cap = cv2.VideoCapture(os.path.join(vs.VERI, "raw", r["video"] + ".mp4")); vfps = cap.get(5); kareler = []
        for t in np.linspace(t0, t1 - 0.05, 6):
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(t * vfps)); ok, k = cap.read()
            k = k if ok else np.zeros((160, 160, 3), np.uint8)
            kareler.append(cv2.resize(k, (int(k.shape[1] * 160 / k.shape[0]), 160)))
        s = np.hstack(kareler)
        cv2.rectangle(s, (0, 0), (s.shape[1], 18), (0, 0, 0), -1)
        cv2.putText(s, f"{r['video'][:40]} {t0:.1f}-{t1:.1f}s el {vs.el_orani(W):.2f}", (3, 13), 0, 0.45, (0, 255, 255), 1)
        satirlar.append(s)
GEN = 1500
satirlar = [cv2.resize(s, (GEN, int(s.shape[0] * GEN / s.shape[1]))) if s.shape[1] > GEN else np.pad(s, ((0, 0), (0, GEN - s.shape[1]), (0, 0))) for s in satirlar]
for j in range(0, len(satirlar), 8):
    cv2.imwrite(os.path.join(CIK, f"serit_{IFADE}_{j // 8 + 1}.jpg"), np.vstack(satirlar[j:j + 8]), [cv2.IMWRITE_JPEG_QUALITY, 80])
print(len(satirlar), "pencere ->", CIK)
