"""Whisper temperature fallback karşılaştırması (13.12.2026): süre + WER + sözlük isabeti, sentetik gürültülü TTS kayıtları (beyaz / kalabalık konuşma).
Kullanım: python sicaklik_karsilastir.py <proje_koku> <tts_wav_klasoru(01..10.wav)> <cikti.json>. Sonuç: sonuclar/whisper_sicaklik_karsilastirma.json"""
import sys, time, json
import numpy as np
KOK = sys.argv[1]; WAV = sys.argv[2]; CIKTI = sys.argv[3]
sys.path.insert(0, KOK + "/kod/04_degerlendirme"); sys.path.insert(0, KOK + "/kod/03_uygulama/sunucu")
import wer_olc as w, ses

cumleler = [s.strip() for s in open(KOK + "/kod/04_degerlendirme/wer_cumleler.txt", encoding="utf-8") if s.strip()]
temiz = [ses.sese_cevir(open(f"{WAV}/{i:02d}.wav", "rb").read()) for i in range(1, 11)]
rng = np.random.default_rng(1)

def guc(x):
    a = x[np.abs(x) > 0.01]
    return np.mean(a ** 2)

def beyaz(x, snr):
    return np.clip(x + rng.normal(0, np.sqrt(guc(x) * 10 ** (-snr / 10)), len(x)), -1, 1).astype(np.float32)

def kalabalik(i, x, snr):
    # arka planda 3 başka cümle (konuşma gürültüsü), uzunluğa döşenir, kaydırılır
    g = np.zeros(len(x), np.float32)
    for j in rng.choice([k for k in range(10) if k != i], 3, replace=False):
        b = np.tile(temiz[j], len(x) // len(temiz[j]) + 2)
        o = rng.integers(0, len(temiz[j]))
        g += b[o:o + len(x)]
    g *= np.sqrt(guc(x) * 10 ** (-snr / 10) / np.mean(g ** 2))
    return np.clip(x + g, -1, 1).astype(np.float32)

kosullar = {"beyaz10": lambda i, x: beyaz(x, 10), "beyaz5": lambda i, x: beyaz(x, 5),
            "kalabalik10": lambda i, x: kalabalik(i, x, 10), "kalabalik5": lambda i, x: kalabalik(i, x, 5),
            "kalabalik0": lambda i, x: kalabalik(i, x, 0)}
veri = {k: [f(i, x) for i, x in enumerate(temiz)] for k, f in kosullar.items()}

t = ses.SesTanima()
ayarlar = {"varsayilan": {}, "sicaklik0": {"temperature": 0.0}, "sicaklik0_ngram3": {"temperature": 0.0, "no_repeat_ngram_size": 3}, "tek_yeniden": {"temperature": (0.0, 0.4)}}
sonuc = {}
for kosul, dalgalar in veri.items():
    for ad, ek in ayarlar.items():
        hata = kelime = dogru = ref = fazla = 0; sureler = []; geri = 0
        for ref_m, d in zip(cumleler, dalgalar):
            t0 = time.perf_counter()
            par, _ = t.model.transcribe(d, language="tr", beam_size=5, vad_filter=True, condition_on_previous_text=False, **ek)
            par = list(par)
            sureler.append(round((time.perf_counter() - t0) * 1000))
            geri += any(p.temperature > 0 for p in par)
            m = " ".join(p.text.strip() for p in par).strip()
            r, h = w.normal(ref_m), w.normal(m)
            hata += w.duzenleme(r, h); kelime += len(r)
            sr, sh = w.siniflar(ref_m), w.siniflar(m)
            dogru += sum((sr & sh).values()); ref += sum(sr.values()); fazla += sum((sh - sr).values())
        sonuc[f"{kosul}/{ad}"] = {"WER": round(hata / kelime, 3), "sozluk": f"{dogru}/{ref}", "fazla": fazla,
                                  "ort_ms": round(np.mean(sureler)), "en_cok_ms": max(sureler), "geri_cozme": geri}
        print(f"{kosul:12} {ad:10}", sonuc[f"{kosul}/{ad}"], flush=True)
json.dump(sonuc, open(CIKTI, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
