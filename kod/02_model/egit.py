r"""GRU/LSTM sınıflandırıcı: eğitim + iki protokollü değerlendirme.
 A) KAYIT bazlı: aynı segmentin pencereleri aynı tarafta; kişi eğitimde GÖRÜLEBİLİR (eğitimde görülen kişi sonucu).
 B) KİŞİ bazlı: GroupKFold(k=4); test kişileri eğitimde HİÇ yok (eğitimde görülmeyen kişi sonucu, öneri hedefi).
Kullanım: python egit.py [gru|lstm] [epoch] [--on-egitim <pt>] [--ek-veri <npz>]   Çıktı: sonuclar/model_sonuclari.json, sonuclar/karisiklik_*.png, $TID_VERI/modeller/<mimari>_tid.pt
          python egit.py gru 40 --tohum 3 [--veri C:\TID_proje\veriseti_onceki_373.npz] [--etiket 373]
            -> yalnızca sonuclar/tohum/<mimari>_<etiket>_t<tohum>.json (demo modeli/grafikler yazılmaz).
          --ozellik temel|yuz_nokta|blend|hepsi : v2 verisinde sütun alt kümesi (temel = beden+eller 201; yuz_nokta = +21 yüz noktası;
            blend = +52 yüz ifadesi katsayısı; hepsi = 316). v1 verisinde yalnızca temel.
            Tohum yalnızca EĞİTİM rastgeleliğini (başlangıç ağırlıkları, karıştırma, veri artırma) değiştirir; A/B test bölmeleri sabit.
"""
import json, os, sys, time
import numpy as np, torch, torch.nn as nn
from sklearn.metrics import accuracy_score, f1_score, confusion_matrix
from sklearn.model_selection import GroupKFold

def _secenek(ad, varsayilan=None):
    if ad in sys.argv:
        i = sys.argv.index(ad); deger = sys.argv[i + 1]; del sys.argv[i:i + 2]; return deger
    return varsayilan

VERI = os.environ.get("TID_VERI", r"C:\TID_proje")
KOK = os.path.join(os.path.dirname(__file__), "..", "..")
TOHUM = _secenek("--tohum"); ETIKET = _secenek("--etiket", "guncel")
VERI_DOSYA = _secenek("--veri", os.path.join(VERI, "veriseti_v2.npz"))   # v1 için: --veri ...\veriseti.npz
ON_EGITIM = _secenek("--on-egitim")   # ön eğitilmiş ağırlıklar (on_egit.py çıktısı .pt): rnn katmanları buradan başlar
EK_VERI = _secenek("--ek-veri")       # yalnızca EĞİTİME eklenen dış veri (.npz; ör. autsl_ek_bizim.npz); test/ölçüm her zaman kendi verimizde
LR = float(_secenek("--lr", "2e-3"))  # öğrenme oranı (çıkış katmanı; --rnn-lr yoksa tüm ağ)
RNN_LR = _secenek("--rnn-lr")         # ön eğitilmiş rnn katmanları için ayrı (genelde daha düşük) öğrenme oranı
EK_ADET = _secenek("--ek-adet")       # her epoch'ta ek veriden rastgele bu kadar örnek (yoksa hepsi) -> ek veri kendi verimizi bastırmasın
EK_TEST = _secenek("--ek-test")       # dış TEST verisi (.npz; ör. autsl_s2_test.npz = AUTSL'nin görülmeyen 6 kişisi): C protokolü
                                      # = tüm kendi verimiz + ek veriyle eğit, bu kümede ölç (eğitime HİÇ girmez)
