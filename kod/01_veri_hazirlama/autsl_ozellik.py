"""AUTSL (Ankara Üni. Türk İşaret Dili veri seti; 226 işaret, 43 kişi, 36.302 renkli video) için öznitelik çıkarma.
Kaynak: Sincan & Keleş, "AUTSL: A Large Scale Multi-modal Turkish Sign Language Dataset and Baseline Methods", IEEE Access 8, 2020.
Lisans: yalnızca akademik/araştırma amaçlı. Görüntü SAKLANMAZ: her video zip'ten geçici dosyaya açılır, işlenir, silinir; yalnızca sayılar kalır.
Hat: ozellik_cikar_v2.isle_yol (12,5 fps ızgara + yedek el + yüz; 316 öznitelik) -> projedeki diğer verilerle birebir aynı.
Girdi : $TID_VERI/autsl_ham/AUTSL.zip (+ train/validation/test_labels.csv, siniflar.csv)
Çıktı : $TID_VERI/autsl_ozellik/<bolum>/<signerX_sampleY>.npy ; veri_bilgisi/autsl_indeks.csv
Kullanım: python autsl_ozellik.py --parca i/n   (paralel; mevcut .npy atlanır, kesilirse kaldığı yerden devam)
          python autsl_ozellik.py --indeks      (tüm parçalar bitince: indeks dosyasını yazar)
"""
import csv, os, sys, tempfile, time, zipfile
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import ozellik_cikar_v2 as o2

VERI = o2.VERI; KOK = o2.KOK
HAM = os.path.join(VERI, "autsl_ham"); CIK = os.path.join(VERI, "autsl_ozellik")
BOLUM = {"train": "train_labels.csv", "val": "validation_labels.csv", "test": "test_labels.csv"}

def etiketler():
    sinif = {int(r["ClassId"]): (r["TR"], r["EN"]) for r in csv.DictReader(open(os.path.join(HAM, "siniflar.csv"), encoding="utf-8-sig"))}
    satir = []
    for bolum, dosya in BOLUM.items():
        for ad, cid in csv.reader(open(os.path.join(HAM, dosya), encoding="utf-8-sig")):
            satir.append(dict(bolum=bolum, ornek=ad, kisi=ad.split("_")[0], sinif_id=int(cid), tr=sinif[int(cid)][0], en=sinif[int(cid)][1]))
    return satir

if __name__ == "__main__":
    satir = etiketler()
    if "--indeks" in sys.argv:
        out = []
        for s in satir:
            p = os.path.join(CIK, s["bolum"], s["ornek"] + ".npy")
            if not os.path.exists(p): continue
            X = np.load(p)
            el = ((np.abs(X[:, 75:138]).sum(1) > 0).sum() + (np.abs(X[:, 138:201]).sum(1) > 0).sum()) / max(1, 2 * len(X))
            out.append({**s, "kare_sayisi": len(X), "el_dolu_orani": round(float(el), 2)})
        with open(os.path.join(KOK, "veri_bilgisi", "autsl_indeks.csv"), "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
        print("indeks:", len(out), "/", len(satir), "örnek"); sys.exit()
    i, n = map(int, sys.argv[sys.argv.index("--parca") + 1].split("/")) if "--parca" in sys.argv else (0, 1)
    z = zipfile.ZipFile(os.path.join(HAM, "AUTSL.zip"))
    gecici = tempfile.mkdtemp(prefix=f"autsl_{i}_"); t0 = time.time(); yapilan = 0
    for j, s in enumerate(satir):
        if j % n != i: continue
        hedef = os.path.join(CIK, s["bolum"], s["ornek"] + ".npy")
        if os.path.exists(hedef): continue
        os.makedirs(os.path.dirname(hedef), exist_ok=True)
        video = os.path.join(gecici, "v.mp4")
        with z.open(f'AUTSL/{s["bolum"]}/{s["ornek"]}_color.mp4') as kaynak, open(video, "wb") as f:
            f.write(kaynak.read())
        X = o2.isle_yol(video)
        np.save(hedef + ".tmp.npy", X); os.replace(hedef + ".tmp.npy", hedef)   # yarım dosya kalmasın
        os.remove(video); yapilan += 1
        if yapilan % 200 == 0:
            print(f"parca {i}/{n}: {yapilan} örnek, {time.time() - t0:.0f} sn", flush=True)
    print(f"parca {i}/{n} bitti: {yapilan} örnek, {time.time() - t0:.0f} sn", flush=True)
