// Tarayıcıda eklem noktası çıkarma. Python eğitim hattıyla (kod/01_veri_hazirlama/ozellik_cikar_v2.py, isle_yol) aynı:
//  - aynı model dosyaları (holistic_landmarker.task + yedek hand_landmarker.task, sunucudan /modeller), VIDEO modu, varsayılan eşikler
//  - yedek el yalnızca Holistic iki eli birden bulamadığında çalışır (num_hands 2)
//  - 12,5 fps ızgara: t >= sonraki/12,5 olan ilk kare işlenir (izgara sınıfı)
// Normalizasyon ve yedek elin sol/sağ yuvaya yerleştirilmesi SUNUCUDA yapılır (tek kaynak: vektor_ham).
import { FilesetResolver, HolisticLandmarker, HandLandmarker } from "@mediapipe/tasks-vision";

export const HEDEF_FPS = 12.5;

let _fileset;
export async function olustur(delegate = "CPU") {
  _fileset ??= await FilesetResolver.forVisionTasks("/wasm");
  const holistic = await HolisticLandmarker.createFromOptions(_fileset, {
    baseOptions: { modelAssetPath: "/modeller/holistic_landmarker.task", delegate },
    runningMode: "VIDEO",
  });
  const el = await HandLandmarker.createFromOptions(_fileset, {
    baseOptions: { modelAssetPath: "/modeller/hand_landmarker.task", delegate },
    runningMode: "VIDEO",
    numHands: 2,
  });
  return new Cikarici(holistic, el);
}

const dizi = (L) => (L && L.length ? L.map((p) => [p.x, p.y, p.z]) : null);

class Cikarici {
  constructor(holistic, el) { this.holistic = holistic; this.el = el; }

  // kaynak: <video> ya da görüntü; tsMs: tekdüze artan zaman damgası (ms). Dönen kare sunucunun beklediği biçimde.
  kare(kaynak, tsMs) {
    const r = this.holistic.detectForVideo(kaynak, tsMs);
    const sol = dizi(r.leftHandLandmarks[0]), sag = dizi(r.rightHandLandmarks[0]);
    let ek = [];
    if (!(sol && sag)) ek = this.el.detectForVideo(kaynak, tsMs).landmarks.map(dizi);
    return { t: tsMs, poz: dizi(r.poseLandmarks[0]), sol, sag, ek };
  }

  kapat() { this.holistic.close(); this.el.close(); }
}

// isle_yol'daki kuralın aynısı: t (sn) ızgara anına ulaştıysa kare alınır.
export class Izgara {
  constructor() { this.sonraki = 0; }
  al(tSn) {
    if (tSn + 1e-6 < this.sonraki / HEDEF_FPS) return false;
    this.sonraki = Math.floor(tSn * HEDEF_FPS + 1e-6) + 1;
    return true;
  }
}
