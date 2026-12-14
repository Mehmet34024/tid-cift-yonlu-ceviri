"""Ses -> metin (Yön 2 girişi): faster-whisper, yerel model (internetsiz), CPU int8, Türkçe.
Ses yalnızca bellekte işlenir, diske YAZILMAZ. Model: <TID_VERI>/modeller/whisper-small (Systran/faster-whisper-small).
Tek başına deneme: python ses.py <ses_dosyasi>
"""
import io, os, sys, threading, time

VERI = os.environ.get("TID_VERI", r"C:\TID_proje")
MODEL_YOLU = os.path.join(VERI, "modeller", "whisper-small")
EN_FAZLA_BAYT = 5 * 1024 * 1024      # ~15 sn opus 100 KB civarı; sınır kötüye kullanıma karşı
EN_FAZLA_SN = 30.0
CPU_IS_PARCACIGI = int(os.environ.get("TID_WHISPER_THREADS", min(8, os.cpu_count() or 4)))


def sese_cevir(veri: bytes):
    """Kapsayıcı (webm/opus, ogg, wav, mp4...) -> 16 kHz mono float32. faster_whisper.audio.decode_audio kullanılmıyor:
    1.2.1'de av.open(metadata_errors=...) çağırıyor, av 19.1.0 bu argümanı kabul etmiyor (TypeError, denendi)."""
    import av, numpy as np
    ornekleyici = av.AudioResampler(format="s16", layout="mono", rate=16000)
    parcalar, n = [], 0
    try:
        with av.open(io.BytesIO(veri), mode="r") as kap:
            for kare in kap.decode(audio=0):
                for k in ornekleyici.resample(kare):
                    parcalar.append(k.to_ndarray().reshape(-1)); n += len(parcalar[-1])
                if n > EN_FAZLA_SN * 16000:
                    raise ValueError(f"ses çok uzun (> {EN_FAZLA_SN:.0f} sn)")
        parcalar += [k.to_ndarray().reshape(-1) for k in ornekleyici.resample(None)]   # tampondakileri boşalt
    except av.error.FFmpegError:
        raise ValueError("ses çözülemedi (bozuk ya da desteklenmeyen biçim)") from None
    if not parcalar:
        raise ValueError("seste ses akışı yok")
    return np.concatenate(parcalar).astype(np.float32) / 32768.0


class SesTanima:
    def __init__(self, yol=MODEL_YOLU):
        from faster_whisper import WhisperModel
        t0 = time.perf_counter()
        # cpu_threads: varsayılan (0) bu makinede az çekirdek kullanıyor ve süre çok oynuyordu (5 sn'lik cümlede 1,1-4,6 sn).
        # 8 iş parçacığıyla 1,3-1,5 sn'de sabit; çıktı metni aynı (WER/sözlük isabeti birebir). Ölçüm 14.12.2026, DEVIR.txt.
        self.model = WhisperModel(yol, device="cpu", compute_type="int8", cpu_threads=CPU_IS_PARCACIGI)
        self.kilit = threading.Lock()   # tek model örneği; eşzamanlı istekler sıraya girer
        self.yukleme_ms = round((time.perf_counter() - t0) * 1000)

    def coz(self, veri: bytes) -> dict:
        t0 = time.perf_counter()
        dalga = sese_cevir(veri)
        y = self.tani(dalga)
        y["cozme_ms"] = round((time.perf_counter() - t0) * 1000) - y["tanima_ms"]
        return y

    def tani(self, dalga) -> dict:
        """16 kHz mono float32 dizi -> metin (değerlendirme betiği ham PCM ile doğrudan çağırır)."""
        sure_sn = len(dalga) / 16000
        if sure_sn > EN_FAZLA_SN:
            raise ValueError(f"ses çok uzun ({sure_sn:.1f} sn > {EN_FAZLA_SN:.0f} sn)")
        t1 = time.perf_counter()
        with self.kilit:
            # temperature=0.0: yeniden çözme (temperature fallback) kapalı. Ölçüldü (sentetik gürültülü 10 cümle x 5 koşul):
            # varsayılanda gürültüde tek kayıt 4-15 sn sürebiliyor (4 sn hedefi aşılıyor), 0.0 ile en çok 3,7 sn; kullanılabilir
            # koşullarda (SNR >= 5 dB beyaz, 10 dB kalabalık) WER ve sözlük isabeti aynı ya da daha iyi. Ayrıntı: sonuclar/OLCUM_TABLOSU.md
            parcalar, bilgi = self.model.transcribe(dalga, language="tr", beam_size=5, vad_filter=True,
                                                    condition_on_previous_text=False, temperature=0.0)
            metin = " ".join(p.text.strip() for p in parcalar).strip()   # üreteç: çözme burada yapılır
        t2 = time.perf_counter()
        return {"metin": metin, "ses_sn": round(sure_sn, 2), "konusma_sn": round(bilgi.duration_after_vad, 2),
                "tanima_ms": round((t2 - t1) * 1000)}


if __name__ == "__main__":
    s = SesTanima()
    print("yükleme", s.yukleme_ms, "ms")
    for f in sys.argv[1:]:
        print(f, s.coz(open(f, "rb").read()))
