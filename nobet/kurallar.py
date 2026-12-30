"""Kurallar metnini (serbest Türkçe) kişi bazında yapılandırılmış kurala çevirir.

Her kişi için üç küme üretilir:
    mazeret     : o gün nöbet yazılamaz (sert)
    istenen     : o gün mutlaka nöbet yazılır (sert)
    istenmeyen  : o gün mümkünse nöbet yazılmaz (yumuşak)
Ayrıca bu aya özel "A ile B aynı gün nöbet tutmasın" çiftleri (ciftler, sert).
Kalıcı kurallar bu metinden değil, Ayarlar > Kurallar'dan gelir (kurallar_kalici.py).

İki yol vardır:
    claude_yorumla : Claude API ile serbest metni yorumlar. Gizlilik için kişi adları
                     gönderilmeden önce yerelde K01, K02 ... kodlarına çevrilir.
    yerel_yorumla  : İnternet/anahtar yoksa basit söz dizimi:
                     "Ayşe Kara: mazeret 3-5; ister 12; istemez 20 25, hafta sonu"
"""
import json
import re
from dataclasses import dataclass, field
from datetime import date

from .takvim import AY_ADLARI, GUN_ADLARI, gun_sayisi

TURLER = ("mazeret", "istenen", "istenmeyen")
TUR_ETIKET = {"mazeret": "Mazeret", "istenen": "Nöbet istenen", "istenmeyen": "Nöbet istenmeyen"}

# 1M token başına (girdi, çıktı) dolar; tahmini maliyet göstermek için
FIYATLAR = {
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
}

UNVANLAR = {"dr", "doç", "doc", "prof", "uzm", "op", "yrd", "asist", "asis", "arş", "ars", "gör"}


@dataclass
class KuralSonucu:
    kurallar: dict = field(default_factory=dict)  # ad -> {"mazeret": set, "istenen": set, "istenmeyen": set}
    uyarilar: list = field(default_factory=list)
    ciftler: list = field(default_factory=list)   # [(ad, ad)] bu ay aynı gün nöbet tutmayacaklar
    kaynak: str = ""
    kullanim: dict | None = None  # {"girdi": int, "cikti": int, "dolar": float}

    def kisi(self, ad):
        return self.kurallar.setdefault(ad, {t: set() for t in TURLER})

    def cift_ekle(self, a, b):
        if a != b and not any({a, b} == set(c) for c in self.ciftler):
            self.ciftler.append((a, b))

    def bos_mu(self):
        return not self.ciftler and not any(any(v.values()) for v in self.kurallar.values())


# --------------------------------------------------------------------------
# Yardımcılar
# --------------------------------------------------------------------------
def tr_kucuk(metin):
    """Türkçe'ye uygun küçük harf; uzunluğu korur (İ->i, I->ı)."""
    return metin.replace("İ", "i").replace("I", "ı").lower()


def gunleri_yaz(gunler):
    """{3,4,5,12} -> '3-5 12'"""
    gunler = sorted(gunler)
    parcalar, i = [], 0
    while i < len(gunler):
        j = i
        while j + 1 < len(gunler) and gunler[j + 1] == gunler[j] + 1:
            j += 1
        if j - i >= 2:
            parcalar.append(f"{gunler[i]}-{gunler[j]}")
        else:
            parcalar.extend(str(g) for g in gunler[i:j + 1])
        i = j + 1
    return " ".join(parcalar)


def gunleri_oku(metin, n_gun):
    """'3-5 12' -> {3,4,5,12}; hatalıysa ValueError."""
    sonuc = set()
    for parca in re.split(r"[\s,;/]+", (metin or "").strip()):
        if not parca:
            continue
        m = re.fullmatch(r"(\d+)(?:-(\d+))?", parca)
        if not m:
            raise ValueError(f"'{parca}' gün olarak anlaşılamadı")
        bas = int(m.group(1))
        son = int(m.group(2) or bas)
        if bas > son:
            raise ValueError(f"'{parca}': aralığın başı sonundan büyük")
        if not (1 <= bas and son <= n_gun):
            raise ValueError(f"'{parca}': ay {n_gun} gün")
        sonuc.update(range(bas, son + 1))
    return sonuc


def _ad_parcalari(ad):
    parcalar = [p for p in re.split(r"[\s.]+", tr_kucuk(ad)) if p]
    return [p for p in parcalar if p not in UNVANLAR]


