// Proje sahibi test bölümü: giriş -> kelime seç -> AUTSL test örneği (görülmeyen kişi) -> aynı top-3 / onay / cümle akışı.
// Oturum anahtarı yalnız sekme boyunca (sessionStorage); şifre tarayıcıda saklanmaz.
import { AD } from "./sablon.js";

const $ = (id) => document.getElementById(id);
let token = sessionStorage.getItem("tid_sahip") || "", dogru = 0, toplam = 0;

const api = async (yol, govde, yontem) => {
  const r = await fetch(yol, { method: yontem || (govde ? "POST" : "GET"), headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
    body: govde ? JSON.stringify(govde) : undefined });
  if (r.status === 401 && yol !== "/api/sahip/giris") { cik(); throw new Error("Oturum süresi doldu, yeniden giriş yapın"); }
  const j = await r.json();
  if (!r.ok) throw new Error(j.detail || `hata ${r.status}`);
  return j;
};

async function ac() {
  const kelimeler = await api("/api/sahip/kelimeler");
  $("kelime").innerHTML = kelimeler.map((k) => `<option value="${k.sinif}">${AD[k.sinif] ?? k.sinif} (${k.ornek} örnek)</option>`).join("");
  $("eksikEtiket").innerHTML = kelimeler.map((k) => `<option value="${k.sinif}">${AD[k.sinif] ?? k.sinif}</option>`).join("");
  $("girisForm").hidden = true; $("testPanel").hidden = false;
  sayacYaz(await api("/api/sahip/kayit"));
}

// ---- kendi kamera kayıtları: yalnızca giriş yapılmışsa ve kutu işaretliyse; kutu her oturumda kapalı başlar ----
let sonKamera = null;   // son kamera kaydı {kareler, y}; onaylanınca/kaydedilince boşalır (aynı kayıt iki kez yazılmaz)

function sayacYaz(o) {
  $("kayitSayac").textContent = o.sayi ? `${o.sayi} kayıt (ilk tahmin doğru: ${o.dogru})` : "henüz kayıt yok";
}

async function kaydet(etiket, secim) {
  if (!sonKamera || !token || !$("kayitAcik").checked) return;
  const { kareler, y } = sonKamera; sonKamera = null; $("eksikSatir").hidden = true;
  try { sayacYaz(await api("/api/sahip/kayit", { etiket, kareler, top3: y.top3, secim })); }
  catch (err) { $("kayitSayac").textContent = "Kayıt hatası: " + err.message; }
}

// main.js: kamera kaydı tanındığında
export function kameraSonucu(kareler, y) {
  sonKamera = { kareler, y };
  $("eksikSatir").hidden = !(token && $("kayitAcik").checked);
}

// main.js: bir kart onaylandığında (veri seti örneğinde sonKamera boş -> kaydedilmez)
export function onaylandi(sinif) { kaydet(sinif, "kart"); }

function cik() {
  if (token) fetch("/api/sahip/cikis", { method: "POST", headers: { Authorization: `Bearer ${token}` } });
  token = ""; sessionStorage.removeItem("tid_sahip");
  $("testPanel").hidden = true; $("girisForm").hidden = false; $("ornekVideo").removeAttribute("src");
}

export function sahipBaslat(goster) {
  $("girisForm").onsubmit = async (e) => {
    e.preventDefault(); $("girisDurum").textContent = "Kontrol ediliyor…";
    try {
      const j = await api("/api/sahip/giris", { kullanici: $("kullanici").value, sifre: $("sifre").value });
      token = j.token; sessionStorage.setItem("tid_sahip", token); $("sifre").value = ""; $("girisDurum").textContent = "";
      await ac();
    } catch (err) { $("girisDurum").textContent = err.message; }
  };
  $("cikis").onclick = cik;
  $("kayitAcik").onchange = () => { $("eksikSatir").hidden = !(sonKamera && $("kayitAcik").checked); };
  $("eksikKaydet").onclick = () => kaydet($("eksikEtiket").value, "liste");
  $("kayitGeriAl").onclick = async () => {
    try { sayacYaz(await api("/api/sahip/kayit/son", null, "DELETE")); } catch (err) { $("kayitSayac").textContent = err.message; }
  };
  $("dene").onclick = async () => {
    $("dene").disabled = true; sonKamera = null; $("eksikSatir").hidden = true;   // veri seti örneği kendi kaydımız değildir
    try {
      const s = performance.now(), y = await api("/api/sahip/ornek", { sinif: $("kelime").value });
      goster(y, Math.round(performance.now() - s));
      const ok = y.top3[0].sinif === y.gercek; toplam++; dogru += ok;
      $("testSonuc").innerHTML = `Gerçek: <b>${AD[y.gercek]}</b> · Model: <span class="${ok ? "dogru" : "yanlis"}">${AD[y.top3[0].sinif]} ${ok ? "✓" : "✗"}</span>` +
        `<br><span class="ipucu">${y.kaynak} · ${y.kisi} · ${y.ornek}</span>`;
      $("sayac").textContent = `Bu oturum: ${dogru}/${toplam} doğru`;
      $("ornekVideo").src = `/api/sahip/video/${y.ornek}?token=${encodeURIComponent(token)}`;
      $("ornekVideo").play().catch(() => {});
    } catch (err) { $("testSonuc").textContent = err.message; }
    $("dene").disabled = false;
  };
  if (token) ac().catch(() => cik());
}
