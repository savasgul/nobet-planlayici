"""Yerel veri saklama (JSON).

Klasör (NOBET_VERI_KLASORU ile değiştirilebilir):
    macOS    ~/Library/Application Support/NobetPlanlayici
    Windows  %LOCALAPPDATA%\\NobetPlanlayici
    ayarlar.json          alanlar, kişiler, çözücü ve Claude ayarları
    arsiv/YYYY-AA.json    oluşturulan/içe aktarılan aylık çizelgeler (yıllık döküm için)
    kurallar/YYYY-AA.txt  o ay için yazılan kurallar metni

API anahtarı dosyaya yazılmaz; işletim sisteminin güvenli deposunda (keyring) tutulur:
macOS Anahtar Zinciri / Windows Kimlik Bilgisi Yöneticisi.
"""
import json
import os
import re
import sys
import uuid
from datetime import date, datetime, timedelta

from . import VARSAYILAN_ALANLAR, VARSAYILAN_MIN_ARALIK
from .kurallar_kalici import kural_kisileri

KEYRING_SERVIS = "NobetPlanlayici"
KEYRING_KULLANICI = "anthropic_api_key"
VARSAYILAN_MODEL = "claude-opus-5-5"
VARSAYILAN_EFFORT = "high"


def veri_klasoru():
    if sys.platform == "win32":
        ana = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~\\AppData\\Local")
    else:
        ana = os.path.expanduser("~/Library/Application Support")
    yol = os.environ.get("NOBET_VERI_KLASORU") or os.path.join(ana, "NobetPlanlayici")
    os.makedirs(yol, exist_ok=True)
    return yol


def yeni_id(on_ek):
    return f"{on_ek}_{uuid.uuid4().hex[:8]}"


def _atomik_yaz(yol, metin):
    gecici = yol + ".tmp"
    with open(gecici, "w", encoding="utf-8") as f:
        f.write(metin)
    os.replace(gecici, yol)


