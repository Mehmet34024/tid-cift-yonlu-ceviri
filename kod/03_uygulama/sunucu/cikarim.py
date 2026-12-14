"""Canlı tanıma: tarayıcıdan gelen HAM eklem noktaları -> eğitimle aynı öznitelik hattı -> GRU -> top-3.
Tek kaynak ilkesi (Risk 4): normalizasyon/yedek el yerleştirme  = ozellik_cikar_v2.vektor_ham,
                           12,5 fps ızgara kuralı              = ozellik_cikar_v2.isle_yol ile aynı (izgara()),
                           pencere seçimi (bilek hızı, el oranı) = veri_seti.bilek_hizi / el_orani / HIZ_MIN.
"""
import os, sys, time
import numpy as np, torch, torch.nn as nn

KOK = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path[:0] = [os.path.join(KOK, "kod", "01_veri_hazirlama"), os.path.join(KOK, "kod", "02_model")]
import ozellik_cikar_v2 as oz          # noqa: E402
import veri_seti as vs                 # noqa: E402

VERI = os.environ.get("TID_VERI", r"C:\TID_proje")
# Varsayılan: modeller/gru_tid_topluluk/*.pt varsa hepsinin ortak kararı (olasılık ortalaması), yoksa tek model gru_tid.pt.
# Eski tek modele dönmek için: TID_MODEL=C:\TID_proje\modeller\gru_tid.pt (ya da topluluk klasörünün adını değiştir).
_TOPLULUK = os.path.join(VERI, "modeller", "gru_tid_topluluk")
MODEL_YOLU = os.environ.get("TID_MODEL", _TOPLULUK if os.path.isdir(_TOPLULUK) and any(f.endswith(".pt") for f in os.listdir(_TOPLULUK))
                            else os.path.join(VERI, "modeller", "gru_tid.pt"))
HEDEF_FPS = oz.HEDEF_FPS
torch.set_num_threads(2)


class Net(nn.Module):
    """egit.py'deki Net ile birebir aynı mimari (egit.py içe aktarılamaz: modül düzeyinde veri yükler)."""
    def __init__(s, mimari, giris, K):
        super().__init__()
        R = nn.GRU if mimari == "gru" else nn.LSTM
        s.rnn = R(giris, 128, 2, batch_first=True, dropout=0.3)
        s.fc = nn.Sequential(nn.Dropout(0.3), nn.Linear(256, K))

    def forward(s, x):
        o, _ = s.rnn(x)
        return s.fc(torch.cat([o[:, -1], o.mean(1)], 1))


