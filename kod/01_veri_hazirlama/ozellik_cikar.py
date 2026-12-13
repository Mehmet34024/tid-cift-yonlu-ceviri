"""Segmentlerden MediaPipe Holistic ile eklem noktası dizileri çıkarır (görüntü saklanmaz, yalnızca sayılar).
Girdi : veri_bilgisi/segmentler.csv  +  $TID_VERI/raw/<video>.mp4  +  $TID_VERI/modeller/holistic_landmarker.task
Çıktı : $TID_VERI/ozellik/<ifade>__<video>__<baslangic>.npy  -> (T, 201) float32
        veri_bilgisi/ozellik_indeks.csv (dosya, ifade, kisi, video, kare_sayisi, etkin_fps, el_dolu_orani)
Öznitelik (kare başına 201): beden üst 25 nokta x3 (75) + sol el 21x3 (63) + sağ el 21x3 (63).
Normalizasyon: omuz orta noktası merkez, omuz genişliği ölçek (kamera uzaklığı/konumundan bağımsız). El yoksa sıfır.
Yüz noktaları bu sürümde YOK (kapsam: el + beden hareketi); eklenmesi gelecek çalışma.
Kullanım: python ozellik_cikar.py [azami_segment_sayisi]   (mevcut .npy atlanır; kesilirse kaldığı yerden devam)
          python ozellik_cikar.py --el-yedek <desen>        (adı deseni içeren segmentleri Holistic + yedek HandLandmarker ile yeniden çıkarır)
Yedek el modeli: $TID_VERI/modeller/hand_landmarker.task (Holistic kavuşuk elleri kaçırıyor; ör. yt1_ozur 0,08 -> 0,72 kare)
"""
import csv, os, sys
import cv2, numpy as np
import mediapipe as mp
from mediapipe.tasks.python import vision as v, BaseOptions

VERI = os.environ.get("TID_VERI", r"C:\TID_proje")
KOK = os.path.join(os.path.dirname(__file__), "..", "..")
SEG = os.path.join(KOK, "veri_bilgisi", "segmentler.csv")
IND = os.path.join(KOK, "veri_bilgisi", "ozellik_indeks.csv")
CIK = os.path.join(VERI, "ozellik"); os.makedirs(CIK, exist_ok=True)
ADIM = 2          # her 2. kare (25 fps -> ~12,5 fps), hız için
NPOSE, DIM = 25, 25 * 3 + 21 * 3 * 2

def vektor(r, ek_eller=()):
    """ek_eller: yedek HandLandmarker'ın bulduğu eller (görüntü koordinatlı 21x3 diziler). Holistic bir eli kaçırdıysa
    boş yuvaya, bileği (nokta 0) en yakın beden bileğine (sol=poz15, sağ=poz16; ölçümle doğrulandı) göre yerleştirilir.
    Holistic'in zaten bulduğu ele yakın (aynı el) yedekler ve bileğe 1,5 omuz genişliğinden uzak olanlar atılır."""
    pose = np.zeros((NPOSE, 3), np.float32); sol = np.zeros((21, 3), np.float32); sag = np.zeros((21, 3), np.float32)
    if not r.pose_landmarks:
        return None, 0
    pose = np.array([[p.x, p.y, p.z] for p in r.pose_landmarks[:NPOSE]], np.float32)
    merkez = (pose[11] + pose[12]) / 2; olcek = np.linalg.norm(pose[11][:2] - pose[12][:2]) or 1.0
    def n(a): return (a - merkez) / olcek
    ham = {"sol": np.array([[p.x, p.y, p.z] for p in r.left_hand_landmarks], np.float32) if r.left_hand_landmarks else None,
           "sag": np.array([[p.x, p.y, p.z] for p in r.right_hand_landmarks], np.float32) if r.right_hand_landmarks else None}
    bilek = {"sol": pose[15, :2], "sag": pose[16, :2]}
    adaylar = [e for e in ek_eller if all(h is None or np.linalg.norm(e[0, :2] - h[0, :2]) > 0.2 * olcek for h in ham.values())]
    for yuva in sorted([k for k in ham if ham[k] is None], key=lambda k: min([np.linalg.norm(e[0, :2] - bilek[k]) for e in adaylar] or [9])):
        if not adaylar: break
        j = int(np.argmin([np.linalg.norm(e[0, :2] - bilek[yuva]) for e in adaylar]))
        if np.linalg.norm(adaylar[j][0, :2] - bilek[yuva]) < 1.5 * olcek:
            ham[yuva] = adaylar.pop(j)
    pose = n(pose); dolu = 0
    if ham["sol"] is not None: sol = n(ham["sol"]); dolu += 1
    if ham["sag"] is not None: sag = n(ham["sag"]); dolu += 1
    return np.concatenate([pose.ravel(), sol.ravel(), sag.ravel()]), dolu

