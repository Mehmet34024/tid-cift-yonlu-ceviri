"""Mini WER: Whisper (sunucu/ses.py, uygulamadaki ayarların aynısı) -> kelime/karakter hata oranı + sözlük eşleme isabeti.
Ses DİSKE YAZILMAZ: mikrofon ffmpeg (imageio-ffmpeg, dshow) ile ham PCM olarak belleğe alınır. Çıktı yalnızca metin + ölçüler.
Kullanım (proje kökünden):
  C:\\TID_proje\\venv\\Scripts\\python.exe kod\\04_degerlendirme\\wer_olc.py            # mikrofon: her cümle için Enter -> oku -> Enter
  ... wer_olc.py --dosyalar a.wav b.webm ...      # hazır kayıtlar, wer_cumleler.txt sırasıyla
  ... wer_olc.py --aygit "Mikrofon Dizisi (...)"  # dshow aygıt adı (varsayılan: ilk ses aygıtı)
Sonuç: sonuclar/wer_<etiket>_<zaman>.json
"""
import argparse, json, os, re, subprocess, sys, threading, time
from collections import Counter
import numpy as np

BURA = os.path.dirname(os.path.abspath(__file__))
KOK = os.path.abspath(os.path.join(BURA, "..", ".."))
sys.path.insert(0, os.path.join(KOK, "kod", "03_uygulama", "sunucu"))
import ses as _ses            # noqa: E402
import eslestir as _es        # noqa: E402


def normal(s):
    """Türkçe küçük harf, kesme işareti silinir (Doktor'a = Doktora), noktalama boşluk olur."""
    s = _es.kucuk(s).replace("'", "").replace("’", "")
    return re.sub(r"[^\w\s]", " ", s).split()


def duzenleme(a, b):
    """Levenshtein (ekleme/silme/değiştirme = 1)."""
    onceki = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        simdi = [i]
        for j, y in enumerate(b, 1):
            simdi.append(min(onceki[j] + 1, simdi[j - 1] + 1, onceki[j - 1] + (x != y)))
        onceki = simdi
    return onceki[-1]


def siniflar(metin):
    return Counter(p["sinif"] for p in _es.eslestir(metin) if p["sinif"])