def takma_adlar(adlar):
    """Her kişi için metinde geçebilecek yazılışlar -> ad. Belirsiz olanlar elenir."""
    aday = {}
    for ad in adlar:
        parcalar = _ad_parcalari(ad)
        secenekler = {tr_kucuk(ad).strip(), " ".join(parcalar)}
        if len(parcalar) >= 2:
            secenekler.add(f"{parcalar[0]} {parcalar[-1]}")
            secenekler.add(parcalar[-1])  # soyad
        if parcalar:
            secenekler.add(parcalar[0])  # ad
        for s in secenekler:
            if s:
                aday.setdefault(s, set()).add(ad)
    return {s: next(iter(a)) for s, a in aday.items() if len(a) == 1}


def adlari_bul(metin, adlar):
    """Metindeki kişi adlarının konumları: [(bas, son, ad)], uzun eşleşme önce, çakışmasız."""
    norm = tr_kucuk(metin)
    if len(norm) != len(metin):  # beklenmez; güvenli tarafta kal
        norm = metin.lower()
    bulunan = []
    dolu = [False] * len(metin)
    for takma, ad in sorted(takma_adlar(adlar).items(), key=lambda x: -len(x[0])):
        parcalar = [re.escape(p) for p in re.split(r"[\s.]+", takma) if p]
        desen = r"(?<!\w)" + r"[\s.]+".join(parcalar) + r"\.?(?!\w)"
        for m in re.finditer(desen, norm):
            if any(dolu[m.start():m.end()]):
                continue
            # Başında unvan varsa (Dr. Ayşe) onu da kapsa
            bas = m.start()
            onceki = re.search(r"(?:(?<!\w)(?:" + "|".join(UNVANLAR) + r")\.?\s*)+$", norm[:bas])
            if onceki and not any(dolu[onceki.start():bas]):
                bas = onceki.start()
            for i in range(bas, m.end()):
                dolu[i] = True
            bulunan.append((bas, m.end(), ad))
    return sorted(bulunan)


def maskele(metin, adlar):
    """Adları K01.. kodlarıyla değiştirir. Dönüş: (maskeli metin, {kod: ad})."""
    kod_ad = {f"K{i + 1:02d}": ad for i, ad in enumerate(adlar)}
    ad_kod = {ad: kod for kod, ad in kod_ad.items()}
    parcalar, son = [], 0
    for bas, bit, ad in adlari_bul(metin, adlar):
        parcalar.append(metin[son:bas])
        parcalar.append(ad_kod[ad])
        son = bit
    parcalar.append(metin[son:])
    return "".join(parcalar), kod_ad


def maskeyi_kaldir(metin, kod_ad):
    return re.sub(r"\bK\d{2}\b", lambda m: kod_ad.get(m.group(0), m.group(0)), metin)


def ay_bilgisi(yil, ay, kirmizi=()):
    satirlar = []
    for g in range(1, gun_sayisi(yil, ay) + 1):
        gun_adi = GUN_ADLARI[date(yil, ay, g).weekday()]
        ek = " (resmi tatil/bayram)" if g in kirmizi else ""
        satirlar.append(f"{g} {AY_ADLARI[ay - 1]} {yil}: {gun_adi}{ek}")
    return "\n".join(satirlar)


# --------------------------------------------------------------------------
# Claude ile yorumlama
# --------------------------------------------------------------------------
SISTEM = """Bir hastanenin aylık doktor nöbet çizelgesi için yazılmış Türkçe kural notlarını \
yapılandırılmış veriye çeviriyorsun. Kişi adları gizlilik için K01, K02 gibi kodlara \
çevrilmiştir; yalnızca bu kodları kullan.

Her kişi için üç tür gün listesi çıkar (ayın gün numaraları, 1'den başlar):
- mazeret_gunleri: kişinin nöbet TUTAMAYACAĞI günler (izin, rapor, kongre, mazeret, \
"yok", "gelemez", "müsait değil" gibi).
- istenen_gunler: kişinin nöbet tutmak İSTEDİĞİ / kesin yazılması istenen günler.
- istenmeyen_gunler: kişinin nöbet tutmak İSTEMEDİĞİ ama kesin engeli olmayan günler \
("istemiyor", "tercih etmiyor", "mümkünse olmasın").

Ayrıca ayni_gun_olmasin listesine, metinde "A ile B aynı gün nöbet tutmasın / denk \
gelmesin" gibi açıkça istenen kişi çiftlerini yaz (kod1, kod2).

Kurallar:
- "3-5 arası", "3'ünden 5'ine kadar" gibi aralıkları tek tek günlere aç (3, 4, 5).
- "hafta sonları", "cumaları", "ayın ilk haftası", "bayramda" gibi ifadeleri verilen \
takvime bakarak gün numaralarına çevir. Hafta sonu = Cumartesi ve Pazar.
- Yalnızca planlanan aya ait günleri yaz. Başka aya ait tarihleri ve ayın dışındaki \
günleri yazma; bunları anlasilamayanlar listesine ekle.
- Metinde kod olarak geçmeyen bir isim, ne demek istendiği belirsiz bir cümle ya da \
yukarıdakilerden başka türde bir kural varsa (ör. "iki kişi birlikte nöbet tutsun", \
"ayda en çok 5 nöbet", "üst üste hafta sonu olmasın") onu tahmin etme; anlasilamayanlar \
listesine, metindeki haliyle ve kısa bir nedenle ekle. Bu tür kalıcı kurallar \
uygulamanın Ayarlar > Kurallar bölümünden girilir; nedende bunu belirt.
- Kuralı olmayan kişiyi listeye koyma. Bir kişinin bir türde günü yoksa boş liste ver.
- Aynı günü bir kişi için hem mazeret hem istenen gibi çelişkili yazma; çelişki varsa \
anlasilamayanlar listesinde belirt."""


