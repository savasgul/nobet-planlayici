"""Kalıcı kurallar (Ayarlar > Kurallar): tanımlar, açıklamalar, aylık derleme ve denetim.

Saklanan biçim: ayarlar.json içindeki "kurallar" listesi. Her kural:
    {"id", "tur", "acik": bool, "kesin": bool, ...türe özgü alanlar}
Türe özgü alanlar:
    kisiler        : [kişi_id, kişi_id]   (ayni_gun_olmasin, birlikte)
    kisi           : kişi_id              (kisi_sinir)
    en_az, en_cok  : int | None           (kisi_sinir; en_cok: genel_en_cok, haftalik_en_cok)
    alan           : alan_id              (alan_kapali)
    hafta_gunleri  : [0..6] (0=Pazartesi) (birlikte, alan_kapali)
    tarihler       : ["YYYY-AA-GG", ...]  (birlikte, alan_kapali)
    pencere        : "6" | "12" | "yil"   (birikimli: ne kadar geriye bakılır)
    olcutler       : ["toplam", ...]      (birikimli: birikim.OLCUTLER içinden)
    telafi         : int                  (birikimli: bir ayda en çok fazla/eksik nöbet)
    haric          : [[kişi_id, "YYYY-AA"], ...]  (birikimli: o ay hesaba katılmaz)

Çözücüye giden "derlenmiş" kural, o ayın kişi/alan indeksleriyle çalışır (derle()).
Kesin kurallar çözücüde asla çiğnenmez; "mümkünse" kurallar ihlal başına ceza puanıdır.
Yeni bir tür eklenirken: TANIMLAR, aciklama, derle, cozucu._kurallari_ekle, ihlaller,
on_kontrol_kurallar ve docs/03 birlikte güncellenmeli.
"""
import re
import uuid
from datetime import date, timedelta

from . import birikim
from .takvim import GUN_ADLARI, gun_sayisi, hafta_sonlari

TANIMLAR = {
    "ayni_gun_olmasin": {
        "ad": "İki kişi aynı gün nöbet tutmasın",
        "kesin": True,
        "yardim": "Ör. küçük çocuğu olan eşler. Seçilen iki kişi hiçbir gün birlikte nöbette olmaz.",
    },
    "birlikte": {
        "ad": "İki kişi belirli günlerde birlikte nöbet tutsun",
        "kesin": False,
        "yardim": "Seçilen günlerde iki kişi de nöbette olur (ör. yeni asistan ile kıdemli). "
                  "Diğer günlerde birlikte olmaları gerekmez.",
    },
    "kisi_sinir": {
        "ad": "Kişiye özel aylık en az / en çok nöbet",
        "kesin": True,
        "yardim": "Ör. bölüm başkanı ayda en çok 4, yarı zamanlı çalışan en çok 5 nöbet.",
    },
    "genel_en_cok": {
        "ad": "Herkes için aylık en çok nöbet",
        "kesin": True,
        "yardim": "Hiç kimseye bu sayıdan fazla nöbet yazılmaz.",
    },
    "ardisik_hafta_sonu": {
        "ad": "Üst üste iki hafta sonu nöbet olmasın",
        "kesin": False,
        "yardim": "Bir hafta sonu (Cumartesi/Pazar) nöbet tutan kişiye ertesi hafta sonu nöbet "
                  "yazılmaz. Ay geçişinde önceki ayın arşivine bakılır.",
    },
    "haftalik_en_cok": {
        "ad": "Bir haftada (Pzt–Paz) en çok N nöbet",
        "kesin": False,
        "yardim": "Takvim haftası Pazartesi–Pazar sayılır; ay başındaki yarım haftada önceki "
                  "ayın nöbetleri de sayılır.",
    },
    "izne_cikis": {
        "ad": "İzne çıkış: izinden önceki tatil günleri ve son iş günü nöbetsiz",
        "kesin": True,
        "yardim": "İzin pazartesi başlıyorsa cuma, cumartesi, pazar nöbet yazılmaz (kişi "
                  "perşembe nöbetinin ertesi izne çıkar). İzin çarşamba başlıyorsa salı "
                  "nöbetsiz kalır. İzin günleri Mazeretler alanından alınır. İzinden dönüş "
                  "günü normal nöbete açıktır.",
    },
    "alan_kapali": {
        "ad": "Alan belirli günlerde kapalı",
        "kesin": True,
        "kesinlik_sabit": True,
        "yardim": "Seçilen günlerde bu alana nöbet yazılmaz; Excel'de “—” görünür.",
    },
    "orantili": {
        "ad": "Nöbet sayısı müsait gün sayısıyla orantılı olsun",
        "kesin": False,
        "kesinlik_sabit": True,
        "yardim": "Açıkken, ay içinde çok mazereti/izni olan kişiye daha az nöbet düşer. "
                  "Kapalıyken herkesin nöbet sayısı birbirine eşitlenmeye çalışılır.",
    },
    "birikimli": {
        "ad": "Birikimli adalet: geçmiş ayların farkı dengelensin",
        "kesin": False,
        "kesinlik_sabit": True,
        "yardim": "Önceki aylarda payından az nöbet (ya da hafta sonu / bayram) tutan bu ay biraz "
                  "fazla, çok tutan biraz az alır. Geçmiş, arşivdeki aylardan okunur. Mazeretli "
                  "günler ve kişinin bulunmadığı aylar borç sayılmaz; kişiye özel nöbet sınırı "
                  "olanlar dengelemeye girmez. Nöbet istenmeyen günler geçmiş dengesinden önce gelir. "
                  "Hafta sonu ya da bayram dengeleniyorsa, geçmişte çok tutan da mümkünse en az bir "
                  "hafta sonu/tatil nöbeti alır.",
    },
}
SIRA = list(TANIMLAR)
CIFT_TURLERI = ("ayni_gun_olmasin", "birlikte")
GUNLU_TURLER = ("birlikte", "alan_kapali")