def ffmpeg_yolu():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def ilk_ses_aygiti(ff):
    c = subprocess.run([ff, "-hide_banner", "-list_devices", "true", "-f", "dshow", "-i", "dummy"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    m = re.findall(r'"([^"]+)" \(audio\)', c)
    if not m:
        sys.exit("Ses aygıtı bulunamadı (ffmpeg dshow).")
    return m[0]


def seviye(dalga):
    """Gürültü ölçümü (kalibrasyonsuz mikrofon -> dB SPL değil, dBFS; aynı mikrofon/kazançla turlar karşılaştırılabilir).
    20 ms çerçeve RMS (dBFS). Arka plan = çerçevelerin 10. yüzdeliği, konuşma = 90. yüzdelik, SNR = fark (dB)."""
    n = 320
    c = dalga[: len(dalga) // n * n].reshape(-1, n)
    if not len(c):
        return {"gurultu_dbfs": None, "konusma_dbfs": None, "snr_db": None}
    db = 10 * np.log10(np.mean(c.astype(np.float64) ** 2, axis=1) + 1e-12)
    g, k = np.percentile(db, 10), np.percentile(db, 90)
    return {"gurultu_dbfs": round(float(g), 1), "konusma_dbfs": round(float(k), 1), "snr_db": round(float(k - g), 1)}


def mikrofondan(ff, aygit, sure_sn=None):
    """Enter'a kadar kaydeder; 16 kHz mono s16le -> float32. Hiçbir dosya oluşturmaz."""
    p = subprocess.Popen([ff, "-hide_banner", "-loglevel", "error", "-f", "dshow", "-i", f"audio={aygit}",
                          "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    parca, basladi = [], threading.Event()

    def oku():   # ayrı iş parçacığı: boru dolup kilitlenmesin
        while blok := p.stdout.read1(3200):
            parca.append(blok); basladi.set()
        basladi.set()

    okuyucu = threading.Thread(target=oku, daemon=True)
    okuyucu.start()
    # dshow aygıtı ~1 sn geç açılıyor (ölçüldü: 2 sn beklemede 1,0 sn ses) -> "Kayıtta" ancak ilk veri gelince yazılır
    if not basladi.wait(10) or not parca:
        p.kill(); raise RuntimeError("mikrofondan veri gelmedi: " + p.stderr.read().decode("utf-8", "replace")[-300:])
    if sure_sn:
        time.sleep(sure_sn)
    else:
        input("   ● Kayıtta — okuyun, bitince Enter ")
    try:
        p.stdin.write(b"q"); p.stdin.flush(); p.stdin.close()
    except OSError:
        pass
    p.wait(10); okuyucu.join(10)
    veri = b"".join(parca)
    x = np.frombuffer(veri[: len(veri) // 2 * 2], np.int16).astype(np.float32) / 32768.0
    # Aygıt ısınması: ilk ~0,4 sn dijital sıfıra yakın geliyor (ölçüldü: 21 çerçeve < -100 dBFS, sonra taban ~-62 dBFS).
    # Bırakılırsa gürültü tabanı -106 dBFS görünür, SNR yapay şişer -> baştaki < -90 dBFS 20 ms çerçeveler atılır.
    c = x[: len(x) // 320 * 320].reshape(-1, 320)
    canli = np.nonzero(np.mean(c.astype(np.float64) ** 2, axis=1) > 1e-9)[0]
    return x[canli[0] * 320:] if len(canli) else x


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cumleler", default=os.path.join(BURA, "wer_cumleler.txt"))
    ap.add_argument("--dosyalar", nargs="*")
    ap.add_argument("--aygit")
    ap.add_argument("--etiket", default="mehmet", help="sonuç dosyası adı (kişi/ortam)")
    ap.add_argument("--ortam-olc", action="store_true", help="yalnızca ortam sesini 3 sn'de bir göster (tur öncesi ses ayarı), Ctrl+C ile çık")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    if a.ortam_olc:
        ff = ffmpeg_yolu(); aygit = a.aygit or ilk_ses_aygiti(ff)
        print(f"Mikrofon: {aygit}. KONUŞMAYIN. Ağır gürültü turu için hedef ≈ -30 dBFS (sessiz oda ~ -45). Çıkış: Ctrl+C", flush=True)
        try:
            while True:
                o = mikrofondan(ff, aygit, sure_sn=3)
                print(f"   ortam {10 * np.log10(np.mean(o.astype(np.float64) ** 2) + 1e-12):6.1f} dBFS", flush=True)
        except KeyboardInterrupt:
            return
    cumleler = [s.strip() for s in open(a.cumleler, encoding="utf-8") if s.strip()]
    if a.dosyalar is not None and len(a.dosyalar) != len(cumleler):
        sys.exit(f"{len(a.dosyalar)} dosya var, {len(cumleler)} cümle var: sayılar eşit olmalı.")
    tanima = _ses.SesTanima()
    ff = ffmpeg_yolu()
    aygit = ortam = None
    if a.dosyalar is None:
        aygit = a.aygit or ilk_ses_aygiti(ff)
        print(f"Mikrofon: {aygit}\nHer cümlede: Enter -> cümleyi normal hızda okuyun -> Enter. (Ses kaydedilmez.)\n")
        input("Önce ORTAM SESİ ölçülecek: arka plan sesi (TV/müzik) açık kalsın, siz KONUŞMAYIN. Hazır olunca Enter ")
        o = mikrofondan(ff, aygit, sure_sn=3)
        ortam = round(float(10 * np.log10(np.mean(o.astype(np.float64) ** 2) + 1e-12)), 1)   # 3 sn ortalama güç (Leq benzeri)
        print(f"   Ortam sesi: {ortam} dBFS (3 sn ortalama)\n")

    satirlar = []
    for i, ref in enumerate(cumleler, 1):
        print(f"[{i}/{len(cumleler)}] {ref}")
        if a.dosyalar is None:
            input("   Hazır olunca Enter ")
            dalga = mikrofondan(ff, aygit)
        else:
            dalga = _ses.sese_cevir(open(a.dosyalar[i - 1], "rb").read())
        y = tanima.tani(dalga)
        sv = seviye(dalga)
        r, h = normal(ref), normal(y["metin"])
        rk, hk = " ".join(r), " ".join(h)
        sr, sh = siniflar(ref), siniflar(y["metin"])
        satir = {"no": i, "referans": ref, "tanınan": y["metin"], "kelime": len(r), "kelime_hata": duzenleme(r, h),
                 "karakter": len(rk), "karakter_hata": duzenleme(rk, hk), "ses_sn": y["ses_sn"], "tanima_ms": y["tanima_ms"],
                 "sozluk_ref": sorted(sr.elements()), "sozluk_taninan": sorted(sh.elements()),
                 "sozluk_dogru": sum((sr & sh).values()), "sozluk_fazla": sum((sh - sr).values()), **sv}
        satirlar.append(satir)
        print(f"   → {y['metin']}\n   WER {satir['kelime_hata']}/{satir['kelime']}  sözlük {satir['sozluk_dogru']}/{sum(sr.values())}"
              f"  ({y['ses_sn']} sn ses, {y['tanima_ms']} ms)"
              f"  SNR {sv['snr_db']} dB\n")

    top = lambda k: sum(s[k] for s in satirlar)
    sozluk_ref = sum(len(s["sozluk_ref"]) for s in satirlar)
    ozet = {"cumle": len(satirlar), "WER": round(top("kelime_hata") / top("kelime"), 4),
            "CER": round(top("karakter_hata") / top("karakter"), 4),
            "tam_dogru_cumle": sum(s["kelime_hata"] == 0 for s in satirlar),
            "sozluk_isabet": f"{top('sozluk_dogru')}/{sozluk_ref}", "sozluk_fazla": top("sozluk_fazla"),
            "tanima_ms_ortalama": round(top("tanima_ms") / len(satirlar)), "ses_sn_toplam": round(top("ses_sn"), 1),
            "ortam_dbfs": ortam, "snr_db_medyan": round(float(np.median([s["snr_db"] for s in satirlar])), 1),
            "gurultu_dbfs_medyan": round(float(np.median([s["gurultu_dbfs"] for s in satirlar])), 1)}
    print("ÖZET:", json.dumps(ozet, ensure_ascii=False))
    os.makedirs(os.path.join(KOK, "sonuclar"), exist_ok=True)
    yol = os.path.join(KOK, "sonuclar", f"wer_{a.etiket}_{time.strftime('%Y%m%d_%H%M%S')}.json")
    with open(yol, "w", encoding="utf-8") as f:
        json.dump({"ozet": ozet, "ayar": {"model": "faster-whisper-small", "cihaz": "cpu int8", "dil": "tr", "beam": 5, "vad": True, "temperature": 0.0,
                                         "kaynak": "dosya" if a.dosyalar is not None else f"mikrofon: {aygit}"},
                   "cumleler": satirlar}, f, ensure_ascii=False, indent=1)
    print("Kaydedildi:", yol)


if __name__ == "__main__":
    main()