EK_TEST_BOZUK = _secenek("--ek-test-bozuk")   # isteğe bağlı 2. dış test (aynı örneklerin kötü koşul benzetimli hâli; autsl_bozuk.py): C_bozuk
MODEL_CIKTI = _secenek("--model-cikti")   # tohum çalıştırmasında son modeli (tüm veri) bu .pt yoluna da kaydet (topluluk üyeleri için)
PROTOKOL = _secenek("--protokol", "ABC")   # ör. "BC": A atlanır (deney süresini kısaltır; ölçülen protokoller değişmez)
OLASILIK = "--olasilik" in sys.argv       # tohum çalıştırmasında B ve C olasılıklarını .npz yaz (topluluk/karışıklık analizi)
if OLASILIK: sys.argv.remove("--olasilik")
ARTIRMA = _secenek("--artirma", "eski")    # eski | guclu (dönme, eksen ölçeği, kayma, zaman bükme, el düşürme)
SINIF_AGIRLIK = _secenek("--sinif-agirlik", "kok")   # kok (varsayılan: (max/n)^0.5) | tam ((max/n)^1) | yok
EK_AGIRLIK = float(_secenek("--ek-agirlik", "1"))  # ek (dış) veri örneklerinin kayıptaki ağırlığı
MIMARI = sys.argv[1] if len(sys.argv) > 1 else "gru"
EPOCH = int(sys.argv[2]) if len(sys.argv) > 2 else 40
_t = int(TOHUM or 0); torch.manual_seed(_t); np.random.seed(_t); torch.set_num_threads(4)
D = np.load(VERI_DOSYA)
X, y, G, S, SIN = D["X"], D["y"], D["grup"], D["segment"], list(D["siniflar"])
K = len(SIN)
POSE_CIFT = [(1,2),(3,4),(5,6),(7,8),(9,10),(11,12),(13,14),(15,16),(17,18),(19,20),(21,22),(23,24)]
# v2 (316 öznitelik) düzeni: bkz. kod/01_veri_hazirlama/ozellik_cikar_v2.py
BS_AD = ["_neutral", "browDownLeft", "browDownRight", "browInnerUp", "browOuterUpLeft", "browOuterUpRight", "cheekPuff", "cheekSquintLeft",
         "cheekSquintRight", "eyeBlinkLeft", "eyeBlinkRight", "eyeLookDownLeft", "eyeLookDownRight", "eyeLookInLeft", "eyeLookInRight",
         "eyeLookOutLeft", "eyeLookOutRight", "eyeLookUpLeft", "eyeLookUpRight", "eyeSquintLeft", "eyeSquintRight", "eyeWideLeft", "eyeWideRight",
         "jawForward", "jawLeft", "jawOpen", "jawRight", "mouthClose", "mouthDimpleLeft", "mouthDimpleRight", "mouthFrownLeft", "mouthFrownRight",
         "mouthFunnel", "mouthLeft", "mouthLowerDownLeft", "mouthLowerDownRight", "mouthPressLeft", "mouthPressRight", "mouthPucker", "mouthRight",
         "mouthRollLower", "mouthRollUpper", "mouthShrugLower", "mouthShrugUpper", "mouthSmileLeft", "mouthSmileRight", "mouthStretchLeft",
         "mouthStretchRight", "mouthUpperUpLeft", "mouthUpperUpRight", "noseSneerLeft", "noseSneerRight"]
OZ_SUTUN = {"temel": list(range(201)), "yuz_nokta": list(range(264)), "blend": list(range(201)) + list(range(264, 316)), "hepsi": list(range(316))}
OZELLIK = _secenek("--ozellik", "temel")   # 5 tohum: yüz eklemek B'yi artırmadı (DEVIR.txt)
X = np.ascontiguousarray(X[:, :, OZ_SUTUN[OZELLIK]])
N = len(y)                       # kendi verimiz: X[:N]; y, G, S yalnızca kendi verimizin etiketleri
Y_ALL, EK_IDX = y, np.array([], int)
if EK_VERI:                      # dış veri X'in sonuna eklenir; yalnızca egit() içinde eğitim kümesine katılır
    _E = np.load(EK_VERI); assert list(_E["siniflar"]) == SIN, "ek verinin sınıf listesi farklı"
    X = np.ascontiguousarray(np.concatenate([X, _E["X"][:, :, OZ_SUTUN[OZELLIK]].astype(X.dtype)]))
    Y_ALL = np.concatenate([y, _E["y"]]); EK_IDX = np.arange(N, len(Y_ALL))
