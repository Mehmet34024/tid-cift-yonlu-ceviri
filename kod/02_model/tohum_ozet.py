"""sonuclar/tohum/*.json -> veri seti (etiket) başına ortalama ± standart sapma tablosu.
Kullanım: python tohum_ozet.py [mimari]   Çıktı: ekrana tablo + sonuclar/tohum/ozet_<mimari>.json
"""
import glob, json, os, sys
import numpy as np

KOK = os.path.join(os.path.dirname(__file__), "..", "..")
MIMARI = sys.argv[1] if len(sys.argv) > 1 else "gru"
OLCU = ["dogruluk", "makro_f1", "top3", "sozluk_ifadeleri_dogruluk"]
grup = {}
for f in sorted(glob.glob(os.path.join(KOK, "sonuclar", "tohum", f"{MIMARI}_*_t*.json"))):
    etiket = os.path.basename(f)[len(MIMARI) + 1:].rsplit("_t", 1)[0]
    grup.setdefault(etiket, []).append(json.load(open(f, encoding="utf-8")))
ozet = {}
for etiket, ss in sorted(grup.items()):
    ozet[etiket] = {"n_tohum": len(ss), "pencere": ss[0]["pencere"]}
    for p, ad in (("A", "A_kayit_bazli_gorulen_kisi"), ("B", "B_kisi_bazli_gorulmeyen_kisi"), ("C", "C_dis_test_gorulmeyen_kisi")):
        if ad not in ss[0]: continue   # C yalnızca --ek-test ile çalışan deneylerde var
        ozet[etiket][p] = {o: [round(float(np.mean([s[ad][o] for s in ss])), 3), round(float(np.std([s[ad][o] for s in ss], ddof=1)), 3)] for o in OLCU}
        sin = ss[0][ad]["sinif_basina_recall"].keys()
        ozet[etiket][p]["sinif_recall_ort"] = {c: round(float(np.mean([s[ad]["sinif_basina_recall"].get(c, 0) for s in ss])), 2) for c in sin}
json.dump(ozet, open(os.path.join(KOK, "sonuclar", "tohum", f"ozet_{MIMARI}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for p in "ABC":
    print(f"\n{p} ({ {'A': 'kayıt bazlı', 'B': 'görülmeyen kişi', 'C': 'dış test (AUTSL görülmeyen kişi)'}[p] })  ortalama ± std")
    print("veri    pencere tohum  " + "  ".join(f"{o[:12]:>14}" for o in OLCU))
    for etiket, z in ozet.items():
        if p not in z: continue
        print(f"{etiket:7} {z['pencere']:7} {z['n_tohum']:5}  " + "  ".join(f"{z[p][o][0]:.3f}±{z[p][o][1]:.3f}".rjust(14) for o in OLCU))
for p in "BC":
    print(f"\n{p} sınıf başına recall (ortalama):")
    for etiket, z in ozet.items():
        if p in z: print(etiket, " ".join(f"{c[:8]}={v:.2f}" for c, v in z[p]["sinif_recall_ort"].items()))
