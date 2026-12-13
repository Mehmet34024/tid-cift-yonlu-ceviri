// Onaylı mod: Başlat -> işaret -> Bitir -> kayıt bütün olarak sunucuya -> top-3 -> kullanıcı seçer -> liste -> şablonlu cümle -> ses.
import { olustur, Izgara } from "./noktalar.js";
import { AD, cumle } from "./sablon.js";
import { sahipBaslat, kameraSonucu, onaylandi } from "./sahip.js";
import { yon2Baslat, yon2Durdur } from "./yon2.js";

const $ = (id) => document.getElementById(id);
const video = $("video"), cizim = $("cizim"), ctx = cizim.getContext("2d");
const AZAMI_SN = 8, EN_AZ_KARE = 6;
const onaylanan = [];
window.olcumler = [];   // yanıt süreleri (sunum ölçüm tablosu için konsoldan alınabilir)

let cikarici, izgara = new Izgara(), sonTs = 0, kayitta = false, kayitBas = 0, kareler = [];

function durum(m) { $("durum").textContent = m; }

async function baslat() {
  try {
    const testKlip = new URLSearchParams(location.search).get("video");   // ?video=<klip>: kamera yerine tutarlılık klibi (test / yedek demo)
    if (testKlip) { video.src = `/api/test/video/${testKlip}`; video.loop = true; }
    else {
      try { video.srcObject = await navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 480 }, audio: false }); }
      catch (e) { throw new Error(`Kamera açılamadı (${e.name}). Tarayıcıda kamera iznini verin; Chrome önerilir.`); }
    }
    await video.play();
    cizim.width = video.videoWidth; cizim.height = video.videoHeight;
    durum("Model yükleniyor…");
    const delegate = new URLSearchParams(location.search).get("delegate") || "CPU";
    cikarici = await olustur(delegate);
    const bilgi = await (await fetch("/api/bilgi")).json();
    durum(`Hazır · ${bilgi.siniflar.length - 1} ifade · ${bilgi.model}`);
    $("kayit").disabled = false;
    video.requestVideoFrameCallback(dongu);
  } catch (e) { durum("Hata: " + e.message); console.error(e); }
}

// Her video karesinde çağrılır; MediaPipe yalnızca 12,5 fps ızgara anlarında çalışır (eğitimle aynı örnekleme).
function dongu() {
  const simdi = performance.now();
  const t0 = kayitta ? kayitBas : 0;
  if (izgara.al((simdi - t0) / 1000)) {
    const ts = Math.max(Math.round(simdi), sonTs + 1); sonTs = ts;
    const k = cikarici.kare(video, ts);
    ciz(k);
    if (kayitta) {
      k.t = simdi - kayitBas; kareler.push(k);
      if (k.t > AZAMI_SN * 1000) bitir();
    }
  }
  video.requestVideoFrameCallback(dongu);
}

const BAG = [[11, 12], [11, 13], [13, 15], [12, 14], [14, 16], [11, 23], [12, 24], [23, 24]];
const EL_BAG = [[0, 1], [1, 2], [2, 3], [3, 4], [0, 5], [5, 6], [6, 7], [7, 8], [5, 9], [9, 10], [10, 11], [11, 12], [9, 13], [13, 14], [14, 15], [15, 16], [13, 17], [17, 18], [18, 19], [19, 20], [0, 17]];
function ciz(k) {
  const W = cizim.width, H = cizim.height;
  ctx.clearRect(0, 0, W, H); ctx.lineWidth = 3;
  const cizgi = (P, bag, renk) => {
    if (!P) return; ctx.strokeStyle = renk; ctx.beginPath();
    for (const [a, b] of bag) { ctx.moveTo(P[a][0] * W, P[a][1] * H); ctx.lineTo(P[b][0] * W, P[b][1] * H); }
    ctx.stroke();
  };
  cizgi(k.poz, BAG, "#4f8cff"); cizgi(k.sol, EL_BAG, "#3ecf6e"); cizgi(k.sag, EL_BAG, "#ff9b3d");
  for (const e of k.ek) cizgi(e, EL_BAG, "#ffd84d");
}

function basla() {
  kareler = []; kayitBas = performance.now(); izgara = new Izgara(); kayitta = true;
  $("kayit").textContent = "Bitir"; $("kayit").classList.add("kayitta"); $("kayitIsaret").hidden = false;
}