TEST_IDX, Y_TEST = np.array([], int), np.array([], int)
if EK_TEST:                      # dış test verisi X'in en sonuna eklenir; yalnızca tahmin() ile kullanılır, Y_ALL'a girmez
    _T = np.load(EK_TEST); assert list(_T["siniflar"]) == SIN, "ek test verisinin sınıf listesi farklı"
    TEST_IDX = np.arange(len(X), len(X) + len(_T["y"])); Y_TEST = _T["y"]
    X = np.ascontiguousarray(np.concatenate([X, _T["X"][:, :, OZ_SUTUN[OZELLIK]].astype(X.dtype)]))
TEST2_IDX, Y_TEST2 = np.array([], int), np.array([], int)
if EK_TEST_BOZUK:
    assert EK_TEST, "--ek-test-bozuk yalnızca --ek-test ile birlikte"
    _T2 = np.load(EK_TEST_BOZUK); assert list(_T2["siniflar"]) == SIN, "bozuk test verisinin sınıf listesi farklı"
    TEST2_IDX = np.arange(len(X), len(X) + len(_T2["y"])); Y_TEST2 = _T2["y"]
    X = np.ascontiguousarray(np.concatenate([X, _T2["X"][:, :, OZ_SUTUN[OZELLIK]].astype(X.dtype)]))

def _ayna_tablosu(sutunlar):
    """Aynalama: hedef sütun i <- kaynak sütun P[i], işaret S[i]. Tam 316'lık tablodan seçili sütunlara indirgenir."""
    P, Sg = np.arange(316), np.ones(316, np.float32)
    nokta = lambda a, b: [(3 * a + k, 3 * b + k) for k in range(3)]
    ciftler = [c for a, b in POSE_CIFT for c in nokta(a, b)]
    ciftler += [c for j in range(21) for c in nokta(25 + j, 46 + j)]            # sol el <-> sağ el
    ciftler += [c for j in range(8) for c in nokta(67 + j, 75 + j)]             # yüz: sağ/sol simetrik çiftler (ilk 8 <-> sonraki 8)
    ciftler += [(264 + i, 264 + BS_AD.index(a.replace("Left", "Right"))) for i, a in enumerate(BS_AD) if a.endswith("Left")]
    for a, b in ciftler: P[a], P[b] = b, a
    Sg[0:264:3] = -1                                                            # tüm noktalarda x ters (blendshape'lerde değil)
    yer = {c: i for i, c in enumerate(sutunlar)}
    return np.array([yer[P[c]] for c in sutunlar]), Sg[sutunlar]
AYNA_P, AYNA_S = _ayna_tablosu(OZ_SUTUN[OZELLIK])

def aynala(W):  # sağ-sol aynalama: x'i ters çevir, sol/sağ noktaları, elleri, yüz çiftlerini ve Left/Right blendshape'leri yer değiştir
    return W[:, AYNA_P] * AYNA_S

def arttir(W):
    if np.random.rand() < 0.3: W = aynala(W)
    W = W * np.random.uniform(0.9, 1.1) + np.random.normal(0, 0.01, W.shape).astype(np.float32)
    f = np.random.uniform(0.8, 1.25)  # hız değişimi: zaman ekseninde yeniden örnekle
    idx = np.clip((np.arange(len(W)) * f).astype(int), 0, len(W) - 1)
    return W[idx].astype(np.float32)