def _sema(kodlar):
    gun_listesi = {"type": "array", "items": {"type": "integer"}}
    return {
        "type": "object",
        "properties": {
            "kurallar": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "kod": {"type": "string", "enum": list(kodlar)},
                        "mazeret_gunleri": gun_listesi,
                        "istenen_gunler": gun_listesi,
                        "istenmeyen_gunler": gun_listesi,
                    },
                    "required": ["kod", "mazeret_gunleri", "istenen_gunler", "istenmeyen_gunler"],
                    "additionalProperties": False,
                },
            },
            "ayni_gun_olmasin": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "kod1": {"type": "string", "enum": list(kodlar)},
                        "kod2": {"type": "string", "enum": list(kodlar)},
                    },
                    "required": ["kod1", "kod2"],
                    "additionalProperties": False,
                },
            },
            "anlasilamayanlar": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {"metin": {"type": "string"}, "neden": {"type": "string"}},
                    "required": ["metin", "neden"],
                    "additionalProperties": False,
                },
            },
        },
        "required": ["kurallar", "ayni_gun_olmasin", "anlasilamayanlar"],
        "additionalProperties": False,
    }


class ClaudeHatasi(Exception):
    pass


def _api_hata_metni(kod, ileti):
    """Kullanıcının çözebileceği API hatalarını Türkçe açıklar; kalanında özgün ileti görünür."""
    kucuk = ileti.lower()
    if kod == 402 or "credit balance" in kucuk:
        return ("Claude API hesabında kredi kalmamış ya da ödeme sorunu var. Claude Console > "
                "Billing bölümünden kredi yükleyin.")
    if "organization has been disabled" in kucuk:
        return "Claude API hesabı (kuruluş) devre dışı bırakılmış. Claude Console'dan kontrol edin."
    if kod >= 500:
        return f"Claude şu anda yanıt veremiyor (sunucu hatası {kod}). Biraz sonra tekrar deneyin."
    return f"Claude API hatası ({kod}): {ileti}"


