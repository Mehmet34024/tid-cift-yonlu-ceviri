"""TİD çeviri sunucusu (Yön 1). Görüntü ALMAZ: tarayıcı yalnızca eklem noktası dizisi gönderir.
Çalıştırma (proje kökünden): C:\\TID_proje\\venv\\Scripts\\python.exe -m uvicorn ana:app --app-dir kod/03_uygulama/sunucu --port 8000
Uçlar:
  GET  /api/bilgi                 model, sınıflar, fps
  POST /api/tahmin                {kareler:[{t(ms), poz, sol, sag, ek}]} -> top-3 + süre
  GET  /api/test/klipler          tutarlılık testi klipleri (Risk 4)
  GET  /api/test/video/{video}    yalnızca listedeki ham video (yerel, kapalı kullanım)
  POST /api/test/karsilastir      tarayıcı hattının noktaları <-> Python hattı (ozellik_cikar_v2.isle_yol)
  POST /api/ses                   ham ses gövdesi -> Türkçe metin (faster-whisper small)
  /modeller/*.task                MediaPipe model dosyaları (internetsiz)
  /                               derlenmiş arayüz (kod/03_uygulama/arayuz/dist)
"""
import json, os, time
import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from cikarim import Tanima, VERI, KOK, oz

app = FastAPI(title="İşmar · elin lisanı")
TANIMA = Tanima()
MODEL_DOSYALARI = {"holistic_landmarker.task", "hand_landmarker.task"}
SONUC = os.path.join(KOK, "sonuclar")
# Tutarlılık testi: model sınıflarından, bizim veride örneği olan 7 ifade için kısa tek-işaret klipleri (veri_bilgisi/segmentler.csv)
KLIPLER = [("merhaba", "tid_merhaba_711-01", 0.0, 2.52), ("tesekkur_ederim", "sts_tesekkur_ederim_135590", 0.0, 2.60),
           ("ozur_dilerim", "sts_ozur_dilerim_135972", 0.0, 2.34), ("evet", "ek2_evet_short_a", 0.3, 3.8),
           ("hayir", "ek2_hayir_short", 0.3, 2.0), ("hasta", "ek3_gun88_hasta", 5.0, 6.5), ("doktor", "ek3_saglik_terimleri1", 0.0, 4.5)]


class Istek(BaseModel):
    kareler: list[dict]


class Karsilastir(BaseModel):
    video: str
    kareler: list[dict]
    istemci: dict = {}


@app.get("/api/bilgi")
def bilgi():
    return TANIMA.bilgi


@app.post("/api/tahmin")
def tahmin(i: Istek):
    t0 = time.perf_counter()
    if not i.kareler:
        raise HTTPException(400, "kare yok")
    r = TANIMA.tahmin(i.kareler); r.pop("_A", None)
    r["sure_ms"]["sunucu"] = round((time.perf_counter() - t0) * 1000, 1)
    return r


@app.get("/api/test/klipler")
def klipler():
    import cv2
    cikti = []
    for ifade, video, b, e in KLIPLER:
        cap = cv2.VideoCapture(os.path.join(VERI, "raw", video + ".mp4"))
        cikti.append({"ifade": ifade, "video": video, "b": b, "e": e, "fps": cap.get(cv2.CAP_PROP_FPS),
                      "kare": int(cap.get(cv2.CAP_PROP_FRAME_COUNT))}); cap.release()
    return cikti


@app.get("/api/test/video/{video}")
def video(video: str):
    if video not in {k[1] for k in KLIPLER}:
        raise HTTPException(404)
    return FileResponse(os.path.join(VERI, "raw", video + ".mp4"), media_type="video/mp4")


_PY_ONBELLEK = {}


