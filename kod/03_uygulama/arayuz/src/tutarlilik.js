// Risk 4: aynı klibin Python (ozellik_cikar_v2.isle) ve tarayıcı (noktalar.js) çıkarımları sunucuda karşılaştırılır.
// Python hattı kareleri sırayla okur ve k0..k1 arasında ızgara kuralıyla seçer; burada aynı k kareleri (k+0,5)/fps anına atlanarak alınır.
import { olustur, Izgara } from "./noktalar.js";

const delegate = new URLSearchParams(location.search).get("delegate") || "CPU";
const v = document.getElementById("v"), durum = document.getElementById("durum"), tablo = document.getElementById("tablo");
window.tutarlilikSonuc = [];

const bekle = (el, olay) => new Promise((ok) => el.addEventListener(olay, ok, { once: true }));
// seeked sonrası kare çözülmüş olur (readyState>=2); rVFC gizli sekmede hiç tetiklenmeyebildiği için zaman aşımıyla yarışır.
async function atla(t) {
  v.currentTime = t; await bekle(v, "seeked");
  await Promise.race([new Promise((ok) => v.requestVideoFrameCallback(() => ok())), new Promise((ok) => setTimeout(ok, 60))]);
}

async function klipIsle(k) {
  v.src = `/api/test/video/${k.video}`; await bekle(v, "loadeddata");
  const c = await olustur(delegate), iz = new Izgara(), kareler = [];
  const k0 = Math.round(k.b * k.fps), k1 = Math.round(k.e * k.fps);
  let sure = 0;
  for (let n = k0; n < Math.min(k1, k.kare); n++) {
    const t = (n - k0) / k.fps;
    if (!iz.al(t)) continue;
    await atla((n + 0.5) / k.fps);
    const s = performance.now();
    kareler.push(c.kare(v, Math.trunc(t * 1000)));
    sure += performance.now() - s;
  }
  c.kapat();
  const r = await fetch("/api/test/karsilastir", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ video: k.video, kareler, istemci: { delegate, kare_basina_ms: +(sure / kareler.length).toFixed(1) } }) });
  return r.json();
}

document.getElementById("basla").onclick = async () => {
  const secim = new URLSearchParams(location.search).get("klip");   // ?klip=doktor -> yalnızca o ifade
  const klipler = (await (await fetch("/api/test/klipler")).json()).filter((k) => !secim || k.ifade === secim);
  tablo.innerHTML = "<tr><th>ifade</th><th>kare P/T</th><th>poz fark (ort/medyan)</th><th>sol el P/T/uyum/fark</th><th>sağ el P/T/uyum/fark</th><th>Python top-1</th><th>Tarayıcı top-1</th><th>aynı</th><th>ms/kare</th></tr>";
  for (const k of klipler) {
    durum.textContent = `${k.ifade} işleniyor...`;
    const s = await klipIsle(k); window.tutarlilikSonuc.push(s);
    const e = (x) => `${x.python_var}/${x.tarayici_var}/${x.uyum}/${x.ort_mutlak_fark}`;
    tablo.insertAdjacentHTML("beforeend", `<tr><td>${s.ifade}</td><td>${s.kare_python}/${s.kare_tarayici}</td><td>${s.poz_ort_mutlak_fark} / ${s.poz_medyan_mutlak_fark}</td><td>${e(s.el.sol)}</td><td>${e(s.el.sag)}</td><td>${s.python_top3[0].sinif} ${s.python_top3[0].olasilik}</td><td>${s.tarayici_top3[0].sinif} ${s.tarayici_top3[0].olasilik}</td><td>${s.top1_ayni ? "✓" : "✗"}</td><td>${s.istemci.kare_basina_ms}</td></tr>`);
  }
  durum.textContent = "bitti (sonuclar/tutarlilik_testi.json)";
  window.tutarlilikBitti = true;
};
