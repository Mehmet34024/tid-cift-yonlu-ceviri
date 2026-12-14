"""Öznitelik çıkarma v2: sabit 12,5 fps zaman örneklemesi + yedek el modeli + yüz bilgisi.
v1'den farklar (v1: ozellik_cikar.py, $TID_VERI/ozellik, 201 öznitelik; olduğu gibi korunuyor):
 1) Örnekleme: "her 2. kare" yerine sabit zaman ızgarası (12,5 fps). v1'de 25/30/50 fps videolar 12,5/15/25 fps veriyordu
    (25 fps'li segmentlerde pencere sürenin yarısı). Tarayıcıdaki canlı tanıma da aynı ızgarayı kullanmalı.
 2) Yedek el: Holistic bir eli kaçırırsa HandLandmarker (hand_landmarker.task); bilek yakınlığına göre sol/sağ yuvaya (bkz. vektor).
 3) Yüz: 21 seçili nokta (kaş, göz, ağız, burun, çene; yüze göre normalize) + 52 yüz ifadesi katsayısı (blendshape, 0-1).
Kare başına 316 öznitelik:
   [0:75]    beden üst 25 nokta x3       (omuz merkezli, omuz genişliğine ölçekli)
   [75:138]  sol el 21x3, [138:201] sağ el 21x3   (aynı normalizasyon; el yoksa 0)
   [201:264] yüz 21 nokta x3             (burun ucu merkezli, dış göz köşeleri arası uzaklığa ölçekli; yüz yoksa 0)
   [264:316] 52 blendshape               (MediaPipe sırası; yüz yoksa 0)
Çıktı : $TID_VERI/ozellik_v2/<ifade>__<video>__<baslangic>.npy ; veri_bilgisi/ozellik_indeks_v2.csv
Kullanım: python ozellik_cikar_v2.py [--parca i/n]   (mevcut .npy atlanır; --parca ile paralel çalıştırılabilir;
          indeks her çalıştırmada klasördeki TÜM .npy'lerden yeniden kurulur -> parçalar bittikten sonra bir kez parçasız çalıştırın)
"""
import csv, os, sys
import cv2, numpy as np
import mediapipe as mp
from mediapipe.tasks.python import vision as v, BaseOptions

VERI = os.environ.get("TID_VERI", r"C:\TID_proje")
KOK = os.path.join(os.path.dirname(__file__), "..", "..")
SEG = os.path.join(KOK, "veri_bilgisi", "segmentler.csv")
DIG = os.path.join(KOK, "veri_bilgisi", "diger_segmentler.csv")
YEDEKSIZ = "--yedeksiz" in sys.argv   # karşılaştırma için: yedek el modeli KAPALI -> ozellik_v2_yedeksiz/, ozellik_indeks_v2_yedeksiz.csv
_EK = "_v2_yedeksiz" if YEDEKSIZ else "_v2"
IND = os.path.join(KOK, "veri_bilgisi", f"ozellik_indeks{_EK}.csv")
CIK = os.path.join(VERI, f"ozellik{_EK}"); os.makedirs(CIK, exist_ok=True)
HEDEF_FPS = 12.5
NPOSE = 25
# Yüz noktaları (MediaPipe face mesh): (kişinin sağı, solu) simetrik çiftler + orta çizgi. Aynalama için sıra önemli.
YUZ_CIFT = [(70, 300), (105, 334), (107, 336),      # kaş: dış, orta, iç
            (159, 386), (145, 374), (33, 263), (133, 362),   # göz: üst, alt, dış köşe, iç köşe
            (61, 291)]                                # ağız köşeleri
YUZ_ORTA = [13, 14, 1, 152, 10]                       # üst dudak, alt dudak, burun ucu, çene, alın
YUZ_NOKTA = [a for a, _ in YUZ_CIFT] + [b for _, b in YUZ_CIFT] + YUZ_ORTA   # 21 nokta
DIM = NPOSE * 3 + 21 * 3 * 2 + len(YUZ_NOKTA) * 3 + 52   # 316

