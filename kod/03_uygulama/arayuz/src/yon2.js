// Yön 2: metin (ileride ses) -> sözlük eşleme (sunucu) -> eşleşen ifadelerin işaret videoları sırayla + aynı videonun iskeleti.
import { AD } from "./sablon.js";

const $ = (id) => document.getElementById(id);
const video = $("isaretVideo"), tuval = $("iskelet"), ctx = tuval.getContext("2d");
const POZ_BAG = [[11, 12], [11, 13], [13, 15], [12, 14], [14, 16], [11, 23], [12, 24], [23, 24]];
const EL_BAG = [[0, 1], [1, 2], [2, 3], [3, 4], [0, 5], [5, 6], [6, 7], [7, 8], [5, 9], [9, 10], [10, 11], [11, 12], [9, 13], [13, 14], [14, 15],
  [15, 16], [13, 17], [17, 18], [18, 19], [19, 20], [0, 17]];
const iskeletOnbellek = {};
let sira = [], oynatmaNo = 0, iskelet = null;

async function cevir() {
  const metin = $("girdi").value.trim();
  if (!metin) return;
  $("cevir").disabled = true; $("y2Durum").textContent = "Eşleniyor…";
  try {
    const s = performance.now();
    const r = await fetch("/api/metin", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ metin }) });
    if (!r.ok) throw new Error(`sunucu ${r.status}`);
    const y = await r.json();
    sira = y.parcalar;
    $("parcalar").innerHTML = sira.map((p, i) => p.sinif
      ? `<button class="cip eslesti" data-i="${i}" title="${AD[p.sinif]}">${p.metin} → <b>${AD[p.sinif]}</b></button>`
      : `<span class="cip yazi" data-i="${i}">${p.metin}</span>`).join("");
    $("parcalar").querySelectorAll("button.cip").forEach((b) => (b.onclick = () => oynat([sira[+b.dataset.i]])));
    $("y2Durum").textContent = `${y.eslesen}/${sira.length} kelime eşleşti · ${Math.round(performance.now() - s)} ms`;
    $("tekrar").disabled = !y.eslesen;
    oynat(sira);
  } catch (e) { $("y2Durum").textContent = "Hata: " + e.message; }
  $("cevir").disabled = false;
}

// Parçaları sırayla gösterir: eşleşen -> video + iskelet; eşleşmeyen -> 1 sn yazı kartı. Yeni oynatma eskisini keser.
async function oynat(parcalar) {
  const no = ++oynatmaNo;
  for (const p of parcalar) {
    if (no !== oynatmaNo) return;
    vurgula(p);
    if (p.sinif && p.video) await isaretGoster(p.sinif, no);
    else { $("yaziKart").textContent = p.metin; $("yaziKart").hidden = false; $("suanki").textContent = `“${p.metin}” (sözlükte yok, yazı olarak)`; await bekle(1000); $("yaziKart").hidden = true; }
  }
  if (no === oynatmaNo) { vurgula(null); $("suanki").textContent = "Bitti"; }
}

function vurgula(p) {
  $("parcalar").querySelectorAll(".cip").forEach((c) => c.classList.toggle("oynuyor", p !== null && sira[+c.dataset.i] === p));
}

const bekle = (ms) => new Promise((ok) => setTimeout(ok, ms));

async function isaretGoster(sinif, no) {
  $("suanki").textContent = AD[sinif];
  iskelet = iskeletOnbellek[sinif] ??= await (await fetch(`/api/isaret/iskelet/${sinif}`)).json();
  video.src = `/api/isaret/video/${sinif}`;
  await new Promise((ok) => {
    const bitti = () => { video.onended = video.onerror = video.onplaying = null; ok(); };
    const ciz = () => { if (no !== oynatmaNo || video.ended || video.paused) return; iskeletCiz(); requestAnimationFrame(ciz); };
    video.onended = bitti; video.onerror = bitti;
    video.onplaying = () => requestAnimationFrame(ciz);   // play() çözülmeden paused=true; döngü oynama başlayınca kurulur
    video.play().catch(bitti);
  });
  iskeletCiz();
}

