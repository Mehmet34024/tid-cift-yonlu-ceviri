"""Proje sahibi test girişi: şifre kodda/commit'te tutulmaz. .env'de yalnızca PBKDF2-SHA256 özeti (tuzlu) durur.
Şifre belirleme (proje kökünden): C:\\TID_proje\\venv\\Scripts\\python.exe kod\\03_uygulama\\sunucu\\sifre.py
"""
import getpass, hashlib, hmac, os, secrets

KOK = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
ENV = os.environ.get("TID_ENV", os.path.join(KOK, ".env"))   # TID_ENV: test için ayrı dosya
TUR = 600_000   # OWASP 2023 önerisi (PBKDF2-HMAC-SHA256)


def ozet(sifre, tuz=None, tur=TUR):
    tuz = tuz or secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", sifre.encode("utf-8"), bytes.fromhex(tuz), tur).hex()
    return f"pbkdf2_sha256${tur}${tuz}${h}"


def dogrula(sifre, kayit):
    try:
        _, tur, tuz, h = kayit.split("$")
        return hmac.compare_digest(ozet(sifre, tuz, int(tur)).split("$")[3], h)
    except (ValueError, AttributeError):
        return False


def env_oku():
    d = {}
    if os.path.exists(ENV):
        for satir in open(ENV, encoding="utf-8"):
            if "=" in satir and not satir.lstrip().startswith("#"):
                k, v = satir.split("=", 1); d[k.strip()] = v.strip()
    return d


if __name__ == "__main__":
    d = env_oku()
    k = input(f"Kullanıcı adı [{d.get('TID_SAHIP_KULLANICI', 'mehmet')}]: ").strip() or d.get("TID_SAHIP_KULLANICI", "mehmet")
    s1 = getpass.getpass("Şifre (en az 8 karakter, ekranda görünmez): ")
    if len(s1) < 8: raise SystemExit("Şifre en az 8 karakter olmalı.")
    if getpass.getpass("Şifre (tekrar): ") != s1: raise SystemExit("Şifreler aynı değil.")
    d.update(TID_SAHIP_KULLANICI=k, TID_SAHIP_SIFRE_OZET=ozet(s1))
    with open(ENV, "w", encoding="utf-8") as f:
        f.write("# Yerel ayarlar - paylaşmayın, commit'lemeyin (.gitignore'da)\n" + "".join(f"{a}={b}\n" for a, b in d.items()))
    print(f"Kaydedildi: {ENV} (yalnızca özet). Sunucuyu yeniden başlatın.")
