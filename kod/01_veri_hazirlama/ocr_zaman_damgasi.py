"""Videodaki ekran yazılarını (kelime etiketleri) OCR ile okuyup zaman damgalı CSV üretir.
Kullanım: python ocr_zaman_damgasi.py <video_adi_uzantisiz> [fps]
Girdi : $TID_VERI/raw/<ad>.mp4     Çıktı: $TID_VERI/ocr/<ad>.csv  (baslangic_sn, bitis_sn, yazi, guven, yukseklik)
"""
import csv, os, sys
import cv2
from rapidocr_onnxruntime import RapidOCR

VERI = os.environ.get("TID_VERI", r"C:\TID_proje")
ad = sys.argv[1]
fps_hedef = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
cap = cv2.VideoCapture(os.path.join(VERI, "raw", ad + ".mp4"))
fps = cap.get(cv2.CAP_PROP_FPS) or 25
adim = max(1, round(fps / fps_hedef))
ocr = RapidOCR()
os.makedirs(os.path.join(VERI, "ocr"), exist_ok=True)

acik = {}      # yazi -> [baslangic, son, guven, yukseklik]
satirlar = []
i = 0
while True:
    ok, kare = cap.read()
    if not ok:
        break
    if i % adim == 0:
        t = i / fps
        sonuc, _ = ocr(kare)
        gorulen = set()
        for kutu, yazi, guven in (sonuc or []):
            guven = float(guven)
            yazi = yazi.strip()
            h = max(p[1] for p in kutu) - min(p[1] for p in kutu)
            if guven < 0.6 or len(yazi) < 3 or h < 0.03 * kare.shape[0]:
                continue
            gorulen.add(yazi)
            if yazi in acik:
                acik[yazi][1] = t
            else:
                acik[yazi] = [t, t, guven, h]
        for y in list(acik):
            if y not in gorulen and t - acik[y][1] > 1.2 / fps_hedef:
                b, s, g, h = acik.pop(y)
                satirlar.append((b, s + 1 / fps_hedef, y, g, h))
    i += 1
for y, (b, s, g, h) in acik.items():
    satirlar.append((b, s + 1 / fps_hedef, y, g, h))
satirlar.sort()
with open(os.path.join(VERI, "ocr", ad + ".csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["baslangic_sn", "bitis_sn", "yazi", "guven", "yukseklik_px"])
    for b, s, y, g, h in satirlar:
        w.writerow([round(b, 1), round(s, 1), y, round(g, 2), round(h)])
print(ad, len(satirlar), "satir")