def claude_yorumla(metin, adlar, yil, ay, api_anahtari, model, effort="high", kirmizi=()):
    """Kurallar metnini Claude ile yorumlar. adlar: bilinen tüm kişi adları."""
    import anthropic

    maskeli, kod_ad = maskele(metin, adlar)
    n_gun = gun_sayisi(yil, ay)
    kullanici = (
        f"Planlanan ay: {AY_ADLARI[ay - 1]} {yil} ({n_gun} gün).\n\n"
        f"Takvim:\n{ay_bilgisi(yil, ay, kirmizi)}\n\n"
        f"Geçerli kişi kodları: {', '.join(kod_ad)}\n\n"
        f"Kural notları:\n<notlar>\n{maskeli}\n</notlar>"
    )
    istek = dict(
        model=model,
        max_tokens=16000,
        system=SISTEM,
        messages=[{"role": "user", "content": kullanici}],
        output_config={
            "effort": effort,
            "format": {"type": "json_schema", "schema": _sema(kod_ad)},
        },
    )
    client = anthropic.Anthropic(api_key=api_anahtari) if api_anahtari else anthropic.Anthropic()
    try:
        try:
            # Güvenlik sınıflandırıcısı reddederse sunucu tarafında yedek modele geçilir
            yanit = client.beta.messages.create(
                betas=["server-side-fallback-2026-07-01"], fallbacks="default", **istek
            )
        except anthropic.BadRequestError as e:
            if "fallback" not in str(e).lower():
                raise
            yanit = client.messages.create(**istek)
    except anthropic.AuthenticationError:
        raise ClaudeHatasi("API anahtarı geçersiz ya da iptal edilmiş. Ayarlar > Genel bölümünden "
                           "yeni bir anahtar girin.")
    except anthropic.PermissionDeniedError:
        raise ClaudeHatasi("API anahtarının bu işlem için izni yok. Anahtarın yetkilerini Claude "
                           "Console'dan kontrol edin.")
    except anthropic.NotFoundError:
        raise ClaudeHatasi(f"“{model}” modeli bulunamadı ya da hesabınıza açık değil. "
                           "Ayarlar > Genel bölümünden modeli kontrol edin.")
    except anthropic.RateLimitError:
        raise ClaudeHatasi("Claude API istek sınırına takıldı. Biraz sonra tekrar deneyin.")
    except anthropic.APIConnectionError:
        raise ClaudeHatasi("Claude'a bağlanılamadı (internet bağlantısını kontrol edin).")
    except anthropic.APIStatusError as e:
        raise ClaudeHatasi(_api_hata_metni(e.status_code, e.message))

    if yanit.stop_reason == "refusal":
        raise ClaudeHatasi("Claude bu metni yorumlamayı reddetti. Metni sadeleştirip tekrar deneyin.")
    if yanit.stop_reason == "max_tokens":
        raise ClaudeHatasi("Yanıt yarıda kesildi; kurallar metni çok uzun olabilir.")
    metin_json = "".join(b.text for b in yanit.content if b.type == "text")
    try:
        veri = json.loads(metin_json)
    except json.JSONDecodeError:
        raise ClaudeHatasi("Claude'un yanıtı okunamadı. Tekrar deneyin.")

    sonuc = KuralSonucu(kaynak=f"Claude ({model}, effort {effort})")
    for k in veri.get("kurallar", []):
        ad = kod_ad.get(k.get("kod"))
        if not ad:
            continue
        for tur, anahtar in (("mazeret", "mazeret_gunleri"), ("istenen", "istenen_gunler"),
                             ("istenmeyen", "istenmeyen_gunler")):
            for g in k.get(anahtar, []):
                if isinstance(g, int) and 1 <= g <= n_gun:
                    sonuc.kisi(ad)[tur].add(g)
                else:
                    sonuc.uyarilar.append(f"{ad}: {g}. gün ayın dışında, atlandı.")
    for c in veri.get("ayni_gun_olmasin", []):
        a, b = kod_ad.get(c.get("kod1")), kod_ad.get(c.get("kod2"))
        if a and b:
            sonuc.cift_ekle(a, b)
    for u in veri.get("anlasilamayanlar", []):
        sonuc.uyarilar.append(
            f"Anlaşılamadı: “{maskeyi_kaldir(u.get('metin', ''), kod_ad)}” — "
            f"{maskeyi_kaldir(u.get('neden', ''), kod_ad)}"
        )
    sonuc.kurallar = {a: v for a, v in sonuc.kurallar.items() if any(v.values())}

    u = yanit.usage
    fiyat = FIYATLAR.get(model)
    sonuc.kullanim = {
        "girdi": u.input_tokens,
        "cikti": u.output_tokens,
        "dolar": (u.input_tokens * fiyat[0] + u.output_tokens * fiyat[1]) / 1e6 if fiyat else None,
    }
    return sonuc


# --------------------------------------------------------------------------
# Yerel (çevrimdışı) yorumlama
# --------------------------------------------------------------------------
_ANAHTAR = [
    ("istenmeyen", r"istemez|istemiyor|istenmeyen|istemedi[gğ]i"),
    ("istenen", r"ister|istiyor|istenen|istedi[gğ]i"),
    ("mazeret", r"mazeret\w*|izin\w*|rapor\w*|kongre\w*|yok|gelemez"),
]
_GUN_ADI = {tr_kucuk(a): i for i, a in enumerate(GUN_ADLARI)}
_AYNI_GUN = r"ayn[ıi]\s*g[üu]n"
_OLUMSUZ = (r"olmas[ıi]n|tutmas[ıi]n|tutamaz|yaz[ıi]lmas[ıi]n|gelmesin|olamaz|istemiyor|"
            r"istemez|de[ğg]il|olmayacak|tutmayacak")


