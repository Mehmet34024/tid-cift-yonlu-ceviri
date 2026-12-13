// Onaylanan ifade dizisinden Türkçe cümle. Önce en uzun eşleşen şablon (açgözlü), eşleşmeyen ifade tek başına cümle olur.
export const AD = {
  merhaba: "merhaba", tesekkur_ederim: "teşekkür ederim", ozur_dilerim: "özür dilerim", evet: "evet", hayir: "hayır",
  hasta: "hasta", doktor: "doktor", yardim: "yardım", tamam: "tamam", hoscakal: "hoşça kal", gecmis_olsun: "geçmiş olsun",
  ilac: "ilaç", isaret_yok: "işaret yok",
};

// [ifade dizisi, cümle] — 8 çok kelimeli şablon + tek ifade karşılıkları
const SABLON = [
  [["hasta", "doktor"], "Hastayım, doktora ihtiyacım var."],
  [["hasta", "ilac"], "Hastayım, ilaca ihtiyacım var."],
  [["doktor", "yardim"], "Doktor, lütfen yardım edin."],
  [["yardim", "doktor"], "Yardım edin, doktor çağırın."],
  [["hayir", "tesekkur_ederim"], "Hayır, teşekkür ederim."],
  [["evet", "tesekkur_ederim"], "Evet, teşekkür ederim."],
  [["evet", "tamam"], "Evet, tamam."],
  [["tesekkur_ederim", "hoscakal"], "Teşekkür ederim, hoşça kalın."],
  [["hasta"], "Hastayım."],
  [["doktor"], "Doktora ihtiyacım var."],
  [["ilac"], "İlaca ihtiyacım var."],
  [["yardim"], "Yardıma ihtiyacım var."],
  [["merhaba"], "Merhaba."],
  [["tesekkur_ederim"], "Teşekkür ederim."],
  [["ozur_dilerim"], "Özür dilerim."],
  [["gecmis_olsun"], "Geçmiş olsun."],
  [["hoscakal"], "Hoşça kalın."],
  [["evet"], "Evet."], [["hayir"], "Hayır."], [["tamam"], "Tamam."],
].sort((a, b) => b[0].length - a[0].length);

export function cumle(ifadeler) {
  const cikti = [];
  for (let i = 0; i < ifadeler.length; ) {
    const s = SABLON.find(([d]) => d.every((x, j) => ifadeler[i + j] === x));
    if (s) { cikti.push(s[1]); i += s[0].length; }
    else { const a = AD[ifadeler[i]] ?? ifadeler[i]; cikti.push(a[0].toLocaleUpperCase("tr") + a.slice(1) + "."); i++; }
  }
  return cikti.join(" ");
}
