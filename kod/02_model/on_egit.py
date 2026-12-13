r"""AUTSL (226 TİD işareti, 43 kişi) ile "çekirdek" ön eğitimi.
Amaç: model genel işaret hareketini (el şekli/yolu, beden) çok kişiden öğrensin; sonra egit.py --on-egitim ile 12 ifadeye ince ayar.
Bölme: AUTSL'nin resmî kişi bağımsız bölmesi (train / val / test kişileri ayrı). En iyi val doğruluğundaki ağırlıklar saklanır.
Mimari: egit.py'deki Net ile AYNI (GRU/LSTM 2x128, aynı katman adları) -> rnn ağırlıkları doğrudan aktarılır; yalnızca çıkış katmanı farklı.
Kullanım: python on_egit.py [gru|lstm] [epoch] [--ozellik temel]
Çıktı : $TID_VERI/modeller/on_egitim_autsl_<mimari>_<ozellik>.pt ; sonuclar/on_egitim_autsl_<mimari>_<ozellik>.json
"""
import json, os, sys, time
import numpy as np, torch, torch.nn as nn
_arg = sys.argv[:]; sys.argv = ["egit.py", "gru", "40"] + (["--ozellik", _arg[_arg.index("--ozellik") + 1]] if "--ozellik" in _arg else [])
sys.path.insert(0, os.path.dirname(__file__))
import egit as e   # aynalama / veri artırma / sütun seçimi aynı olsun diye
sys.argv = [a for a in _arg if a not in ("--ozellik", e.OZELLIK)]

MIMARI = sys.argv[1] if len(sys.argv) > 1 else "gru"
EPOCH = int(sys.argv[2]) if len(sys.argv) > 2 else 30
torch.manual_seed(0); np.random.seed(0); torch.set_num_threads(16)
D = np.load(os.path.join(e.VERI, "autsl_veriseti.npz"))
X = np.ascontiguousarray(D["X"][:, :, e.OZ_SUTUN[e.OZELLIK]].astype(np.float32)); y = D["y"]; B = D["bolum"]; K = int(y.max()) + 1

class Net(nn.Module):
    def __init__(s, girdi, k, mimari):
        super().__init__()
        R = nn.GRU if mimari == "gru" else nn.LSTM
        s.rnn = R(girdi, 128, 2, batch_first=True, dropout=0.3)
        s.fc = nn.Sequential(nn.Dropout(0.3), nn.Linear(256, k))
    def forward(s, x):
        o, _ = s.rnn(x)
        return s.fc(torch.cat([o[:, -1], o.mean(1)], 1))

@torch.no_grad()
def dogruluk(net, idx):
    net.eval(); P = []
    for i in range(0, len(idx), 512): P.append(net(torch.tensor(X[idx[i:i + 512]])).argmax(1).numpy())
    P = np.concatenate(P); return float((P == y[idx]).mean()), P

if __name__ == "__main__":
    tr, va, te = (np.where(B == b)[0] for b in ("train", "val", "test"))
    print(f"AUTSL: train {len(tr)} / val {len(va)} / test {len(te)} | sınıf {K} | öznitelik {X.shape[2]} ({e.OZELLIK})", flush=True)
    net = Net(X.shape[2], K, MIMARI); opt = torch.optim.AdamW(net.parameters(), 2e-3, weight_decay=1e-3)
    adim = EPOCH * ((len(tr) + 63) // 64); sch = torch.optim.lr_scheduler.OneCycleLR(opt, 2e-3, total_steps=adim)
    kayip = nn.CrossEntropyLoss(label_smoothing=0.1); en_iyi, en_iyi_durum, gecmis, t0 = -1, None, [], time.time()
    for ep in range(EPOCH):
        net.train(); p = np.random.permutation(tr)
        for i in range(0, len(p), 64):
            b = p[i:i + 64]
            xb = torch.tensor(np.stack([e.arttir(X[j]) for j in b])); yb = torch.tensor(y[b])
            opt.zero_grad(); kayip(net(xb), yb).backward(); nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step(); sch.step()
        v, _ = dogruluk(net, va); gecmis.append(round(v, 4))
        if v > en_iyi: en_iyi, en_iyi_durum, en_iyi_ep = v, {k: t.clone() for k, t in net.state_dict().items()}, ep
        print(f"epoch {ep + 1}/{EPOCH} val {v:.3f} (en iyi {en_iyi:.3f}) {time.time() - t0:.0f} sn", flush=True)
    net.load_state_dict(en_iyi_durum); t, P = dogruluk(net, te)
    ad = f"on_egitim_autsl_{MIMARI}_{e.OZELLIK}"
    torch.save({"state": en_iyi_durum, "mimari": MIMARI, "ozellik": e.OZELLIK, "sutunlar": e.OZ_SUTUN[e.OZELLIK], "siniflar": list(D["siniflar"]), "T": X.shape[1]},
               os.path.join(e.VERI, "modeller", ad + ".pt"))
    sonuc = {"mimari": MIMARI, "ozellik": e.OZELLIK, "epoch": EPOCH, "en_iyi_epoch": en_iyi_ep + 1, "val_dogruluk": round(en_iyi, 4),
             "test_dogruluk_gorulmeyen_kisi": round(t, 4), "val_gecmis": gecmis, "n": {"train": len(tr), "val": len(va), "test": len(te)}}
    json.dump(sonuc, open(os.path.join(e.KOK, "sonuclar", ad + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(sonuc, ensure_ascii=False)); print("toplam", round(time.time() - t0), "sn")
