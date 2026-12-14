"""Yön 2: Türkçe metin -> sözlük ifadeleri (işaret videosu). Kütüphanesiz: kalıp ifadeler + kök (önek) eşleme + istisnalar.
Sıra: önce çok kelimeli kalıplar (en uzun önce), sonra tek kelime kökleri. Eşleşmeyen kelime yazı olarak kalır (parmak alfabesi kapsam dışı).
"""
import re

# Çok kelimeli kalıplar (normalize edilmiş kelime dizileri). Son kelimeye ek gelebilir ("hoşça kalın", "yardım eder misiniz").
KALIP = [
    (("geçmiş", "olsun"), "gecmis_olsun"),
    (("hoşça", "kal"), "hoscakal"), (("güle", "güle"), "hoscakal"),
    (("teşekkür", "eder"), "tesekkur_ederim"), (("sağ", "ol"), "tesekkur_ederim"),
    (("özür", "dile"), "ozur_dilerim"), (("kusura", "bakma"), "ozur_dilerim"),
    (("yardım", "et"), "yardim"), (("yardım", "eder"), "yardim"), (("yardım", "ed"), "yardim"),
    (("afiyet", "olsun"), "afiyet_olsun"), (("memnun", "ol"), "memnun_olmak"),
]
# Tek kelime kökleri: kök -> sınıf. Kelime kökle başlamalı, kalan kısım <= EK_EN_FAZLA harf olmalı.
KOK = {
    "merhaba": "merhaba", "selam": "merhaba",
    "teşekkür": "tesekkur_ederim", "sağol": "tesekkur_ederim",
    "özür": "ozur_dilerim",
    "evet": "evet",
    "hayır": "hayir",
    "hasta": "hasta", "rahatsız": "hasta",
    "doktor": "doktor", "hekim": "doktor",
    "yardım": "yardim", "imdat": "yardim",
    "tamam": "tamam", "olur": "tamam", "peki": "tamam",
    "görüşürüz": "hoscakal", "hoşçakal": "hoscakal",   # Whisper bitişik yazıyor (WER ölçümünde bulundu)
    "ilaç": "ilac", "ilac": "ilac",   # ilacı, ilaca: ç -> c yumuşaması
    # Sözlük 3 (14.12.2026)
    "hastane": "hastane", "eczane": "eczane", "tuvalet": "tuvalet",
    "acık": "acikmak", "yorgun": "yorgun", "yorul": "yorgun",
    "bekle": "beklemek", "bekli": "beklemek",   # bekliyorum: e -> i daralması
    "anne": "anne", "baba": "baba", "afiyet": "afiyet_olsun", "memnun": "memnun_olmak",
    "nerede": "nerede", "nerde": "nerede", "kaza": "kaza",
}
# Kökle başlayan ama anlamı farklı kelimeler (önek eşleşmesini engeller)
ISTISNA = ("tamamen", "tamamla", "yardımcı", "hayırlı", "olursa", "olurdu", "selamet",
           "acıklı", "anneanne", "babaanne", "kazan", "kazak", "beklenti", "beklenmedik")   # hastane artık kendi işareti
EK_EN_FAZLA = 7


def kucuk(s):
    """Türkçe küçük harf: I -> ı, İ -> i (str.lower() 'I'yı 'i' yapar, yanlış)."""
    return s.replace("I", "ı").replace("İ", "i").lower()


def _kok_bul(k):
    if k.startswith(ISTISNA):
        return None
    for kok, sinif in sorted(KOK.items(), key=lambda x: -len(x[0])):
        if k.startswith(kok) and len(k) - len(kok) <= EK_EN_FAZLA:
            return sinif
    return None


def eslestir(metin):
    """-> [{"metin": özgün kelime(ler), "sinif": sınıf ya da None}] metindeki sırayla."""
    ham = re.findall(r"[^\W\d_]+(?:['’][^\W\d_]+)?|\d+", metin)
    norm = [kucuk(re.sub(r"['’].*", "", w)) for w in ham]   # "Doktor'a" -> "doktor"
    cikti, i = [], 0
    while i < len(ham):
        for kalip, sinif in sorted(KALIP, key=lambda x: -len(x[0])):
            n = len(kalip)
            if i + n <= len(norm) and all(norm[i + j] == kalip[j] for j in range(n - 1)) and norm[i + n - 1].startswith(kalip[-1]):
                cikti.append({"metin": " ".join(ham[i:i + n]), "sinif": sinif}); i += n; break
        else:
            cikti.append({"metin": ham[i], "sinif": _kok_bul(norm[i])}); i += 1
    return cikti


if __name__ == "__main__":   # birim testleri: python eslestir.py
    ORNEK = {
        "Merhaba, hastayım. Doktora ihtiyacım var.": ["merhaba", "hasta", "doktor", None, None],
        "Geçmiş olsun, ilacını aldın mı?": ["gecmis_olsun", "ilac", None, None],
        "Çok teşekkür ederim, hoşça kalın": [None, "tesekkur_ederim", "hoscakal"],
                "Tamamen iyiyim, sağ olun": [None, None, "tesekkur_ederim"],
        "Yardım eder misiniz? İMDAT": ["yardim", None, "yardim"],
        "Kusura bakmayın, HAYIR istemiyorum": ["ozur_dilerim", "hayir", None],
        "Doktor'a ilaç yazdırdım": ["doktor", "ilac", None],
        "Evet olur, görüşürüz": ["evet", "tamam", "hoscakal"],
        "Özür dilerim, yardımcı olamam": ["ozur_dilerim", None, None],
        "Hoşçakal. Kendine iyi bak.": ["hoscakal", None, None, None],
        "Hoşçakalın arkadaşlar": ["hoscakal", None],
        "Hastaneye gitmem lazım": ["hastane", None, None],
        "Eczane nerede?": ["eczane", "nerede"],
        "Tuvalet nerde": ["tuvalet", "nerede"],
        "Çok acıktım ve yoruldum": [None, "acikmak", None, "yorgun"],
        "Lütfen bekleyin, annem ve babam geliyor": [None, "beklemek", "anne", None, "baba", None],
        "Afiyet olsun, tanıştığımıza memnun oldum": ["afiyet_olsun", None, "memnun_olmak"],
        "Kaza oldu, yardım edin": ["kaza", None, "yardim"],
        "Yarışı kazandım, anneannem acıklı film izledi": [None, None, None, None, None, None],
        "Bekliyorum": ["beklemek"],
    }
    hata = 0
    for m, bek in ORNEK.items():
        al = [p["sinif"] for p in eslestir(m)]
        if al != bek: hata += 1; print("HATA:", m, al, "beklenen", bek)
    print(f"{len(ORNEK) - hata}/{len(ORNEK)} geçti")
