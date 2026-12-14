"""AUTSL videolarını kötü kamera koşullarına benzetip (karanlık, gürültü, düşük çözünürlük, bulanıklık, sıkıştırma)
noktaları BOZUK görüntüden yeniden çıkarır. Amaç: model, zayıf ışıkta MediaPipe'ın ürettiği titrek/eksik noktalara alışsın;
ayrıca bozuk test kümesiyle "kötü koşulda görülmeyen kişi" doğruluğu ölçülebilsin.
Bozma her videoya, adından türetilen sabit tohumla rastgele seçilen TEK profil ve parametrelerle uygulanır (tekrarlanabilir).
Görüntü SAKLANMAZ (autsl_ozellik.py ile aynı: zipten geçici dosya -> işle -> sil).
Kapsam: verilen npz'lerdeki AUTSL örnekleri (segment = "autsl__<ornek>"), ör. sözlük 3 eğitim + test.
Çıktı : $TID_VERI/autsl_ozellik_bozuk/<bolum>/<ornek>.npy ; autsl_ozellik_bozuk/profil.csv (--indeks ile)
Kullanım: python autsl_bozuk.py --parca i/n [npz ...]     (varsayılan npz: autsl_s3_egitim.npz autsl_s3_test.npz)
          python autsl_bozuk.py --indeks [npz ...]
          python autsl_bozuk.py --ornek <ornek_adi> <cikti.png>   (gözle kontrol: her profilden bir kare)
"""
import csv, hashlib, os, sys, tempfile, time, zipfile
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import ozellik_cikar_v2 as o2
from autsl_ozellik import etiketler, HAM

VERI = o2.VERI; CIK = os.path.join(VERI, "autsl_ozellik_bozuk")
PROFILLER = ["karanlik", "dusuk_coz", "sikistirma", "los_webcam"]

def parametre(ornek):
    r = np.random.RandomState(int(hashlib.md5(ornek.encode()).hexdigest()[:8], 16))
    prof = PROFILLER[r.randint(len(PROFILLER))]
    return prof, dict(parlak=r.uniform(0.22, 0.45), gamma=r.uniform(1.3, 1.9), gurultu=r.uniform(5, 14),
                      boy=int(r.uniform(120, 220)), bulanik=int(r.choice([3, 5])), jpeg=int(r.uniform(12, 30)), tohum=r.randint(1 << 30))

def bozucu(prof, p):
    r = np.random.RandomState(p["tohum"])
    def karart(k, yumusak=False):   # yumusak: birleşik profilde tek başına karanlıktan daha hafif (el hâlâ seçilebilsin)
        g, a = (1 + (p["gamma"] - 1) / 2, min(0.65, p["parlak"] * 1.6)) if yumusak else (p["gamma"], p["parlak"])
        k = (255.0 * (k / 255.0) ** g) * a
        return np.clip(k + r.normal(0, p["gurultu"], k.shape), 0, 255).astype(np.uint8)
    def kucult(k):
        h, w = k.shape[:2]; s = p["boy"] / max(h, w)
        k = cv2.resize(k, (max(1, int(w * s)), max(1, int(h * s))), interpolation=cv2.INTER_AREA)
        k = cv2.GaussianBlur(k, (p["bulanik"], p["bulanik"]), 0)
        return cv2.resize(k, (w, h), interpolation=cv2.INTER_LINEAR)
    def sikistir(k):
        return cv2.imdecode(cv2.imencode(".jpg", k, [cv2.IMWRITE_JPEG_QUALITY, p["jpeg"]])[1], cv2.IMREAD_COLOR)
    return {"karanlik": karart, "dusuk_coz": kucult, "sikistirma": sikistir,
            "los_webcam": lambda k: sikistir(kucult(karart(k, True)))}[prof]

def ornekler(npzler):
    istenen = set()
    for f in npzler:
        istenen |= {s.split("__", 1)[1] for s in np.load(os.path.join(VERI, f))["segment"] if s.startswith("autsl__")}
    return [s for s in etiketler() if s["ornek"] in istenen]

if __name__ == "__main__":
    arg = [a for a in sys.argv[1:] if a.endswith(".npz")] or ["autsl_s3_egitim.npz", "autsl_s3_test.npz"]
    z = zipfile.ZipFile(os.path.join(HAM, "AUTSL.zip"))
    if "--ornek" in sys.argv:
        ad, cikti = sys.argv[sys.argv.index("--ornek") + 1: sys.argv.index("--ornek") + 3]
        bolum = next(s["bolum"] for s in etiketler() if s["ornek"] == ad)
        g = os.path.join(tempfile.mkdtemp(), "v.mp4"); open(g, "wb").write(z.read(f"AUTSL/{bolum}/{ad}_color.mp4"))
        cap = cv2.VideoCapture(g); cap.set(cv2.CAP_PROP_POS_FRAMES, 30); ok, k = cap.read(); cap.release()
        p = parametre(ad)[1]
        cv2.imwrite(cikti, np.hstack([k] + [bozucu(pr, p)(k.copy()) for pr in PROFILLER])); print(cikti, "sıra: orijinal +", PROFILLER); sys.exit()
    satir = ornekler(arg)
    if "--indeks" in sys.argv:
        out = []
        for s in satir:
            yol = os.path.join(CIK, s["bolum"], s["ornek"] + ".npy")
            if not os.path.exists(yol): continue
            X = np.load(yol); prof, p = parametre(s["ornek"])
            el = ((np.abs(X[:, 75:138]).sum(1) > 0).sum() + (np.abs(X[:, 138:201]).sum(1) > 0).sum()) / max(1, 2 * len(X))
            out.append(dict(bolum=s["bolum"], ornek=s["ornek"], tr=s["tr"], profil=prof, kare=len(X), el_dolu_orani=round(float(el), 3),
                            **{k: round(v, 3) if isinstance(v, float) else v for k, v in p.items() if k != "tohum"}))
        with open(os.path.join(CIK, "profil.csv"), "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
        print("indeks:", len(out), "/", len(satir)); sys.exit()
    i, n = map(int, sys.argv[sys.argv.index("--parca") + 1].split("/")) if "--parca" in sys.argv else (0, 1)
    gecici = tempfile.mkdtemp(prefix=f"autsl_bozuk_{i}_"); t0 = time.time(); yapilan = 0
    for j, s in enumerate(satir):
        if j % n != i: continue
        hedef = os.path.join(CIK, s["bolum"], s["ornek"] + ".npy")
        if os.path.exists(hedef): continue
        os.makedirs(os.path.dirname(hedef), exist_ok=True)
        video = os.path.join(gecici, "v.mp4")
        with z.open(f'AUTSL/{s["bolum"]}/{s["ornek"]}_color.mp4') as kaynak, open(video, "wb") as f:
            f.write(kaynak.read())
        X = o2.isle_yol(video, bozma=bozucu(*parametre(s["ornek"])))
        np.save(hedef + ".tmp.npy", X); os.replace(hedef + ".tmp.npy", hedef)
        os.remove(video); yapilan += 1
        if yapilan % 100 == 0: print(f"parca {i}/{n}: {yapilan} örnek, {time.time() - t0:.0f} sn", flush=True)
    print(f"parca {i}/{n} bitti: {yapilan} örnek, {time.time() - t0:.0f} sn", flush=True)
