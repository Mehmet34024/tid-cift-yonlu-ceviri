"""Bir video aralığının üzerine MediaPipe el + beden (+ isteğe bağlı yüz) noktalarını çizip mp4 üretir.
Kullanım: python onizleme_ciz.py <video_adi> <baslangic_sn> <bitis_sn> <cikti_adi> [--yuz]
Çıktı: $TID_VERI/onizleme/<cikti_adi>.mp4   (en fazla 12 sn; yalnızca bakmak için, paylaşılmaz)
Renkler: mavi = beden, yeşil = SOL el, turuncu = SAĞ el, gri noktalar = yüz (yalnızca --yuz ile; eğitimde kullanılmıyor).
"""
import os, subprocess, sys
import cv2, numpy as np
import mediapipe as mp
import imageio_ffmpeg
from mediapipe.tasks.python import vision as v, BaseOptions

VERI = os.environ.get("TID_VERI", r"C:\TID_proje")
video, b, e, ad = sys.argv[1], float(sys.argv[2]), min(float(sys.argv[3]), float(sys.argv[2]) + 12), sys.argv[4]
yuz = "--yuz" in sys.argv
EL = [(0,1),(1,2),(2,3),(3,4),(0,5),(5,6),(6,7),(7,8),(5,9),(9,10),(10,11),(11,12),(9,13),(13,14),(14,15),(15,16),(13,17),(17,18),(18,19),(19,20),(0,17)]
BEDEN = [(11,12),(11,13),(13,15),(12,14),(14,16),(15,17),(15,19),(15,21),(16,18),(16,20),(16,22),(11,23),(12,24),(23,24),(0,11),(0,12)]

def ciz(img, pts, bag, renk, r=3):
    h, w = img.shape[:2]; xy = [(int(p.x * w), int(p.y * h)) for p in pts]
    for i, j in bag:
        if i < len(xy) and j < len(xy): cv2.line(img, xy[i], xy[j], renk, 2, cv2.LINE_AA)
    for p in xy: cv2.circle(img, p, r, renk, -1, cv2.LINE_AA)

cap = cv2.VideoCapture(os.path.join(VERI, "raw", video + ".mp4"))
fps = cap.get(cv2.CAP_PROP_FPS) or 25
cap.set(cv2.CAP_PROP_POS_FRAMES, int(b * fps))
m = v.HolisticLandmarker.create_from_options(v.HolisticLandmarkerOptions(
    base_options=BaseOptions(model_asset_path=os.path.join(VERI, "modeller", "holistic_landmarker.task")), running_mode=v.RunningMode.VIDEO))
os.makedirs(os.path.join(VERI, "onizleme"), exist_ok=True)
ham = os.path.join(VERI, "onizleme", ad + "_ham.mp4"); son = os.path.join(VERI, "onizleme", ad + ".mp4")
yaz = None; n = 0; el_say = 0
for k in range(int(b * fps), int(e * fps)):
    ok, kare = cap.read()
    if not ok: break
    r = m.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(kare, cv2.COLOR_BGR2RGB)), int(n / fps * 1000))
    if yuz and r.face_landmarks:
        h, w = kare.shape[:2]
        for p in r.face_landmarks: cv2.circle(kare, (int(p.x * w), int(p.y * h)), 1, (170, 170, 170), -1)
    if r.pose_landmarks: ciz(kare, r.pose_landmarks[:25], BEDEN, (255, 120, 0), 4)
    if r.left_hand_landmarks: ciz(kare, r.left_hand_landmarks, EL, (0, 200, 0), 3)
    if r.right_hand_landmarks: ciz(kare, r.right_hand_landmarks, EL, (0, 140, 255), 3)
    el_say += bool(r.left_hand_landmarks) + bool(r.right_hand_landmarks)
    cv2.rectangle(kare, (0, 0), (kare.shape[1], 30), (0, 0, 0), -1)
    cv2.putText(kare, f"{ad} | sol el: {'VAR' if r.left_hand_landmarks else 'yok'} | sag el: {'VAR' if r.right_hand_landmarks else 'yok'}",
                (6, 21), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)
    if yaz is None: yaz = cv2.VideoWriter(ham, cv2.VideoWriter_fourcc(*"mp4v"), fps, (kare.shape[1], kare.shape[0]))
    yaz.write(kare); n += 1
yaz.release(); m.close()
subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-y", "-i", ham, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "26", son], check=True)
os.remove(ham)
print(f"{ad}: {n} kare, el yakalama orani {el_say / max(1, 2 * n):.2f} -> {son}")