class Depo:
    def __init__(self, klasor=None):
        self.klasor = klasor or veri_klasoru()
        os.makedirs(os.path.join(self.klasor, "arsiv"), exist_ok=True)
        os.makedirs(os.path.join(self.klasor, "kurallar"), exist_ok=True)
        self.ayarlar = self._ayarlari_yukle()

    # ------------------------------------------------------------------ ayarlar
    @property
    def _ayar_yolu(self):
        return os.path.join(self.klasor, "ayarlar.json")

    def _ayarlari_yukle(self):
        varsayilan = {
            "alanlar": [{"id": yeni_id("alan"), "ad": ad} for ad in VARSAYILAN_ALANLAR],
            "kisiler": [],
            "min_aralik": VARSAYILAN_MIN_ARALIK,
            "sure": 30,
            "model": VARSAYILAN_MODEL,
            "effort": VARSAYILAN_EFFORT,
            "kurallar": [],  # kalıcı kurallar (bkz. kurallar_kalici.py)
        }
        if os.path.exists(self._ayar_yolu):
            with open(self._ayar_yolu, encoding="utf-8") as f:
                veri = json.load(f)
            for k, v in varsayilan.items():
                veri.setdefault(k, v)
            return veri
        return varsayilan

    def kaydet(self):
        _atomik_yaz(self._ayar_yolu, json.dumps(self.ayarlar, ensure_ascii=False, indent=2))

    @property
    def alanlar(self):
        return self.ayarlar["alanlar"]

    @property
    def kisiler(self):
        return self.ayarlar["kisiler"]

    def alan_adlari(self):
        return [a["ad"] for a in self.alanlar]

    def kisi_ekle(self, ad, alan_idleri=None, onceki_nobet=None):
        ad = ad.strip()
        if not ad:
            raise ValueError("Ad boş olamaz.")
        if any(k["ad"].casefold() == ad.casefold() for k in self.kisiler):
            raise ValueError(f"{ad} zaten listede.")
        kisi = {
            "id": yeni_id("kisi"),
            "ad": ad,
            "alanlar": list(alan_idleri) if alan_idleri is not None else [a["id"] for a in self.alanlar],
            "onceki_nobet": onceki_nobet.isoformat() if onceki_nobet else None,
            "secili": True,
        }
        self.kisiler.append(kisi)
        return kisi

    @property
    def kurallar(self):
        return self.ayarlar.setdefault("kurallar", [])

    def kisinin_kurallari(self, kisi_id):
        return [r for r in self.kurallar if kisi_id in kural_kisileri(r)]

    def kisi_sil(self, kisi_id):
        """Kişiyi ve ona başvuran kalıcı kuralları siler."""
        self.ayarlar["kisiler"] = [k for k in self.kisiler if k["id"] != kisi_id]
        self.ayarlar["kurallar"] = [r for r in self.kurallar if kisi_id not in kural_kisileri(r)]
        for r in self.kurallar:
            if r.get("haric"):  # birikimli adalette kişiye özel ay istisnaları
                r["haric"] = [h for h in r["haric"] if h[0] != kisi_id]

    def alan_ekle(self, ad):
        ad = ad.strip()
        if not ad:
            raise ValueError("Alan adı boş olamaz.")
        if any(a["ad"].casefold() == ad.casefold() for a in self.alanlar):
            raise ValueError(f"{ad} adlı alan zaten var.")
        alan = {"id": yeni_id("alan"), "ad": ad}
        self.alanlar.append(alan)
        # Yeni alan varsayılan olarak herkese açılır; Ayarlar'dan kaldırılabilir.
        for k in self.kisiler:
            k["alanlar"].append(alan["id"])
        return alan

    def alan_sil(self, alan_id):
        """Alanı (ve o alana ait 'alan kapalı' kurallarını) siler; alanı kalmayan kişileri döndürür."""
        self.ayarlar["alanlar"] = [a for a in self.alanlar if a["id"] != alan_id]
        self.ayarlar["kurallar"] = [r for r in self.kurallar if r.get("alan") != alan_id]
        alansiz = []
        for k in self.kisiler:
            k["alanlar"] = [a for a in k["alanlar"] if a != alan_id]
            if not k["alanlar"]:
                alansiz.append(k["ad"])
        return alansiz

    # ------------------------------------------------------------------ arşiv
    def _arsiv_yolu(self, yil, ay):
        return os.path.join(self.klasor, "arsiv", f"{yil}-{ay:02d}.json")

    def arsiv_var_mi(self, yil, ay):
        return os.path.exists(self._arsiv_yolu(yil, ay))

    def arsiv_kaydet(self, kayit):
        kayit = dict(kayit)
        kayit.setdefault("kaydedilme", datetime.now().isoformat(timespec="seconds"))
        _atomik_yaz(self._arsiv_yolu(kayit["yil"], kayit["ay"]),
                    json.dumps(kayit, ensure_ascii=False, indent=1))

    def arsiv_oku(self, yil, ay):
        yol = self._arsiv_yolu(yil, ay)
        if not os.path.exists(yol):
            return None
        with open(yol, encoding="utf-8") as f:
            return json.load(f)

    def arsiv_aylari(self):
        """Arşivdeki ayların "YYYY-AA" etiketleri, yeniden eskiye."""
        adlar = (os.path.splitext(d) for d in os.listdir(os.path.join(self.klasor, "arsiv")))
        return sorted((kok for kok, uz in adlar if uz == ".json" and re.fullmatch(r"\d{4}-\d{2}", kok)),
                      reverse=True)

    def yil_arsivi(self, yil):
        return {ay: k for ay in range(1, 13) if (k := self.arsiv_oku(yil, ay))}

    def onceki_ay_nobetleri(self, kisi, yil, ay):
        """Önceki aydaki nöbet tarihleri: arşivden; yoksa elle girilen son nöbet tarihi."""
        onceki_ay = date(yil, ay, 1) - timedelta(days=1)
        kayit = self.arsiv_oku(onceki_ay.year, onceki_ay.month)
        if kayit:
            return sorted(date(onceki_ay.year, onceki_ay.month, a["gun"])
                          for a in kayit["atamalar"] if a["kisi"] == kisi["ad"])
        t = self.onceki_nobet(kisi, yil, ay)
        return [t] if t else []

    def onceki_nobet(self, kisi, yil, ay):
        """Önceki ayın son nöbeti: önce arşivden, yoksa kişi kaydındaki elle girilen tarih."""
        onceki_ay = date(yil, ay, 1) - timedelta(days=1)
        kayit = self.arsiv_oku(onceki_ay.year, onceki_ay.month)
        if kayit:
            gunler = [a["gun"] for a in kayit["atamalar"] if a["kisi"] == kisi["ad"]]
            return date(onceki_ay.year, onceki_ay.month, max(gunler)) if gunler else None
        if kisi.get("onceki_nobet"):
            t = date.fromisoformat(kisi["onceki_nobet"])
            return t if t < date(yil, ay, 1) else None
        return None

    # ------------------------------------------------------------------ kurallar metni
    def _kural_yolu(self, yil, ay):
        return os.path.join(self.klasor, "kurallar", f"{yil}-{ay:02d}.txt")

    def kural_metni_oku(self, yil, ay):
        yol = self._kural_yolu(yil, ay)
        if not os.path.exists(yol):
            return ""
        with open(yol, encoding="utf-8") as f:
            return f.read()

    def kural_metni_yaz(self, yil, ay, metin):
        _atomik_yaz(self._kural_yolu(yil, ay), metin)


# ---------------------------------------------------------------------- API anahtarı
def api_anahtari_oku():
    try:
        import keyring
        anahtar = keyring.get_password(KEYRING_SERVIS, KEYRING_KULLANICI)
    except Exception:
        anahtar = None
    return anahtar or os.environ.get("ANTHROPIC_API_KEY")


def api_anahtari_yaz(anahtar):
    import keyring
    if anahtar:
        keyring.set_password(KEYRING_SERVIS, KEYRING_KULLANICI, anahtar.strip())
    else:
        try:
            keyring.delete_password(KEYRING_SERVIS, KEYRING_KULLANICI)
        except Exception:
            pass