def el_yerlestir(ham, ek_eller, pose, olcek):
    """Holistic'in kaçırdığı el yuvasına yedek modelin elini koyar (bilek nokta 0 en yakın poz bileğine: sol=15, sağ=16)."""
    bilek = {"sol": pose[15, :2], "sag": pose[16, :2]}
    adaylar = [e for e in ek_eller if all(h is None or np.linalg.norm(e[0, :2] - h[0, :2]) > 0.2 * olcek for h in ham.values())]
    for yuva in sorted([k for k in ham if ham[k] is None], key=lambda k: min([np.linalg.norm(e[0, :2] - bilek[k]) for e in adaylar] or [9])):
        if not adaylar: break
        j = int(np.argmin([np.linalg.norm(e[0, :2] - bilek[yuva]) for e in adaylar]))
        if np.linalg.norm(adaylar[j][0, :2] - bilek[yuva]) < 1.5 * olcek:
            ham[yuva] = adaylar.pop(j)
    return ham

def vektor(r, ek_eller=()):
    _d = lambda L: np.array([[p.x, p.y, p.z] for p in L], np.float32) if L else None
    return vektor_ham(_d(r.pose_landmarks), _d(r.left_hand_landmarks), _d(r.right_hand_landmarks), ek_eller,
                      _d(r.face_landmarks), np.array([c.score for c in r.face_blendshapes], np.float32) if r.face_blendshapes else None)

def vektor_ham(pose, sol_el, sag_el, ek_eller=(), yuz_ham=None, bs_ham=None):
    """Ham (normalize görüntü koordinatlı) dizilerden kare vektörü. TEK KAYNAK: hem Python çıkarımı (vektor) hem
    canlı sunucu (kod/03_uygulama/sunucu) bunu çağırır. pose (>=25,3); eller (21,3) ya da None; ek_eller yedek el modelinin elleri."""
    if pose is None or len(pose) == 0:
        return None, 0
    pose = np.asarray(pose, np.float32)[:NPOSE]
    merkez = (pose[11] + pose[12]) / 2; olcek = np.linalg.norm(pose[11][:2] - pose[12][:2]) or 1.0
    n = lambda a: (a - merkez) / olcek
    ham = {"sol": sol_el, "sag": sag_el}
    ham = el_yerlestir(ham, ek_eller, pose, olcek)
    sol = n(ham["sol"]) if ham["sol"] is not None else np.zeros((21, 3), np.float32)
    sag = n(ham["sag"]) if ham["sag"] is not None else np.zeros((21, 3), np.float32)
    yuz = np.zeros((len(YUZ_NOKTA), 3), np.float32); bs = np.zeros(52, np.float32)
    if yuz_ham is not None and len(yuz_ham):
        F = np.asarray(yuz_ham, np.float32)
        fo = np.linalg.norm(F[33, :2] - F[263, :2]) or 1.0
        yuz = (F[YUZ_NOKTA] - F[1]) / fo
    if bs_ham is not None and len(bs_ham):
        bs = np.asarray(bs_ham, np.float32)
    dolu = (ham["sol"] is not None) + (ham["sag"] is not None)
    return np.concatenate([n(pose).ravel(), sol.ravel(), sag.ravel(), yuz.ravel(), bs]).astype(np.float32), dolu

def isle(video, b, e):
    return isle_yol(os.path.join(VERI, "raw", video + ".mp4"), b, e)