def yeni_kural(tur):
    k = {"id": f"kural_{uuid.uuid4().hex[:8]}", "tur": tur, "acik": True,
         "kesin": TANIMLAR[tur]["kesin"]}
    if tur in CIFT_TURLERI:
        k["kisiler"] = [None, None]
    if tur in GUNLU_TURLER:
        k["hafta_gunleri"] = []
        k["tarihler"] = []
    if tur == "kisi_sinir":
        k.update(kisi=None, en_az=None, en_cok=None)
    if tur == "genel_en_cok":
        k["en_cok"] = 9
    if tur == "haftalik_en_cok":
        k["en_cok"] = 2
    if tur == "alan_kapali":
        k["alan"] = None
    if tur == "birikimli":
        k.update(pencere="6", olcutler=list(birikim.OLCUTLER), telafi=1, haric=[])
    return k


def kesinlik_secilir(tur):
    return not TANIMLAR[tur].get("kesinlik_sabit")


def kural_kisileri(kural):
    """Kuralın başvurduğu kişi kimlikleri."""
    if kural["tur"] in CIFT_TURLERI:
        return [k for k in kural.get("kisiler", []) if k]
    if kural["tur"] == "kisi_sinir" and kural.get("kisi"):
        return [kural["kisi"]]
    return []


# --------------------------------------------------------------------------
# Tarih / gün yardımcıları
# --------------------------------------------------------------------------
def tarihleri_oku(metin):
    """'15.01.2027, 22.01.2027' -> ['2027-01-15', '2027-01-22']; hatalıysa ValueError."""
    sonuc = []
    for parca in re.split(r"[\s,;]+", (metin or "").strip()):
        if not parca:
            continue
        m = re.fullmatch(r"(\d{1,2})[./](\d{1,2})[./](\d{4})", parca)
        if not m:
            raise ValueError(f"'{parca}' tarih olarak anlaşılamadı (GG.AA.YYYY yazın)")
        try:
            t = date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        except ValueError:
            raise ValueError(f"'{parca}' geçerli bir tarih değil")
        if t.isoformat() not in sonuc:
            sonuc.append(t.isoformat())
    return sorted(sonuc)


def tarihleri_yaz(tarihler):
    return ", ".join(date.fromisoformat(t).strftime("%d.%m.%Y") for t in tarihler)