class Tanima:
    def __init__(s, yol=MODEL_YOLU):
        dosyalar = sorted(os.path.join(yol, f) for f in os.listdir(yol) if f.endswith(".pt")) if os.path.isdir(yol) else [yol]
        s.netler = []
        for f in dosyalar:
            d = torch.load(f, weights_only=False, map_location="cpu")
            ozet = ([str(c) for c in d["siniflar"]], list(d["sutunlar"]), int(d["T"]))
            if not s.netler:
                s.siniflar, s.sutunlar, s.T = ozet
            elif ozet != (s.siniflar, s.sutunlar, s.T):
                raise ValueError(f"topluluk üyeleri uyuşmuyor: {f}")
            net = Net(d["mimari"], len(s.sutunlar), len(s.siniflar)); net.load_state_dict(d["state"]); net.eval()
            s.netler.append(net)
        s.bilgi = {"model": os.path.basename(yol) + (f" ({len(dosyalar)} model ortak karar)" if len(dosyalar) > 1 else ""),
                   "model_sayisi": len(dosyalar), "mimari": d["mimari"], "ozellik": d.get("ozellik"), "T": s.T,
                   "siniflar": s.siniflar, "fps": HEDEF_FPS}
        s.olasilik([np.zeros((s.T, oz.DIM), np.float32)])   # ısınma: ilk istekte ~200 ms ek gecikme olmasın (ölçüldü)

    # ---- öznitelik ----
    @staticmethod
    def izgara(kareler):
        """isle_yol ile aynı kural: t >= sonraki/12,5 olan İLK kare alınır, sonraki = floor(t*12,5)+1. t saniye, kayıt başından."""
        secilen, sonraki = [], 0
        t0 = kareler[0]["t"] if kareler else 0
        for k in kareler:
            t = (k["t"] - t0) / 1000.0
            if t + 1e-6 < sonraki / HEDEF_FPS:
                continue
            sonraki = int(np.floor(t * HEDEF_FPS + 1e-6)) + 1
            secilen.append(k)
        return secilen

    @staticmethod
    def kare_vektor(k):
        a = lambda L: np.asarray(L, np.float32) if L else None
        x, _ = oz.vektor_ham(a(k.get("poz")), a(k.get("sol")), a(k.get("sag")), [np.asarray(e, np.float32) for e in (k.get("ek") or [])])
        return x if x is not None else np.zeros(oz.DIM, np.float32)

    def ozellik(s, kareler, izgara_uygula=True):
        K = s.izgara(kareler) if izgara_uygula else kareler
        return np.stack([s.kare_vektor(k) for k in K]) if K else np.zeros((0, oz.DIM), np.float32)

    # ---- pencere + model ----
    def pencereler(s, A):
        """Kayıt T'den kısaysa son kare tekrarıyla tek pencere (veri_seti ile aynı). Uzunsa eğitimdeki gibi en hareketli,
        eli görünen, %50'den az örtüşen pencereler (k = n/(2T), en çok 3) seçilir; olasılıkları ortalanır."""
        T, n = s.T, len(A)
        h = vs.bilek_hizi(A, HEDEF_FPS) if n > 1 else np.zeros(n)
        if n <= T:
            W = np.concatenate([A, np.repeat(A[-1:], T - n, 0)]) if n < T else A
            return [W], [0], float(h.mean()) if n else 0.0
        bas = list(range(0, n - T + 1, 2))
        puan = np.array([h[b:b + T].mean() for b in bas])
        k = int(np.clip(round(n / (2 * T)), 1, 3))
        secilen = []
        for elli in (True, False):           # önce el eşiğini geçenler; hiç yoksa eşiksiz
            for j in np.argsort(-puan):
                if len(secilen) == k: break
                if elli and vs.el_orani(A[bas[j]:bas[j] + T]) < vs.EL_ESIK: continue
                if all(abs(bas[j] - b) >= T // 2 for b in secilen): secilen.append(bas[j])
            if secilen: break
        return [A[b:b + T] for b in secilen], secilen, float(puan[[bas.index(b) for b in secilen]].mean())

    @torch.no_grad()
    def olasilik(s, W):
        x = torch.tensor(np.stack(W)[:, :, s.sutunlar], dtype=torch.float32)
        return np.mean([torch.softmax(n(x), 1).mean(0).numpy() for n in s.netler], 0)   # pencereler ve modeller üzerinden ortalama

    def tahmin(s, kareler, izgara_uygula=True):
        t0 = time.perf_counter()
        A = s.ozellik(kareler, izgara_uygula)
        t1 = time.perf_counter()
        if len(A) == 0:
            return {"hata": "kare yok"}
        W, bas, hiz = s.pencereler(A)
        P = s.olasilik(W)
        t2 = time.perf_counter()
        el = float(((np.abs(A[:, 75:201]).sum(1) > 0)).mean())
        sira = np.argsort(-P)
        return {"top3": [{"sinif": s.siniflar[i], "olasilik": round(float(P[i]), 4)} for i in sira[:3]],
                "gelen_kare": len(kareler), "izgara_kare": int(len(A)), "pencere_bas": [int(b) for b in bas],
                "hareket": round(hiz, 3), "hareket_az": bool(hiz < vs.HIZ_MIN), "el_orani": round(el, 3),
                "sure_ms": {"ozellik": round((t1 - t0) * 1000, 1), "model": round((t2 - t1) * 1000, 1), "toplam": round((t2 - t0) * 1000, 1)},
                "_A": A}