async function bitir() {
  if (!kayitta) return;
  kayitta = false; izgara = new Izgara();
  $("kayit").textContent = "Başlat"; $("kayit").classList.remove("kayitta"); $("kayitIsaret").hidden = true;
  if (kareler.length < EN_AZ_KARE) { $("kartlar").innerHTML = `<p class="uyari">Kayıt çok kısa (${kareler.length} kare). İşareti yapıp sonra Bitir'e basın.</p>`; return; }
  $("kayit").disabled = true; durum("Tanınıyor…");
  const s = performance.now();
  try {
    const r = await fetch("/api/tahmin", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ kareler }) });
    if (!r.ok) throw new Error(`sunucu ${r.status}`);
    const y = await r.json(), sure = Math.round(performance.now() - s);
    window.olcumler.push({ yanit_ms: sure, ...y.sure_ms, kare: y.izgara_kare, top1: y.top3[0].sinif });
    goster(y, sure); kameraSonucu(kareler, y); durum("Hazır");
  } catch (e) { durum("Hata: " + e.message); }
  $("kayit").disabled = false;
}

function goster(y, sure) {
  const uyari = [];
  if (y.hareket_az) uyari.push("Hareket az algılandı; işaret yapılmamış olabilir.");
  if (y.el_orani < 0.3) uyari.push("Eller çoğu karede görünmedi; kameraya biraz uzaklaşın ve ışığı artırın.");
  $("kartlar").innerHTML = y.top3.map((t, i) => {
    const yok = t.sinif === "isaret_yok", yuzde = Math.round(t.olasilik * 100);
    return `<button class="kart${i === 0 ? " birinci" : ""}" data-sinif="${t.sinif}" ${yok ? "disabled title='Tanınmadı; eklenmez'" : ""}>
      ${AD[t.sinif] ?? t.sinif}<span class="oran">%${yuzde}</span><span class="cubuk"><i style="width:${yuzde}%"></i></span></button>`;
  }).join("") + uyari.map((u) => `<p class="uyari">${u}</p>`).join("");
  $("kartlar").querySelectorAll(".kart:not(:disabled)").forEach((b) => (b.onclick = () => onayla(b.dataset.sinif)));
  $("olcum").textContent = `Yanıt ${sure} ms (sunucu ${y.sure_ms.sunucu} ms, model ${y.sure_ms.model} ms) · ${y.izgara_kare} kare @12,5 fps`;
}

function onayla(sinif) {
  onaylanan.push(sinif); listeyiCiz(); onaylandi(sinif);
  $("kartlar").innerHTML = `<p class="bos">“${AD[sinif]}” eklendi. Sıradaki işareti kaydedin.</p>`;
}

function listeyiCiz() {
  $("liste").innerHTML = onaylanan.length
    ? onaylanan.map((s, i) => `<span class="cip">${AD[s]}<button data-i="${i}" title="Çıkar">×</button></span>`).join("")
    : `<p class="bos">Henüz yok. Doğru tahmine tıklayın.</p>`;
  $("liste").querySelectorAll("button").forEach((b) => (b.onclick = () => { onaylanan.splice(+b.dataset.i, 1); listeyiCiz(); }));
  $("cumle").textContent = onaylanan.length ? cumle(onaylanan) : "—";
  $("seslendir").disabled = !onaylanan.length || !trSes;
}

// ---- metinden sese (tarayıcı). Türkçe ses yoksa açıkça söylenir; İngilizce sesle okutulmaz. ----
let trSes = null;
function sesBul() {
  const sesler = speechSynthesis.getVoices().filter((v) => v.lang.toLowerCase().startsWith("tr"));
  trSes = sesler.find((v) => v.localService) ?? sesler[0] ?? null;
  $("sesDurum").textContent = trSes ? `Ses: ${trSes.name}${trSes.localService ? "" : " (çevrim içi)"}` : "Bu tarayıcıda Türkçe ses yok";
  $("seslendir").disabled = !onaylanan.length || !trSes;
}
speechSynthesis.onvoiceschanged = sesBul; sesBul();
$("seslendir").onclick = () => {
  const u = new SpeechSynthesisUtterance($("cumle").textContent); u.voice = trSes; u.lang = trSes.lang;
  speechSynthesis.cancel(); speechSynthesis.speak(u);
};
$("temizle").onclick = () => { onaylanan.length = 0; listeyiCiz(); };

$("kayit").onclick = () => (kayitta ? bitir() : basla());
addEventListener("keydown", (e) => {
  if (e.code === "Space" && !$("kayit").disabled && e.target === document.body && !$("yon1").hidden) { e.preventDefault(); kayitta ? bitir() : basla(); }
});

sahipBaslat(goster);   // kamera açılamasa da test bölümü çalışır
yon2Baslat();
for (const [s, y] of [["sekme1", "yon1"], ["sekme2", "yon2"]]) $(s).onclick = () => {
  for (const [s2, y2] of [["sekme1", "yon1"], ["sekme2", "yon2"]]) { $(y2).hidden = y2 !== y; $(s2).classList.toggle("etkin", s2 === s); $(s2).setAttribute("aria-selected", s2 === s); }
  if (kayitta && y === "yon2") bitir();   // sekme değişince açık kayıt kapanır
  if (y === "yon1") yon2Durdur();          // açık ses kaydı da kapanır
};
baslat();