def isle(video, b, e, el_yedek=False):
    cap = cv2.VideoCapture(os.path.join(VERI, "raw", video + ".mp4"))
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(b * fps))
    o = v.HolisticLandmarkerOptions(base_options=BaseOptions(model_asset_path=os.path.join(VERI, "modeller", "holistic_landmarker.task")),
                                    running_mode=v.RunningMode.VIDEO)
    m = v.HolisticLandmarker.create_from_options(o)
    em = v.HandLandmarker.create_from_options(v.HandLandmarkerOptions(   # yedek el modeli (kavuşuk eller vb. için)
        base_options=BaseOptions(model_asset_path=os.path.join(VERI, "modeller", "hand_landmarker.task")),
        running_mode=v.RunningMode.VIDEO, num_hands=2)) if el_yedek else None
    k0, k1 = int(b * fps), int(e * fps); X, dolu = [], 0
    for k in range(k0, k1):
        ok, kare = cap.read()
        if not ok: break
        if (k - k0) % ADIM: continue
        im = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(kare, cv2.COLOR_BGR2RGB)); ts = int((k - k0) / fps * 1000)
        res = m.detect_for_video(im, ts)
        ek = []
        if em and not (res.left_hand_landmarks and res.right_hand_landmarks):
            ek = [np.array([[p.x, p.y, p.z] for p in el], np.float32) for el in em.detect_for_video(im, ts).hand_landmarks]
        x, d = vektor(res, ek)
        X.append(x if x is not None else np.zeros(DIM, np.float32)); dolu += d
    m.close(); cap.release(); em and em.close()
    return np.array(X, np.float32), fps / ADIM, dolu / max(1, 2 * len(X))

if __name__ == "__main__":
    desen = None   # --el-yedek <desen>: adı deseni içeren segmentleri yedek el modeliyle YENİDEN çıkarır (üzerine yazar)
    if "--el-yedek" in sys.argv:
        i = sys.argv.index("--el-yedek"); desen = sys.argv[i + 1]; del sys.argv[i:i + 2]
    azami = int(sys.argv[1]) if len(sys.argv) > 1 else 10**9
    segler = list(csv.DictReader(open(SEG, encoding="utf-8-sig")))
    DIG = os.path.join(KOK, "veri_bilgisi", "diger_segmentler.csv")   # sözlük dışı işaretler (reddetme sınıfı)
    if os.path.exists(DIG): segler += list(csv.DictReader(open(DIG, encoding="utf-8-sig")))
    indeks = {r["dosya"]: r for r in csv.DictReader(open(IND, encoding="utf-8-sig"))} if os.path.exists(IND) else {}
    yapilan = 0
    for s in segler:
        ad = f'{s["ifade"]}__{s["video"]}__{float(s["baslangic_sn"]):.1f}.npy'
        yeniden = desen is not None and desen in ad
        if desen is not None and not yeniden: continue
        if (os.path.exists(os.path.join(CIK, ad)) and not yeniden) or yapilan >= azami: continue
        X, fps, el = isle(s["video"], float(s["baslangic_sn"]), float(s["bitis_sn"]), el_yedek=yeniden)
        np.save(os.path.join(CIK, ad), X)
        indeks[ad] = dict(dosya=ad, ifade=s["ifade"], kisi=s["kisi"], video=s["video"], kare_sayisi=len(X), etkin_fps=round(fps, 1), el_dolu_orani=round(el, 2))
        yapilan += 1; print(ad, len(X), "kare, el_dolu", round(el, 2), flush=True)
    with open(IND, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["dosya", "ifade", "kisi", "video", "kare_sayisi", "etkin_fps", "el_dolu_orani"])
        w.writeheader(); w.writerows(indeks.values())
    print("bitti:", yapilan, "segment")