def gun_metni(kural):
    parcalar = []
    if kural.get("hafta_gunleri"):
        parcalar.append("her " + ", ".join(GUN_ADLARI[i] for i in sorted(kural["hafta_gunleri"])))
    if kural.get("tarihler"):
        parcalar.append(tarihleri_yaz(kural["tarihler"]))
    return " ve ".join(parcalar) or "(gün seçilmedi)"


def ay_gunleri(kural, yil, ay):
    """Kuralın seçtiği haftanın günleri/tarihlerden bu aya düşen gün numaraları."""
    n_gun = gun_sayisi(yil, ay)
    hg = set(kural.get("hafta_gunleri") or ())
    gunler = {g for g in range(1, n_gun + 1) if date(yil, ay, g).weekday() in hg}
    for t in kural.get("tarihler") or ():
        d = date.fromisoformat(t)
        if (d.year, d.month) == (yil, ay):
            gunler.add(d.day)
    return gunler


def hafta_anahtari(d):
    """Tarihin bulunduğu takvim haftasının pazartesisi."""
    return d - timedelta(days=d.weekday())


def izne_cikis_gunleri(izin, yil, ay, tatil):
    """Her izin bloğunun öncesindeki tatil/hafta sonu günleri ve ondan önceki son iş günü."""
    izin = set(izin)
    yasak = set()
    for s in sorted(izin):
        if s - 1 in izin or s <= 1:
            continue
        d = s - 1
        while d >= 1 and d in tatil and d not in izin:
            yasak.add(d)
            d -= 1
        if d >= 1 and d not in izin:
            yasak.add(d)
    return yasak


# --------------------------------------------------------------------------
# Açıklama ve tanım denetimi (Ayarlar penceresi için)
# --------------------------------------------------------------------------
def aciklama(kural, kisi_ad, alan_ad, kesinlik=True):
    """Kuralın okunur cümlesi. kisi_ad / alan_ad: {id: ad}."""
    def ad(kid):
        return kisi_ad.get(kid, "(silinmiş kişi)") if kid else "(seçilmedi)"

    t = kural["tur"]
    if t == "ayni_gun_olmasin":
        a, b = (kural.get("kisiler") or [None, None])[:2]
        metin = f"{ad(a)} ile {ad(b)} aynı gün nöbet tutmasın"
    elif t == "birlikte":
        a, b = (kural.get("kisiler") or [None, None])[:2]
        metin = f"{ad(a)} ile {ad(b)} {gun_metni(kural)} birlikte nöbet tutsun"
    elif t == "kisi_sinir":
        sinir = []
        if kural.get("en_az"):
            sinir.append(f"en az {kural['en_az']}")
        if kural.get("en_cok"):
            sinir.append(f"en çok {kural['en_cok']}")
        metin = f"{ad(kural.get('kisi'))}: ayda {' ve '.join(sinir) or '(sınır yok)'} nöbet"
    elif t == "genel_en_cok":
        metin = f"Herkes ayda en çok {kural.get('en_cok')} nöbet"
    elif t == "ardisik_hafta_sonu":
        metin = "Üst üste iki hafta sonu nöbet olmasın"
    elif t == "haftalik_en_cok":
        metin = f"Bir haftada (Pzt–Paz) en çok {kural.get('en_cok')} nöbet"
    elif t == "izne_cikis":
        metin = "İzne çıkış: izinden önceki tatil günleri ve son iş günü nöbet yok"
    elif t == "alan_kapali":
        alan = alan_ad.get(kural.get("alan"), "(silinmiş alan)")
        metin = f"{alan}: {gun_metni(kural)} kapalı (nöbet yazılmaz)"
    elif t == "orantili":
        metin = "Nöbet sayısı müsait gün sayısıyla orantılı"
    elif t == "birikimli":
        pencere = birikim.PENCERELER.get(str(kural.get("pencere")), birikim.PENCERELER["6"])[0]
        olcutler = [birikim.OLCUT_ADLARI[o] for o in birikim.OLCUTLER if o in (kural.get("olcutler") or ())]
        metin = (f"Birikimli adalet ({pencere.split(' (')[0].lower()}; {', '.join(olcutler)}; "
                 f"ayda en çok ±{kural.get('telafi') or 1})")
    else:
        metin = f"Bilinmeyen kural türü: {t}"
    if kesinlik and kesinlik_secilir(t):
        metin += " — " + ("Kesin" if kural.get("kesin") else "Mümkünse")
    return metin