// Noktalar omuz merkezli, omuz genişliği = 1 birim (eğitim hattı). Tuvale ölçekle: omuz genişliği = genişliğin 1/4'ü.
function iskeletCiz() {
  const W = tuval.width, H = tuval.height, S = W / 4, ox = W / 2, oy = H * 0.38;
  ctx.fillStyle = "#11151c"; ctx.fillRect(0, 0, W, H);
  if (!iskelet) return;
  const k = iskelet.kareler[Math.min(iskelet.kareler.length - 1, Math.floor(video.currentTime * iskelet.fps))];
  const P = (q) => [ox + q[0] * S, oy + q[1] * S];
  const cizgi = (N, bag, renk, kalinlik) => {
    if (!N) return; ctx.strokeStyle = renk; ctx.lineWidth = kalinlik; ctx.lineCap = "round"; ctx.beginPath();
    for (const [a, b] of bag) { const [x1, y1] = P(N[a]), [x2, y2] = P(N[b]); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); }
    ctx.stroke();
  };
  cizgi(k.poz, POZ_BAG, "#4f8cff", 5);
  if (k.poz) { const [x, y] = P(k.poz[0]); ctx.fillStyle = "#4f8cff"; ctx.beginPath(); ctx.arc(x, y, S * 0.22, 0, 7); ctx.fill(); }
  cizgi(k.sol, EL_BAG, "#3ecf6e", 2.5); cizgi(k.sag, EL_BAG, "#ff9b3d", 2.5);
}

// Ses -> metin: MediaRecorder (opus) -> POST /api/ses -> metin kutusu (kullanıcı düzeltebilir) -> aynı eşleme. Ses tarayıcıda/sunucuda saklanmaz.
const SES_EN_FAZLA_MS = 15000;
let kaydedici = null, sesZaman = null;

async function konus() {
  if (kaydedici) { kaydedici.stop(); return; }
  let akis;
  try { akis = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true } }); }
  catch (e) { $("y2Durum").textContent = "Mikrofon açılamadı: " + e.message; return; }
  const tur = ["audio/webm;codecs=opus", "audio/ogg;codecs=opus", "audio/webm"].find((t) => MediaRecorder.isTypeSupported(t)) || "";
  const parcalar = [];
  kaydedici = new MediaRecorder(akis, tur ? { mimeType: tur } : {});
  kaydedici.ondataavailable = (e) => e.data.size && parcalar.push(e.data);
  kaydedici.onstop = async () => {
    clearTimeout(sesZaman); akis.getTracks().forEach((t) => t.stop()); kaydedici = null;
    $("konus").classList.remove("kayitta"); $("konus").textContent = "🎤 Konuş"; $("konus").disabled = true;
    $("y2Durum").textContent = "Tanınıyor…";
    try {
      const s = performance.now();
      const r = await fetch("/api/ses", { method: "POST", headers: { "Content-Type": tur || "application/octet-stream" }, body: new Blob(parcalar, { type: tur }) });
      const y = await r.json();
      if (!r.ok) throw new Error(y.detail || `sunucu ${r.status}`);
      if (!y.metin) { $("y2Durum").textContent = "Konuşma algılanmadı, tekrar deneyin."; return; }
      $("girdi").value = y.metin;
      await cevir();
      $("y2Durum").textContent += ` · ses ${y.ses_sn} sn → metin ${Math.round(performance.now() - s)} ms (tanıma ${y.tanima_ms} ms)`;
    } catch (e) { $("y2Durum").textContent = "Ses tanıma hatası: " + e.message; }
    finally { $("konus").disabled = false; }
  };
  kaydedici.start();
  $("konus").classList.add("kayitta"); $("konus").textContent = "⏹ Bitir";
  $("y2Durum").textContent = "Dinleniyor… (en çok 15 sn)";
  sesZaman = setTimeout(() => kaydedici?.stop(), SES_EN_FAZLA_MS);
}

export function yon2Durdur() { if (kaydedici) kaydedici.stop(); }

export function yon2Baslat() {
  $("konus").onclick = konus;
  $("cevir").onclick = cevir;
  $("girdi").onkeydown = (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); cevir(); } };
  $("tekrar").onclick = () => oynat(sira);
  iskeletCiz();
}