def isle_yol(yol, b=0.0, e=None, bozma=None):
    """Herhangi bir video dosyası; e=None -> videonun sonuna kadar (AUTSL gibi tek işaretlik klipler).
    bozma: isteğe bağlı kare işlevi (BGR -> BGR), MediaPipe'tan önce uygulanır (kötü koşul benzetimi; None = değişiklik yok)."""
    cap = cv2.VideoCapture(yol)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    k0 = int(round(b * fps)); k1 = int(round(e * fps)) if e is not None else int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) + 1
    cap.set(cv2.CAP_PROP_POS_FRAMES, k0)
    m = v.HolisticLandmarker.create_from_options(v.HolisticLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=os.path.join(VERI, "modeller", "holistic_landmarker.task")),
        running_mode=v.RunningMode.VIDEO, output_face_blendshapes=True))
    em = v.HandLandmarker.create_from_options(v.HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=os.path.join(VERI, "modeller", "hand_landmarker.task")),
        running_mode=v.RunningMode.VIDEO, num_hands=2)) if not YEDEKSIZ else None
    X, dolu, sonraki = [], 0, 0          # sonraki: ızgaradaki bir sonraki örnek indeksi (t = sonraki / HEDEF_FPS)
    for k in range(k0, k1):
        ok, kare = cap.read()
        if not ok: break
        t = (k - k0) / fps
        if t + 1e-6 < sonraki / HEDEF_FPS: continue     # ızgara zamanına ulaşılmadı
        sonraki = int(np.floor(t * HEDEF_FPS + 1e-6)) + 1
        if bozma is not None: kare = bozma(kare)
        im = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(kare, cv2.COLOR_BGR2RGB)); ts = int(t * 1000)
        res = m.detect_for_video(im, ts)
        ek = []
        if em and not (res.left_hand_landmarks and res.right_hand_landmarks):
            ek = [np.array([[p.x, p.y, p.z] for p in el], np.float32) for el in em.detect_for_video(im, ts).hand_landmarks]
        x, d = vektor(res, ek)
        X.append(x if x is not None else np.zeros(DIM, np.float32)); dolu += d
    m.close(); cap.release(); em and em.close()
    return np.array(X, np.float32).reshape(-1, DIM)

def indeks_yaz(segler):
    satir = []
    for s in segler:
        ad = f'{s["ifade"]}__{s["video"]}__{float(s["baslangic_sn"]):.1f}.npy'
        if not os.path.exists(os.path.join(CIK, ad)): continue
        X = np.load(os.path.join(CIK, ad))
        el = ((np.abs(X[:, 75:138]).sum(1) > 0).sum() + (np.abs(X[:, 138:201]).sum(1) > 0).sum()) / max(1, 2 * len(X))
        yuz = (np.abs(X[:, 201:264]).sum(1) > 0).mean() if len(X) else 0
        satir.append(dict(dosya=ad, ifade=s["ifade"], kisi=s["kisi"], video=s["video"], kare_sayisi=len(X), etkin_fps=HEDEF_FPS,
                          el_dolu_orani=round(float(el), 2), yuz_dolu_orani=round(float(yuz), 2)))
    with open(IND, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(satir[0])); w.writeheader(); w.writerows(satir)
    return satir

if __name__ == "__main__":
    i, n = 0, 1
    if "--parca" in sys.argv:
        i, n = map(int, sys.argv[sys.argv.index("--parca") + 1].split("/"))
    segler = list(csv.DictReader(open(SEG, encoding="utf-8-sig")))
    if os.path.exists(DIG): segler += list(csv.DictReader(open(DIG, encoding="utf-8-sig")))
    yapilan = 0
    for j, s in enumerate(segler):
        if j % n != i: continue
        ad = f'{s["ifade"]}__{s["video"]}__{float(s["baslangic_sn"]):.1f}.npy'
        if os.path.exists(os.path.join(CIK, ad)): continue
        X = isle(s["video"], float(s["baslangic_sn"]), float(s["bitis_sn"]))
        np.save(os.path.join(CIK, ad), X); yapilan += 1
        print(ad, len(X), "kare", flush=True)
    if n == 1:
        print("indeks:", len(indeks_yaz(segler)), "segment ->", IND)
    print("bitti:", yapilan, "segment")