@app.post("/api/test/karsilastir")
def karsilastir(k: Karsilastir):
    klip = next((x for x in KLIPLER if x[1] == k.video), None)
    if not klip:
        raise HTTPException(404)
    ifade, video, b, e = klip
    if video not in _PY_ONBELLEK:
        _PY_ONBELLEK[video] = oz.isle(video, b, e)          # eğitimdeki hat (Holistic + yedek el, 12,5 fps ızgara)
    P = _PY_ONBELLEK[video]
    rt = TANIMA.tahmin(k.kareler, izgara_uygula=False)      # tarayıcı kareleri zaten aynı ızgara anlarında alındı
    B = rt.pop("_A")
    Wp, _, _ = TANIMA.pencereler(P); Pp = TANIMA.olasilik(Wp)  # Python hattının öznitelikleri, aynı pencere kuralı + model
    rp = {"top3": [{"sinif": TANIMA.siniflar[i], "olasilik": round(float(Pp[i]), 4)} for i in np.argsort(-Pp)[:3]]}
    n = min(len(P), len(B))
    pp, bb = P[:n], B[:n]
    var = lambda X, a, z: np.abs(X[:, a:z]).sum(1) > 0
    poz_iki = var(pp, 0, 75) & var(bb, 0, 75)
    el = {}
    for ad, a, z in (("sol", 75, 138), ("sag", 138, 201)):
        vp, vb = var(pp, a, z), var(bb, a, z)
        iki = vp & vb
        el[ad] = {"python_var": round(float(vp.mean()), 3), "tarayici_var": round(float(vb.mean()), 3),
                  "uyum": round(float((vp == vb).mean()), 3),
                  "ort_mutlak_fark": round(float(np.abs(pp[iki, a:z] - bb[iki, a:z]).mean()), 4) if iki.any() else None}
    sonuc = {"ifade": ifade, "video": video, "kare_python": int(len(P)), "kare_tarayici": int(len(B)),
             "poz_ort_mutlak_fark": round(float(np.abs(pp[poz_iki, :75] - bb[poz_iki, :75]).mean()), 4) if poz_iki.any() else None,
             "poz_medyan_mutlak_fark": round(float(np.median(np.abs(pp[poz_iki, :75] - bb[poz_iki, :75]))), 4) if poz_iki.any() else None,
             # kare kayması tanısı: tarayıcı karesi Python'un bir önceki/sonraki karesine daha mı yakın (medyan poz farkı)
             "kayma_medyan": {str(d): round(float(np.median(np.abs(pp[max(0, d):n + min(0, d), :75] - bb[max(0, -d):n - max(0, d), :75]))), 4)
                              for d in (-1, 0, 1)},
             "el": el, "python_top3": rp["top3"], "tarayici_top3": rt["top3"],
             "top1_ayni": rp["top3"][0]["sinif"] == rt["top3"][0]["sinif"], "dogru_python": rp["top3"][0]["sinif"] == ifade,
             "dogru_tarayici": rt["top3"][0]["sinif"] == ifade, "istemci": k.istemci}
    os.makedirs(SONUC, exist_ok=True)
    yol = os.path.join(SONUC, "tutarlilik_testi.json")
    kayit = json.load(open(yol, encoding="utf-8")) if os.path.exists(yol) else {}
    kayit[video] = sonuc
    json.dump(kayit, open(yol, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return sonuc


# ---- Proje sahibi test bölümü: kamerasız, kelime seçip veri setinden örnek dene ----
# Veri: autsl_s3_test.npz (ya da s2) = AUTSL test bölümü (eğitimde HİÇ görülmeyen 6 kişi), sözlüğün tüm sınıfları; öznitelikler eğitim hattından.
# Video: aynı örneğin AUTSL.zip içindeki renkli videosu (yalnızca gösterim; yerel, kapalı kullanım).
import secrets, threading, zipfile
from fastapi import Header, Query
import sifre as _sifre

_OTURUM, _HATALI = {}, {"sayi": 0, "kilit": 0.0}
OTURUM_SN = 8 * 3600
_TEST = next(t for t in (np.load(os.path.join(VERI, f)) for f in ("autsl_s3_test.npz", "autsl_s2_test.npz") if os.path.exists(os.path.join(VERI, f)))
             if [str(c) for c in t["siniflar"]] == TANIMA.siniflar)   # modelin sözlüğüne uyan test verisi (s3: 24 ifade, s2: 12)
_TEST_X, _TEST_Y, _TEST_ORNEK = _TEST["X"], _TEST["y"], [s.split("__", 1)[1] for s in _TEST["segment"]]
_TEST_KISI = list(_TEST["grup"])
assert [str(c) for c in _TEST["siniflar"]] == TANIMA.siniflar, "test verisi sınıfları modelle uyuşmuyor"
_ZIP, _ZIP_KILIT = os.path.join(VERI, "autsl_ham", "AUTSL.zip"), threading.Lock()
_ONIZLEME = os.path.join(VERI, "autsl_onizleme")


class Giris(BaseModel):
    kullanici: str
    sifre: str


class OrnekIstek(BaseModel):
    sinif: str


def _yetki(token):
    o = _OTURUM.get(token or "")
    if not o or o["bitis"] < time.time():
        _OTURUM.pop(token or "", None)
        raise HTTPException(401, "Oturum yok ya da süresi doldu")
    return o["kullanici"]


@app.post("/api/sahip/giris")
def sahip_giris(g: Giris):
    env = _sifre.env_oku()
    if "TID_SAHIP_SIFRE_OZET" not in env:
        raise HTTPException(503, "Şifre belirlenmemiş: kod\\03_uygulama\\sunucu\\sifre.py çalıştırın")
    if time.time() < _HATALI["kilit"]:
        raise HTTPException(429, f"Çok fazla hatalı deneme; {int(_HATALI['kilit'] - time.time()) + 1} sn bekleyin")
    if g.kullanici.strip().lower() != env.get("TID_SAHIP_KULLANICI", "").lower() or not _sifre.dogrula(g.sifre, env["TID_SAHIP_SIFRE_OZET"]):
        _HATALI["sayi"] += 1
        if _HATALI["sayi"] >= 5: _HATALI.update(sayi=0, kilit=time.time() + 60)
        raise HTTPException(401, "Kullanıcı adı veya şifre hatalı")
    _HATALI["sayi"] = 0
    t = secrets.token_urlsafe(32); _OTURUM[t] = {"bitis": time.time() + OTURUM_SN, "kullanici": env["TID_SAHIP_KULLANICI"]}
    return {"token": t, "kullanici": env["TID_SAHIP_KULLANICI"]}


@app.post("/api/sahip/cikis")
def sahip_cikis(authorization: str = Header("")):
    _OTURUM.pop(authorization.removeprefix("Bearer "), None); return {}


@app.get("/api/sahip/kelimeler")
def sahip_kelimeler(authorization: str = Header("")):
    _yetki(authorization.removeprefix("Bearer "))
    return [{"sinif": c, "ornek": int((_TEST_Y == i).sum())} for i, c in enumerate(TANIMA.siniflar)]


@app.post("/api/sahip/ornek")
def sahip_ornek(o: OrnekIstek, authorization: str = Header("")):
    _yetki(authorization.removeprefix("Bearer "))
    if o.sinif not in TANIMA.siniflar:
        raise HTTPException(400, "Bilinmeyen sınıf")
    t0 = time.perf_counter()
    i = int(np.random.choice(np.where(_TEST_Y == TANIMA.siniflar.index(o.sinif))[0]))
    P = TANIMA.olasilik([_TEST_X[i]])
    return {"top3": [{"sinif": TANIMA.siniflar[j], "olasilik": round(float(P[j]), 4)} for j in np.argsort(-P)[:3]],
            "gercek": o.sinif, "ornek": _TEST_ORNEK[i], "kisi": _TEST_KISI[i].removeprefix("autsl_"), "kaynak": "AUTSL test (görülmeyen kişi)",
            "izgara_kare": int(_TEST_X.shape[1]), "hareket_az": False, "el_orani": 1.0,
            "sure_ms": {"ozellik": 0.0, "model": round((time.perf_counter() - t0) * 1000, 1), "toplam": round((time.perf_counter() - t0) * 1000, 1),
                        "sunucu": round((time.perf_counter() - t0) * 1000, 1)}}


@app.get("/api/sahip/video/{ornek}")
def sahip_video(ornek: str, token: str = Query("")):   # <video> başlık gönderemez -> token sorgu parametresinde (yalnız yerel)
    _yetki(token)
    if ornek not in _TEST_ORNEK:
        raise HTTPException(404)
    return FileResponse(_autsl_h264(ornek), media_type="video/mp4")


def _autsl_h264(ornek):
    """AUTSL test videosunu (zip içinde, MPEG-4 Part 2 / mp4v: tarayıcılar oynatmıyor) bir kez H.264'e çevirip önbellek yolunu döndürür (~0,1 sn/klip)."""
    yol = os.path.join(_ONIZLEME, ornek + "_h264.mp4")
    if not os.path.exists(yol):
        import subprocess, imageio_ffmpeg
        os.makedirs(_ONIZLEME, exist_ok=True)
        with _ZIP_KILIT, zipfile.ZipFile(_ZIP) as z:
            veri = z.read(f"AUTSL/test/{ornek}_color.mp4")
        ham = yol + ".ham.mp4"
        with open(ham, "wb") as f: f.write(veri)
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-i", ham, "-c:v", "libx264", "-preset", "veryfast",
                        "-crf", "23", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", yol + ".tmp.mp4"], check=True)
        os.remove(ham); os.replace(yol + ".tmp.mp4", yol)
    return yol


# ---- Yön 2 girişi: ses -> metin (faster-whisper small, CPU int8, tr; ses diske yazılmaz). Model yoksa uç 503 döner, sunucu yine açılır. ----
from fastapi import Request
import ses as _ses
try:
    SES = _ses.SesTanima()
except Exception as e:   # model klasörü eksik / bozuk
    SES, _SES_HATA = None, f"{type(e).__name__}: {e}"


@app.post("/api/ses")
async def ses_metin(istek: Request):
    """Gövde: ham ses (MediaRecorder audio/webm;codecs=opus vb.). Yanıt: metin + süreler. Metin kullanıcıya düzeltmesi için gösterilir."""
    if SES is None:
        raise HTTPException(503, "Ses tanıma modeli yüklenemedi: " + _SES_HATA)
    veri = await istek.body()
    if not veri or len(veri) > _ses.EN_FAZLA_BAYT:
        raise HTTPException(413 if veri else 400, "ses boş ya da çok büyük")
    from starlette.concurrency import run_in_threadpool
    t0 = time.perf_counter()
    try:
        y = await run_in_threadpool(SES.coz, veri)   # CPU işi olay döngüsünü kilitlemesin
    except ValueError as e:
        raise HTTPException(422, str(e))
    except Exception as e:   # PyAV: bozuk / desteklenmeyen kapsayıcı
        raise HTTPException(422, f"ses çözülemedi ({type(e).__name__})")
    y["sure_ms"] = round((time.perf_counter() - t0) * 1000)
    return y


# ---- Yön 2: metin -> işaret (video + iskelet) ----
import eslestir as _es
_ISARET = {k: v for k, v in json.load(open(os.path.join(os.path.dirname(__file__), "isaret_videolari.json"), encoding="utf-8")).items() if not k.startswith("_")}


class Metin(BaseModel):
    metin: str


@app.post("/api/metin")
def metin_cevir(m: Metin):
    t0 = time.perf_counter()
    parcalar = _es.eslestir(m.metin[:500])
    for p in parcalar:
        p["video"] = p["sinif"] in _ISARET
    return {"parcalar": parcalar, "eslesen": sum(p["sinif"] is not None for p in parcalar),
            "sure_ms": round((time.perf_counter() - t0) * 1000, 2)}


@app.get("/api/isaret/video/{sinif}")
def isaret_video(sinif: str):
    if sinif not in _ISARET:
        raise HTTPException(404)
    return FileResponse(_autsl_h264(_ISARET[sinif]["ornek"]), media_type="video/mp4")


@app.get("/api/isaret/iskelet/{sinif}")
def isaret_iskelet(sinif: str):
    """Aynı videonun eğitim hattı öznitelikleri (12,5 fps, omuz merkezli/omuz genişliğine ölçekli): poz 25, sol/sağ el 21 nokta, [x, y]."""
    if sinif not in _ISARET:
        raise HTTPException(404)
    A = np.load(os.path.join(VERI, "autsl_ozellik", "test", _ISARET[sinif]["ornek"] + ".npy"))
    xy = lambda B: None if not np.abs(B).sum() else np.round(B.reshape(-1, 3)[:, :2], 3).tolist()
    return {"fps": 12.5, "kareler": [{"poz": xy(a[0:75]), "sol": xy(a[75:138]), "sag": xy(a[138:201])} for a in A]}


# ---- Proje sahibinin kendi kamera kayıtları (isteğe bağlı; yalnızca girişli oturumda, kullanıcı açarsa) ----
# Görüntü SAKLANMAZ: ham nokta dizisi (.json.gz, öznitelik hattı değişirse yeniden hesaplamak için) + eğitim hattının öznitelikleri (.npy, (kare,316))
# + indeks.csv (etiket = kullanıcının onayladığı/seçtiği ifade). Şimdilik modele KATILMAZ (karar: yeniden eğitim sistemi oturunca; DEVIR.txt).
import csv, gzip, re
KAYIT_KOK = os.path.join(VERI, "kullanici_kayit")
KAYIT_ALAN = ["zaman", "dosya", "etiket", "top1", "top1_olasilik", "top3", "dogru", "kare", "el_orani", "secim"]


class Kayit(BaseModel):
    etiket: str
    kareler: list[dict]
    top3: list[dict] = []
    secim: str = "kart"          # kart = top-3'ten onay, liste = kartlarda yoktu, listeden seçildi


def _kayit_klasor(kullanici):
    k = os.path.join(KAYIT_KOK, re.sub(r"[^a-z0-9_-]", "_", kullanici.lower())); os.makedirs(k, exist_ok=True); return k


def _kayit_satirlar(klasor):
    yol = os.path.join(klasor, "indeks.csv")
    return list(csv.DictReader(open(yol, encoding="utf-8-sig"))) if os.path.exists(yol) else []


def _kayit_ozet(klasor):
    s = _kayit_satirlar(klasor); say = {}
    for r in s: say[r["etiket"]] = say.get(r["etiket"], 0) + 1
    return {"sayi": len(s), "sinif": say, "dogru": sum(r["dogru"] == "1" for r in s)}


@app.post("/api/sahip/kayit")
def kayit_ekle(k: Kayit, authorization: str = Header("")):
    kul = _yetki(authorization.removeprefix("Bearer "))
    if k.etiket not in TANIMA.siniflar or len(k.kareler) < 6:
        raise HTTPException(400, "Geçersiz etiket ya da çok kısa kayıt")
    kl = _kayit_klasor(kul)
    A = TANIMA.ozellik(k.kareler)
    zaman = time.strftime("%Y%m%d_%H%M%S"); ad = f"{zaman}_{secrets.token_hex(2)}_{k.etiket}"
    with gzip.open(os.path.join(kl, ad + ".json.gz"), "wt", encoding="utf-8") as f: json.dump(k.kareler, f)
    np.save(os.path.join(kl, ad + ".npy"), A)
    t1 = k.top3[0] if k.top3 else {"sinif": "", "olasilik": 0}
    yol = os.path.join(kl, "indeks.csv"); yeni = not os.path.exists(yol)
    with open(yol, "a", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=KAYIT_ALAN)
        if yeni: w.writeheader()
        w.writerow({"zaman": zaman, "dosya": ad, "etiket": k.etiket, "top1": t1["sinif"], "top1_olasilik": t1["olasilik"],
                    "top3": "|".join(t["sinif"] for t in k.top3), "dogru": int(t1["sinif"] == k.etiket), "kare": len(A),
                    "el_orani": round(float((np.abs(A[:, 75:201]).sum(1) > 0).mean()), 3), "secim": k.secim})
    return _kayit_ozet(kl)


@app.get("/api/sahip/kayit")
def kayit_listele(authorization: str = Header("")):
    return _kayit_ozet(_kayit_klasor(_yetki(authorization.removeprefix("Bearer "))))


@app.delete("/api/sahip/kayit/son")
def kayit_son_sil(authorization: str = Header("")):
    kl = _kayit_klasor(_yetki(authorization.removeprefix("Bearer ")))
    s = _kayit_satirlar(kl)
    if s:
        son = s.pop()
        for uz in (".json.gz", ".npy"):
            p = os.path.join(kl, son["dosya"] + uz)
            if os.path.exists(p): os.remove(p)
        with open(os.path.join(kl, "indeks.csv"), "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=KAYIT_ALAN); w.writeheader(); w.writerows(s)
    return _kayit_ozet(kl)


app.mount("/modeller", StaticFiles(directory=os.path.join(VERI, "modeller")), name="modeller")   # yalnız GET; .task dışı da görünür -> aşağıda süzülür


@app.middleware("http")
async def model_suzgec(istek, sonraki):
    yol = istek.url.path
    if yol.startswith("/modeller/") and yol.rsplit("/", 1)[-1] not in MODEL_DOSYALARI:
        from fastapi.responses import Response
        return Response(status_code=404)
    return await sonraki(istek)


_DIST = os.path.join(KOK, "kod", "03_uygulama", "arayuz", "dist")
if os.path.isdir(_DIST):
    app.mount("/", StaticFiles(directory=_DIST, html=True), name="arayuz")