NOKTA_SUTUN = min(len(OZ_SUTUN[OZELLIK]), 201)   # ilk 201 sütun = 67 nokta x 3 (beden 25 + sol el 21 + sağ el 21)
def arttir_guclu(W):
    if np.random.rand() < 0.3: W = aynala(W)
    W = W.copy(); P = W[:, :NOKTA_SUTUN].reshape(len(W), -1, 3); dolu = np.abs(P).sum(2, keepdims=True) > 0   # eksik el = sıfır, sıfır kalsın
    a = np.deg2rad(np.random.uniform(-15, 15)); c, s = np.cos(a), np.sin(a)
    x, yy = P[..., 0].copy(), P[..., 1].copy(); P[..., 0], P[..., 1] = c * x - s * yy, s * x + c * yy        # x-y düzleminde dönme
    P[..., 0] *= np.random.uniform(0.85, 1.15); P[..., 1] *= np.random.uniform(0.85, 1.15)                  # eksen başına ölçek
    P[..., :2] += np.random.uniform(-0.1, 0.1, 2)                                                            # kayma
    P += np.random.normal(0, 0.015, P.shape)
    if np.random.rand() < 0.3:                                                                               # bir eli bir süre düşür (algılama kaybı)
        el = np.random.choice([1, 2]); b0 = np.random.randint(0, len(W)); u = np.random.randint(3, len(W) // 2)
        sl = slice(25, 46) if el == 1 else slice(46, 67); dolu[b0:b0 + u, sl] = False
    W[:, :NOKTA_SUTUN] = (P * dolu).reshape(len(W), -1)
    n = len(W); f = np.random.uniform(0.7, 1.4); bas = np.random.uniform(0, n - n * f) if f < 1 else 0.0   # hız + yavaşlatmada rastgele başlangıç
    t = bas + np.arange(n) * f + np.random.normal(0, 0.3, n).cumsum() * 0.2                                 # hafif doğrusal olmayan bükme
    idx = np.clip(np.sort(t).astype(int), 0, n - 1)
    return W[idx].astype(np.float32)
if ARTIRMA == "guclu": arttir = arttir_guclu

class Net(nn.Module):
    def __init__(s, mimari):
        super().__init__()
        R = nn.GRU if mimari == "gru" else nn.LSTM
        s.rnn = R(X.shape[2], 128, 2, batch_first=True, dropout=0.3)
        s.fc = nn.Sequential(nn.Dropout(0.3), nn.Linear(256, K))
    def forward(s, x):
        o, _ = s.rnn(x)
        return s.fc(torch.cat([o[:, -1], o.mean(1)], 1))

def egit(tr, mimari=MIMARI, epoch=EPOCH):
    net = Net(mimari)
    if ON_EGITIM:
        O = torch.load(ON_EGITIM, weights_only=False)
        assert O["mimari"] == mimari and O["sutunlar"] == OZ_SUTUN[OZELLIK], "ön eğitim mimarisi/öznitelikleri uyuşmuyor"
        net.rnn.load_state_dict({k[4:]: v for k, v in O["state"].items() if k.startswith("rnn.")})
    gruplar = ([{"params": net.rnn.parameters(), "lr": float(RNN_LR)}, {"params": net.fc.parameters(), "lr": LR}] if RNN_LR
               else [{"params": net.parameters(), "lr": LR}])
    opt = torch.optim.AdamW(gruplar, LR, weight_decay=1e-3)
    y = Y_ALL; ek_adet = min(int(EK_ADET), len(EK_IDX)) if EK_ADET else len(EK_IDX)
    sayi = np.bincount(np.concatenate([y[tr], y[EK_IDX]]), minlength=K).astype(float) + 1
    agirlik = torch.tensor((sayi.max() / sayi) ** {"kok": 0.5, "tam": 1.0, "yok": 0.0}[SINIF_AGIRLIK], dtype=torch.float32)
    kayip = nn.CrossEntropyLoss(weight=agirlik, label_smoothing=0.05)
    if EK_AGIRLIK != 1:   # ek örneklere ayrı ağırlık: örnek başına kayıp, sınıf ağırlığıyla normalize ağırlıklı ortalama
        _ka = nn.CrossEntropyLoss(weight=agirlik, label_smoothing=0.05, reduction="none"); _ek = set(EK_IDX.tolist())
        def kayip(out, yb, b):
            w = torch.tensor([EK_AGIRLIK if j in _ek else 1.0 for j in b], dtype=torch.float32) * agirlik[yb]
            return (_ka(out, yb) * w / agirlik[yb]).sum() / w.sum()
    else:
        _k0 = kayip; kayip = lambda out, yb, b: _k0(out, yb)
    for ep in range(epoch):
        ek = np.random.choice(EK_IDX, ek_adet, replace=False) if ek_adet < len(EK_IDX) else EK_IDX
        net.train(); p = np.random.permutation(np.concatenate([tr, ek]))
        for i in range(0, len(p), 32):
            b = p[i:i + 32]
            xb = torch.tensor(np.stack([arttir(X[j]) for j in b])); yb = torch.tensor(y[b])
            opt.zero_grad(); kayip(net(xb), yb, b).backward(); opt.step()
    return net

@torch.no_grad()
def tahmin(net, idx):
    net.eval(); return torch.softmax(net(torch.tensor(X[idx])), 1).numpy()

def olc(yt, P):
    top1 = P.argmax(1); top3 = np.argsort(-P, 1)[:, :3]
    sozluk = yt != SIN.index("isaret_yok")
    return dict(dogruluk=round(accuracy_score(yt, top1), 3), makro_f1=round(f1_score(yt, top1, average="macro", labels=sorted(set(yt)), zero_division=0), 3),
                top3=round(float(np.mean([t in r for t, r in zip(yt, top3)])), 3),
                sozluk_ifadeleri_dogruluk=round(accuracy_score(yt[sozluk], top1[sozluk]), 3), n=int(len(yt)))

def rapor(ad, yt, P):
    r = olc(yt, P); cm = confusion_matrix(yt, P.argmax(1), labels=range(K))
    r["sinif_basina_recall"] = {SIN[i]: round(float(cm[i, i] / cm[i].sum()), 2) for i in range(K) if cm[i].sum()}
    if TOHUM is not None: return r
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    plt.figure(figsize=(8, 7)); plt.imshow(cm / np.maximum(cm.sum(1, keepdims=True), 1), cmap="Blues"); plt.xticks(range(K), SIN, rotation=70, ha="right"); plt.yticks(range(K), SIN)
    plt.title(f"{MIMARI.upper()} {ad} (satır=gerçek, sütun=tahmin)"); plt.tight_layout(); plt.savefig(os.path.join(KOK, "sonuclar", f"karisiklik_{MIMARI}_{ad}.png"), dpi=110); plt.close()
    return r

if __name__ == "__main__":
    t0 = time.time(); sonuc = {"mimari": MIMARI, "epoch": EPOCH, "pencere": int(len(y)), "siniflar": SIN, "ozellik": OZELLIK, "veri": VERI_DOSYA, "on_egitim": ON_EGITIM, "ek_veri": EK_VERI, "ek_ornek": int(len(EK_IDX)), "lr": LR, "rnn_lr": RNN_LR, "ek_adet": EK_ADET}
    # A) kayıt bazlı
    rng = np.random.RandomState(0); test_seg = set()
    for c in range(K):
        sg = sorted(set(S[y == c]))
        if len(sg) >= 2: test_seg |= set(rng.choice(sg, max(1, round(0.25 * len(sg))), replace=False))
    te = np.array([s in test_seg for s in S]); tr_i, te_i = np.where(~te)[0], np.where(te)[0]
    if "A" in PROTOKOL:
        net = egit(tr_i); sonuc["A_kayit_bazli_gorulen_kisi"] = rapor("A_kayit", y[te_i], tahmin(net, te_i)); print("A", sonuc["A_kayit_bazli_gorulen_kisi"], round(time.time() - t0), "sn", flush=True)
    sonuc.update({"artirma": ARTIRMA, "sinif_agirlik": SINIF_AGIRLIK, "ek_agirlik": EK_AGIRLIK, "protokol": PROTOKOL})
    # B) kişi bazlı (görülmeyen kişi)
    P = np.zeros((len(y), K))
    if "B" in PROTOKOL:
        for f, (a, b) in enumerate(GroupKFold(4).split(np.zeros(N), y, G)):
            P[b] = tahmin(egit(a), b); print("fold", f, round(time.time() - t0), "sn", flush=True)
        sonuc["B_kisi_bazli_gorulmeyen_kisi"] = rapor("B_kisi", y, P)
    son = None
    if EK_TEST:   # C) dış test (ör. AUTSL'nin görülmeyen kişileri): tüm kendi verimiz + ek veriyle eğitilen model (= demo modeli)
        son = egit(np.arange(N)); sonuc["C_dis_test_gorulmeyen_kisi"] = rapor("C_dis_test", Y_TEST, tahmin(son, TEST_IDX))
        sonuc["ek_test"] = EK_TEST; print("C", sonuc["C_dis_test_gorulmeyen_kisi"], round(time.time() - t0), "sn", flush=True)
        if EK_TEST_BOZUK:
            sonuc["C_bozuk_kotu_kosul_gorulmeyen_kisi"] = rapor("C_bozuk", Y_TEST2, tahmin(son, TEST2_IDX)); sonuc["ek_test_bozuk"] = EK_TEST_BOZUK
            print("C_bozuk", sonuc["C_bozuk_kotu_kosul_gorulmeyen_kisi"], flush=True)
    if TOHUM is not None:   # tohum taraması: yalnızca ölçümleri yaz
        if MODEL_CIKTI:
            son = son if son is not None else egit(np.arange(N)); os.makedirs(os.path.dirname(os.path.abspath(MODEL_CIKTI)), exist_ok=True)
            torch.save({"state": son.state_dict(), "siniflar": SIN, "mimari": MIMARI, "T": X.shape[1], "ozellik": OZELLIK, "sutunlar": OZ_SUTUN[OZELLIK]}, MODEL_CIKTI)
        sonuc["tohum"] = _t; os.makedirs(os.path.join(KOK, "sonuclar", "tohum"), exist_ok=True)
        if OLASILIK:
            np.savez(os.path.join(KOK, "sonuclar", "tohum", f"{MIMARI}_{ETIKET}_t{_t}_olasilik.npz"), B=P, yB=y, gB=G, sB=S,
                     C=tahmin(son, TEST_IDX) if son is not None else np.zeros((0, K)), yC=Y_TEST, siniflar=np.array(SIN),
                     **({"C2": tahmin(son, TEST2_IDX), "yC2": Y_TEST2} if EK_TEST_BOZUK else {}))
        json.dump(sonuc, open(os.path.join(KOK, "sonuclar", "tohum", f"{MIMARI}_{ETIKET}_t{_t}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("tohum", _t, ETIKET, json.dumps({k: {m: v[m] for m in ("dogruluk", "makro_f1", "sozluk_ifadeleri_dogruluk")} for k, v in sonuc.items() if k[:2] in ("A_", "B_", "C_")})); sys.exit()
    # son model: tüm veriyle (demo için; C çalıştıysa aynı model)
    son = son if son is not None else egit(np.arange(len(y))); os.makedirs(os.path.join(VERI, "modeller"), exist_ok=True)
    torch.save({"state": son.state_dict(), "siniflar": SIN, "mimari": MIMARI, "T": X.shape[1], "ozellik": OZELLIK, "sutunlar": OZ_SUTUN[OZELLIK]}, os.path.join(VERI, "modeller", f"{MIMARI}_tid.pt"))
    json.dump(sonuc, open(os.path.join(KOK, "sonuclar", f"model_sonuclari_{MIMARI}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in sonuc.items() if k[0] in "AB"}, ensure_ascii=False)); print("toplam", round(time.time() - t0), "sn")