def tanim_hatalari(kural, kisi_idleri, alan_idleri):
    """Kural eksik/yanlış tanımlanmışsa insan diliyle hatalar."""
    hatalar = []
    t = kural["tur"]
    if t in CIFT_TURLERI:
        a, b = (kural.get("kisiler") or [None, None])[:2]
        if not a or not b:
            hatalar.append("İki kişiyi de seçin.")
        elif a == b:
            hatalar.append("İki farklı kişi seçin.")
        elif a not in kisi_idleri or b not in kisi_idleri:
            hatalar.append("Seçilen kişilerden biri listede yok.")
    if t in GUNLU_TURLER and not kural.get("hafta_gunleri") and not kural.get("tarihler"):
        hatalar.append("En az bir haftanın günü ya da tarih seçin.")
    if t == "kisi_sinir":
        if not kural.get("kisi") or kural["kisi"] not in kisi_idleri:
            hatalar.append("Kişiyi seçin.")
        en_az, en_cok = kural.get("en_az"), kural.get("en_cok")
        if not en_az and not en_cok:
            hatalar.append("En az ya da en çok sayısından birini girin.")
        if en_az and en_cok and en_az > en_cok:
            hatalar.append("En az sayısı en çok sayısından büyük olamaz.")
    if t in ("genel_en_cok", "haftalik_en_cok") and not (kural.get("en_cok") or 0) >= 1:
        hatalar.append("Sayı en az 1 olmalı.")
    if t == "birikimli" and not kural.get("olcutler"):
        hatalar.append("Dengelenecek en az bir ölçüt seçin (toplam, hafta sonu, bayram).")
    if t == "alan_kapali" and kural.get("alan") not in alan_idleri:
        hatalar.append("Alanı seçin.")
    return hatalar


