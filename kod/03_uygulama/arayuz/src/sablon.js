// Onaylanan ifade dizisinden Türkçe cümle. Önce en uzun eşleşen şablon (açgözlü), eşleşmeyen ifade tek başına cümle olur.
export const AD = {
  merhaba: "merhaba", tesekkur_ederim: "teşekkür ederim", ozur_dilerim: "özür dilerim", evet: "evet", hayir: "hayır",
  hasta: "hasta", doktor: "doktor", yardim: "yardım", tamam: "tamam", hoscakal: "hoşça kal", gecmis_olsun: "geçmiş olsun",
  ilac: "ilaç", hastane: "hastane", eczane: "eczane", tuvalet: "tuvalet", acikmak: "acıkmak", yorgun: "yorgun",
  beklemek: "beklemek", anne: "anne", baba: "baba", afiyet_olsun: "afiyet olsun", memnun_olmak: "memnun olmak",
  nerede: "nerede", kaza: "kaza", isaret_yok: "işaret yok",
};

// [ifade dizisi, cümle] — çok kelimeli şablonlar + tek ifade karşılıkları (TİD sırası: "hastane nerede" = hastane + nerede)
const SABLON = [
  [["hasta", "doktor"], "Hastayım, doktora ihtiyacım var."],
  [["hasta", "ilac"], "Hastayım, ilaca ihtiyacım var."],
  [["doktor", "yardim"], "Doktor, lütfen yardım edin."],
  [["yardim", "doktor"], "Yardım edin, doktor çağırın."],
  [["hayir", "tesekkur_ederim"], "Hayır, teşekkür ederim."],
  [["evet", "tesekkur_ederim"], "Evet, teşekkür ederim."],
  [["evet", "tamam"], "Evet, tamam."],
  [["tesekkur_ederim", "hoscakal"], "Teşekkür ederim, hoşça kalın."],
  [["hasta", "hastane"], "Hastayım, hastaneye gitmem gerek."],
  [["hastane", "nerede"], "Hastane nerede?"], [["eczane", "nerede"], "Eczane nerede?"],
  [["tuvalet", "nerede"], "Tuvalet nerede?"], [["doktor", "nerede"], "Doktor nerede?"],
  [["anne", "nerede"], "Annem nerede?"], [["baba", "nerede"], "Babam nerede?"],
  [["kaza", "yardim"], "Kaza oldu, yardım edin."], [["kaza", "doktor"], "Kaza oldu, doktor çağırın."],
  [["merhaba", "memnun_olmak"], "Merhaba, tanıştığımıza memnun oldum."],
  [["doktor", "beklemek"], "Doktoru bekliyorum."],
  [["hastane"], "Hastaneye gitmem gerek."], [["eczane"], "Eczaneye gitmem gerek."], [["tuvalet"], "Tuvalete gitmem gerek."],
  [["acikmak"], "Acıktım."], [["yorgun"], "Yorgunum."], [["beklemek"], "Lütfen bekleyin."],
  [["afiyet_olsun"], "Afiyet olsun."], [["memnun_olmak"], "Memnun oldum."], [["nerede"], "Nerede?"], [["kaza"], "Kaza oldu."],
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