def _gun_ifadesi(parca, yil, ay):
    """'3-5 12, hafta sonu, cuma' -> gün kümesi ve anlaşılamayan parçalar."""
    n_gun = gun_sayisi(yil, ay)
    gunler, anlasilamayan = set(), []
    norm = tr_kucuk(parca)
    if re.search(r"hafta\s*sonu|hafta\s*sonlar", norm):
        gunler |= {g for g in range(1, n_gun + 1) if date(yil, ay, g).weekday() >= 5}
        norm = re.sub(r"hafta\s*sonu\w*|hafta\s*sonlar\w*", " ", norm)
    for gun_adi, wd in _GUN_ADI.items():
        if re.search(rf"(?<!\w){gun_adi}\w*", norm):
            gunler |= {g for g in range(1, n_gun + 1) if date(yil, ay, g).weekday() == wd}
            norm = re.sub(rf"(?<!\w){gun_adi}\w*", " ", norm)
    for m in re.finditer(r"(\d+)\s*(?:-|ile|ila)\s*(\d+)|(\d+)", norm):
        if m.group(3):
            bas = son = int(m.group(3))
        else:
            bas, son = int(m.group(1)), int(m.group(2))
        if bas > son or bas < 1 or son > n_gun:
            anlasilamayan.append(m.group(0))
            continue
        gunler.update(range(bas, son + 1))
    return gunler, anlasilamayan


def yerel_yorumla(metin, adlar, yil, ay):
    sonuc = KuralSonucu(kaynak="yerel ayrıştırıcı")
    for satir in metin.splitlines():
        if not satir.strip():
            continue
        bulunan = adlari_bul(satir, adlar)
        if not bulunan:
            sonuc.uyarilar.append(f"Anlaşılamadı: “{satir.strip()}” — tanınan bir kişi adı yok.")
            continue
        norm_satir = tr_kucuk(satir)
        if re.search(_AYNI_GUN, norm_satir):
            farkli = list(dict.fromkeys(b[2] for b in bulunan))
            if len(farkli) >= 2 and re.search(_OLUMSUZ, norm_satir):
                sonuc.cift_ekle(farkli[0], farkli[1])
            else:
                sonuc.uyarilar.append(
                    f"Anlaşılamadı: “{satir.strip()}” — yalnız “A ile B aynı gün nöbet tutmasın” "
                    "tanınır; başka kurallar Ayarlar > Kurallar'dan eklenir.")
            continue
        ad = bulunan[0][2]
        govde = satir[bulunan[0][1]:]
        son_tur = None
        # Cümle parçalarına böl; her parçadaki anahtar sözcük o parçadaki günlere uygulanır.
        # Anahtarı olmayan parça bir öncekinin türünü alır ("istemez 20, hafta sonu").
        for parca in re.split(r"[;,\n]|\.(?!\d)", govde):
            if not parca.strip(" :-"):
                continue
            norm = tr_kucuk(parca)
            konumlar = []
            for tur, desen in _ANAHTAR:
                for m in re.finditer(rf"(?<!\w)(?:{desen})(?!\w)", norm):
                    if not any(b <= m.start() < s for b, s, _ in konumlar):
                        konumlar.append((m.start(), m.end(), tur))
            konumlar.sort()
            if len(konumlar) <= 1:
                tur = konumlar[0][2] if konumlar else son_tur
                bolumler = [(tur, parca)]
            else:  # birden çok anahtar: her biri bir sonrakine kadar geçerli
                bolumler = [
                    (tur, parca[s:(konumlar[i + 1][0] if i + 1 < len(konumlar) else len(parca))])
                    for i, (_b, s, tur) in enumerate(konumlar)
                ]
            for tur, bolum in bolumler:
                gunler, hatali = _gun_ifadesi(bolum, yil, ay)
                if tur is None:
                    if gunler or hatali:
                        sonuc.uyarilar.append(
                            f"Anlaşılamadı: “{satir.strip()}” — mazeret / ister / istemez sözcüğü yok."
                        )
                    continue
                son_tur = tur
                sonuc.kisi(ad)[tur] |= gunler
                for h in hatali:
                    sonuc.uyarilar.append(f"{ad}: '{h}' ayın günleri dışında, atlandı.")
                if not gunler and not hatali:
                    sonuc.uyarilar.append(f"{ad}: “{bolum.strip()}” için gün bulunamadı.")
    sonuc.kurallar = {a: v for a, v in sonuc.kurallar.items() if any(v.values())}
    return sonuc