# --------------------------------------------------------------------------
# Aylık derleme
# --------------------------------------------------------------------------
def derle(kurallar, kisiler, kisi_ad, alan_idleri, alan_ad, yil, ay, tatil, ciftler=(),
           arsiv_oku=None, kirmizi=()):
    """Kalıcı kuralları + Mazeretler alanındaki 'aynı gün olmasın' çiftlerini o ay için derler.

    kisiler     : çözücü kişi sözlükleri ("id", "ad", "izin" alanları kullanılır)
    kisi_ad     : {kişi_id: ad} (seçili olmayanlar dahil; not yazmak için)
    alan_idleri : alan kimlikleri, çözücüdeki sırayla
    tatil       : hafta sonu + kırmızı günler (izne çıkış kuralı için)
    ciftler     : [(ad, ad), ...] yalnız bu ay geçerli, kesin
    arsiv_oku   : (yıl, ay) -> arşiv kaydı | None (birikimli adalet için)
    kirmizi     : bu ayın kırmızı günleri (birikimli adalet için)
    Dönüş: (derlenmiş kurallar, uygulanamayanlar için notlar)
    """
    idx = {p.get("id"): i for i, p in enumerate(kisiler) if p.get("id")}
    ad_idx = {p["ad"]: i for i, p in enumerate(kisiler)}
    alan_idx = {aid: i for i, aid in enumerate(alan_idleri)}
    derlenmis, notlar = [], []

    for kural in kurallar:
        if not kural.get("acik", True) or kural.get("tur") not in TANIMLAR:
            continue
        t = kural["tur"]
        metin = aciklama(kural, kisi_ad, alan_ad)
        kesin = bool(kural.get("kesin")) if kesinlik_secilir(t) else TANIMLAR[t]["kesin"]
        d = {"tur": t, "kesin": kesin, "metin": metin}

        eksik = [kisi_ad.get(k, "(silinmiş kişi)") for k in kural_kisileri(kural) if k not in idx]
        if eksik:
            notlar.append(f"Bu ay uygulanmadı: “{metin}” — {', '.join(eksik)} nöbete dahil değil.")
            continue
        if t in CIFT_TURLERI:
            d["k"] = tuple(idx[k] for k in kural["kisiler"][:2])
        if t in GUNLU_TURLER:
            d["gunler"] = ay_gunleri(kural, yil, ay)
            if not d["gunler"]:
                continue  # bu aya düşen gün yok
        if t == "kisi_sinir":
            d.update(k=idx[kural["kisi"]], en_az=kural.get("en_az") or 0,
                     en_cok=kural.get("en_cok") or None)
        if t in ("genel_en_cok", "haftalik_en_cok"):
            d["en_cok"] = int(kural["en_cok"])
        if t == "alan_kapali":
            if kural.get("alan") not in alan_idx:
                continue
            d["a"] = alan_idx[kural["alan"]]
        if t == "izne_cikis":
            d["yasak"] = {
                i: g for i, p in enumerate(kisiler)
                if (g := izne_cikis_gunleri(p["izin"], yil, ay, tatil))
            }
            if not d["yasak"]:
                continue
        if t == "birikimli":
            if any(x["tur"] == t for x in derlenmis):
                continue  # aynı kural iki kez eklenmişse ilki geçerli
            ek, ek_notlar = _birikimli_derle(kural, kurallar, kisiler, kisi_ad, yil, ay, arsiv_oku, kirmizi)
            notlar += ek_notlar
            if ek is None:
                continue
            d.update(ek)
        derlenmis.append(d)

    goruldu = set()
    for a, b in ciftler:
        anahtar = frozenset((a, b))
        if a == b or anahtar in goruldu:
            continue
        goruldu.add(anahtar)
        metin = f"{a} ile {b} aynı gün nöbet tutmasın (bu ay, Mazeretler) — Kesin"
        eksik = [x for x in (a, b) if x not in ad_idx]
        if eksik:
            notlar.append(f"Bu ay uygulanmadı: “{metin}” — {', '.join(eksik)} nöbete dahil değil.")
            continue
        derlenmis.append({"tur": "ayni_gun_olmasin", "kesin": True, "metin": metin,
                          "k": (ad_idx[a], ad_idx[b])})
    return derlenmis, notlar


def _birikimli_derle(kural, kurallar, kisiler, kisi_ad, yil, ay, arsiv_oku, kirmizi):
    """Arşivden geçmiş farkları hesaplar. Dönüş: (kurala eklenecek alanlar | None, notlar)"""
    aylar = birikim.onceki_aylar(yil, ay, kural.get("pencere"))
    kayitlar = [k for y, a in aylar if arsiv_oku and (k := arsiv_oku(y, a))]
    if not kayitlar:
        return None, ["Birikimli adalet bu ay uygulanmadı: seçilen dönemde arşivde hiç ay yok."]

    # Kişiye özel sınırı olanın payı zaten farklıdır; dengelemeye girmez
    sinirli = {kisi_ad.get(k["kisi"]) for k in kurallar
               if k.get("tur") == "kisi_sinir" and k.get("acik", True) and k.get("kisi")}
    haric_aylar = {(kisi_ad.get(kid), e) for kid, e in kural.get("haric") or ()}
    farklar = birikim.birikmis_farklar(kayitlar, sinirli, haric_aylar)
    olcutler = [o for o in birikim.OLCUTLER if o in (kural.get("olcutler") or ())]
    telafi = int(kural.get("telafi") or 1)
    fark = {i: farklar[p["ad"]] for i, p in enumerate(kisiler) if p["ad"] in farklar}

    notlar = ["Birikimli adalet için bakılan aylar: "
              + ", ".join(birikim.ay_etiketi(k["yil"], k["ay"]) for k in kayitlar)]
    eski = [birikim.ay_etiketi(k["yil"], k["ay"]) for k in kayitlar if "mazeret_sayilari" not in k]
    if eski:
        notlar.append(f"Mazeret bilgisi olmayan aylar ({', '.join(eski)}): uzun izinli olan varsa "
                      "o ayı kuralın 'Hesaba katılmasın' listesine ekleyin.")
    yok = [p["ad"] for i, p in enumerate(kisiler) if i not in fark and p["ad"] not in sinirli]
    if yok:
        notlar.append("Geçmişi bulunmayan (dengelenmeyen) kişiler: " + ", ".join(yok))
    return {
        "olcutler": olcutler,
        "fark": fark,
        "telafi": {o: {i: birikim.telafi_miktari(f[o], telafi) for i, f in fark.items()}
                   for o in olcutler},
        "haric_adlar": sinirli,
        "haric_aylar": haric_aylar,
        "kirmizi": set(kirmizi),
    }, notlar


def birikimli(derlenmis):
    """Derlenmiş birikimli adalet kuralı ya da None."""
    return next((d for d in derlenmis or () if d["tur"] == "birikimli"), None)


def agir_dengelenir(derlenmis):
    """Birikimli adalet hafta sonunu ya da bayramı dengeliyor mu?"""
    bk = birikimli(derlenmis)
    return bool(bk and set(bk["olcutler"]) & {birikim.HAFTA_SONU, birikim.BAYRAM})


def agir_taban_kisileri(kisiler, derlenmis, yil, ay):
    """Mümkünse en az bir hafta sonu/tatil nöbeti alması beklenen kişiler (indeks kümesi).

    Dışarıda kalanlar: kişiye özel nöbet sınırı olanlar ve ayın bütün hafta sonu/tatil
    günlerinde mazeretli, izne çıkışta ya da nöbet istemeyen kişiler.
    """
    if not agir_dengelenir(derlenmis):
        return set()
    bk = birikimli(derlenmis)
    agir = hafta_sonlari(yil, ay) | bk["kirmizi"]
    ek = ek_yasaklar(derlenmis)
    return {k for k, p in enumerate(kisiler)
            if p["ad"] not in bk["haric_adlar"]
            and agir - set(p["izin"]) - set(p.get("istenmeyen", ())) - ek.get(k, set())}


def aylik_sinirlar(derlenmis, kisi_sayisi, en_cok):
    """Kişi başına (en az, en çok) aylık nöbet: kişiye özel ve genel sınırlardan."""
    sinir = [[0, en_cok] for _ in range(kisi_sayisi)]
    for d in derlenmis or ():
        if d["tur"] == "genel_en_cok":
            for s in sinir:
                s[1] = min(s[1], d["en_cok"])
        elif d["tur"] == "kisi_sinir":
            s = sinir[d["k"]]
            s[0] = max(s[0], d["en_az"])
            if d["en_cok"] is not None:
                s[1] = min(s[1], d["en_cok"])
    return [(min(a, u), u) for a, u in sinir]


def kapali_slotlar(derlenmis):
    return {(g, d["a"]) for d in derlenmis or () if d["tur"] == "alan_kapali" for g in d["gunler"]}


def ek_yasaklar(derlenmis):
    """Kesin izne çıkış kuralından gelen, kişinin hiçbir alanda nöbet tutamayacağı günler."""
    sonuc = {}
    for d in derlenmis or ():
        if d["tur"] == "izne_cikis" and d["kesin"]:
            for k, gunler in d["yasak"].items():
                sonuc.setdefault(k, set()).update(gunler)
    return sonuc


def orantili_mi(derlenmis):
    return any(d["tur"] == "orantili" for d in derlenmis or ())


def _onceki_hafta_sayilari(p):
    """Önceki ayın nöbetlerinin hafta (pazartesi) -> sayı dağılımı."""
    sayim = {}
    for t in p.get("onceki_gunler") or ():
        h = hafta_anahtari(t)
        sayim[h] = sayim.get(h, 0) + 1
    return sayim


def _onceki_hafta_sonlari(p):
    return {hafta_anahtari(t) for t in p.get("onceki_gunler") or () if t.weekday() >= 5}


def hafta_sonu_haftalari(yil, ay):
    """{hafta anahtarı: [o haftanın bu aydaki Cumartesi/Pazar günleri]}"""
    sonuc = {}
    for g in range(1, gun_sayisi(yil, ay) + 1):
        d = date(yil, ay, g)
        if d.weekday() >= 5:
            sonuc.setdefault(hafta_anahtari(d), []).append(g)
    return sonuc


def haftalar(yil, ay):
    """{hafta anahtarı: [o haftanın bu aydaki günleri]}"""
    sonuc = {}
    for g in range(1, gun_sayisi(yil, ay) + 1):
        sonuc.setdefault(hafta_anahtari(date(yil, ay, g)), []).append(g)
    return sonuc


def _liste(gunler):
    return ", ".join(str(g) for g in sorted(gunler))


# --------------------------------------------------------------------------
# Ön kontrol (çözmeden önce yakalanabilen çelişkiler; yalnız kesin kurallar)
# --------------------------------------------------------------------------
def on_kontrol_kurallar(kisiler, derlenmis, yasaklar, acik_alan_sayisi, yil, ay, min_aralik):
    """yasaklar: kişi başına nöbet tutamayacağı günler. acik_alan_sayisi: {gün: açık alan sayısı}"""
    hatalar = []
    n_gun = gun_sayisi(yil, ay)
    ad = [p["ad"] for p in kisiler]
    istenen = [set(p.get("istenen", ())) for p in kisiler]

    def kapasite(k):
        musait = n_gun - len(yasaklar[k])
        return -(-musait // min_aralik) if musait > 0 else 0

    for d in derlenmis or ():
        if not d["kesin"]:
            continue
        t = d["tur"]
        if t == "ayni_gun_olmasin":
            i, j = d["k"]
            ortak = istenen[i] & istenen[j]
            if ortak:
                hatalar.append(f"“{d['metin']}” ama ikisi de {_liste(ortak)}. gün nöbet istiyor.")
        elif t == "birlikte":
            for k in d["k"]:
                sorunlu = d["gunler"] & yasaklar[k]
                if sorunlu:
                    hatalar.append(f"“{d['metin']}” ama {ad[k]} {_liste(sorunlu)}. gün "
                                   "mazeretli/dinlenmede.")
            gunler = sorted(d["gunler"])
            for a, b in zip(gunler, gunler[1:]):
                if b - a < min_aralik:
                    hatalar.append(f"“{d['metin']}”: {a}. ve {b}. günler arasında en az "
                                   f"{min_aralik} gün olmalı.")
            az = [g for g in gunler if acik_alan_sayisi.get(g, 0) < 2]
            if az:
                hatalar.append(f"“{d['metin']}”: {_liste(az)}. gün iki kişiye yetecek açık alan yok.")
        elif t == "kisi_sinir":
            k = d["k"]
            if d["en_az"] and kapasite(k) < d["en_az"]:
                hatalar.append(f"“{d['metin']}” ama {ad[k]} mazeret ve dinlenme kuralıyla bu ay "
                               f"en fazla yaklaşık {kapasite(k)} nöbet tutabilir.")
            if d["en_cok"] is not None and len(istenen[k]) > d["en_cok"]:
                hatalar.append(f"“{d['metin']}” ama {ad[k]} {len(istenen[k])} gün nöbet istiyor.")
        elif t == "genel_en_cok":
            n = d["en_cok"]
            for k in range(len(kisiler)):
                if len(istenen[k]) > n:
                    hatalar.append(f"“{d['metin']}” ama {ad[k]} {len(istenen[k])} gün nöbet istiyor.")
            toplam = sum(acik_alan_sayisi.values())
            kap = sum(min(kapasite(k), n) for k in range(len(kisiler)))
            if kap < toplam:
                hatalar.append(f"“{d['metin']}”: {toplam} vardiya var ama herkes en çok {n} nöbet "
                               f"tutarsa en fazla {kap} vardiya doldurulabilir.")
        elif t == "haftalik_en_cok":
            for k, p in enumerate(kisiler):
                onceki = _onceki_hafta_sayilari(p)
                for h, gunler in haftalar(yil, ay).items():
                    sayi = len(istenen[k] & set(gunler)) + onceki.get(h, 0)
                    if sayi > d["en_cok"]:
                        hatalar.append(f"“{d['metin']}” ama {ad[k]} {h:%d.%m} haftasında "
                                       f"{sayi} nöbet (istenen günler dahil) tutmalı.")
        elif t == "ardisik_hafta_sonu":
            hs = hafta_sonu_haftalari(yil, ay)
            for k, p in enumerate(kisiler):
                dolu = {h for h, gunler in hs.items() if istenen[k] & set(gunler)}
                dolu |= _onceki_hafta_sonlari(p)
                for h in sorted(dolu):
                    if h + timedelta(days=7) in dolu and (h in hs or h + timedelta(days=7) in hs):
                        hatalar.append(f"“{d['metin']}” ama {ad[k]} {h + timedelta(days=5):%d.%m} "
                                       "ve ertesi hafta sonu nöbet istiyor / tutmuş.")
    return hatalar


# --------------------------------------------------------------------------
# Çözüm denetimi (bağımsız; dogrula ve rapor için)
# --------------------------------------------------------------------------
def ihlaller(cizelge, kisiler, derlenmis, yil, ay):
    """Çizelgede çiğnenen kurallar: [(kesin_mi, metin)]"""
    sonuc = []
    gunleri = {k: set() for k in range(len(kisiler))}
    for (g, _a), k in cizelge.items():
        gunleri[k].add(g)
    ad = [p["ad"] for p in kisiler]

    for d in derlenmis or ():
        t, kesin = d["tur"], d["kesin"]

        def ekle(ayrinti):
            sonuc.append((kesin, f"{d['metin']}: {ayrinti}"))

        if t == "ayni_gun_olmasin":
            i, j = d["k"]
            if gunleri[i] & gunleri[j]:
                ekle(f"{_liste(gunleri[i] & gunleri[j])}. gün birlikte nöbette")
        elif t == "birlikte":
            i, j = d["k"]
            eksik = {g for g in d["gunler"] if not (g in gunleri[i] and g in gunleri[j])}
            if eksik:
                ekle(f"{_liste(eksik)}. gün birlikte değil")
        elif t == "kisi_sinir":
            n = len(gunleri[d["k"]])
            if n < d["en_az"] or (d["en_cok"] is not None and n > d["en_cok"]):
                ekle(f"{n} nöbet yazıldı")
        elif t == "genel_en_cok":
            fazla = [f"{ad[k]} ({len(g)})" for k, g in gunleri.items() if len(g) > d["en_cok"]]
            if fazla:
                ekle(", ".join(fazla))
        elif t == "haftalik_en_cok":
            for k, p in enumerate(kisiler):
                onceki = _onceki_hafta_sayilari(p)
                for h, gunler in haftalar(yil, ay).items():
                    sayi = len(gunleri[k] & set(gunler)) + onceki.get(h, 0)
                    if sayi > d["en_cok"]:
                        ekle(f"{ad[k]} {h:%d.%m} haftasında {sayi} nöbet")
        elif t == "ardisik_hafta_sonu":
            hs = hafta_sonu_haftalari(yil, ay)
            for k, p in enumerate(kisiler):
                dolu = {h for h, gunler in hs.items() if gunleri[k] & set(gunler)}
                onceki = _onceki_hafta_sonlari(p)
                for h in sorted(dolu):
                    if h - timedelta(days=7) in dolu | onceki:
                        ekle(f"{ad[k]} {h - timedelta(days=2):%d.%m} ve {h + timedelta(days=5):%d.%m} "
                             "hafta sonlarında")
        elif t == "izne_cikis":
            for k, yasak in d["yasak"].items():
                if gunleri[k] & yasak:
                    ekle(f"{ad[k]} {_liste(gunleri[k] & yasak)}. gün nöbette")
        elif t == "alan_kapali":
            dolu = [g for g in d["gunler"] if (g, d["a"]) in cizelge]
            if dolu:
                ekle(f"{_liste(dolu)}. gün nöbet yazılmış")
        elif t == "birikimli":
            agir = hafta_sonlari(yil, ay) | d["kirmizi"]
            bos = [ad[k] for k in sorted(agir_taban_kisileri(kisiler, derlenmis, yil, ay))
                   if not gunleri[k] & agir]
            if bos:  # her zaman yumuşak: çizelgeyi geçersiz kılmaz
                sonuc.append((False, "Herkese en az bir hafta sonu/tatil nöbeti: "
                                     f"{', '.join(bos)} için yazılamadı"))
    return sonuc
