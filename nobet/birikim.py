"""Birikimli adalet (K10): geçmiş ayların nöbet farkı ve bu ayın kişi başı hedefleri.

Yalnız sayım ve aritmetik; çözücüyü bilmez. Bir kişinin farkı = tuttuğu − tutması beklenen
nöbet sayısı (artı: fazla tutmuş, eksi: eksik tutmuş). Beklenen, o ayın nöbetlerinin
kişilerin müsait gün sayısıyla orantılı paylaşımıdır; izinli gün "borç" yazmaz.
"""
from datetime import date

from .cikti import yillik_sayimlar
from .takvim import BAYRAM, HAFTA_ICI, HAFTA_SONU, gun_sayisi, gun_turu

TOPLAM = "toplam"
OLCUTLER = (TOPLAM, HAFTA_SONU, BAYRAM)
OLCUT_ADLARI = {TOPLAM: "toplam", HAFTA_SONU: "hafta sonu", BAYRAM: "bayram/tatil"}

# Geriye bakış seçenekleri: anahtar -> (etiket, ay sayısı | None = bu takvim yılı)
PENCERELER = {
    "6": ("Son 6 ay", 6),
    "12": ("Son 12 ay", 12),
    "yil": ("Bu takvim yılı (her Ocak sıfırlanır)", None),
}


def onceki_aylar(yil, ay, pencere):
    """Planlanan aydan önceki, pencereye giren (yıl, ay) listesi, eskiden yeniye."""
    n = PENCERELER.get(str(pencere), PENCERELER["6"])[1]
    if n is None:
        n = ay - 1
    sira = yil * 12 + ay - 1
    return [((sira - i) // 12, (sira - i) % 12 + 1) for i in range(n, 0, -1)]


def tur_sayilari(gunler, yil, ay, kirmizi):
    """Gün kümesinin türlere göre sayısı: {hafta_ici, hafta_sonu, bayram}."""
    sonuc = {HAFTA_ICI: 0, HAFTA_SONU: 0, BAYRAM: 0}
    for g in gunler:
        if 1 <= g <= gun_sayisi(yil, ay):
            sonuc[gun_turu(yil, ay, g, kirmizi)] += 1
    return sonuc


def _olcute_cevir(turler):
    return {TOPLAM: sum(turler.get(t, 0) for t in (HAFTA_ICI, HAFTA_SONU, BAYRAM)),
            HAFTA_SONU: turler.get(HAFTA_SONU, 0), BAYRAM: turler.get(BAYRAM, 0)}


def ay_farklari(kayit, haric_adlar=()):
    """Bir arşiv ayında {ad: {ölçüt: (tutulan, beklenen)}}.

    O ay bulunanlar: nöbeti olanlar ve (yeni kayıtlarda) nöbete dahil edilip hiç nöbet
    almayanlar. haric_adlar hesaba hiç katılmaz; nöbetleri de paylaşılacak toplamdan çıkar.
    """
    yil, ay = kayit["yil"], kayit["ay"]
    kirmizi = set(kayit.get("kirmizi", []))
    mazeret = kayit.get("mazeret_sayilari") or {}
    sayim, _ = yillik_sayimlar(yil, {ay: kayit})
    adlar = [a for a in dict.fromkeys(list(sayim) + list(mazeret)) if a not in haric_adlar]

    ay_gunleri = _olcute_cevir(tur_sayilari(range(1, gun_sayisi(yil, ay) + 1), yil, ay, kirmizi))
    tutulan = {a: _olcute_cevir(sayim.get(a, {}).get(ay, {})) for a in adlar}
    musait = {}
    for a in adlar:
        m = _olcute_cevir(mazeret.get(a, {}))
        musait[a] = {o: max(0, ay_gunleri[o] - m[o]) for o in OLCUTLER}

    sonuc = {a: {} for a in adlar}
    for o in OLCUTLER:
        toplam = sum(t[o] for t in tutulan.values())
        payda = sum(m[o] for m in musait.values())
        for a in adlar:
            beklenen = toplam * musait[a][o] / payda if payda else 0.0
            sonuc[a][o] = (tutulan[a][o], beklenen)
    return sonuc


def birikmis_farklar(kayitlar, haric_adlar=(), haric_aylar=()):
    """Kayıtların toplam farkı: {ad: {ölçüt: fark}}.

    haric_adlar: hiçbir ayda sayılmayanlar. haric_aylar: {(ad, "YYYY-AA")} o ay sayılmayanlar.
    """
    farklar = {}
    for kayit in kayitlar:
        etiket = f"{kayit['yil']}-{kayit['ay']:02d}"
        haric = set(haric_adlar) | {a for a, e in haric_aylar if e == etiket}
        for ad, olcut in ay_farklari(kayit, haric).items():
            f = farklar.setdefault(ad, {o: 0.0 for o in OLCUTLER})
            for o, (tutulan, beklenen) in olcut.items():
                f[o] += tutulan - beklenen
    return farklar


def paylastir(toplam, istek, alt, ust):
    """istek + ortak kaydırma değerlerini [alt, ust] içinde tutup toplamı 'toplam'a eşitler."""
    if not istek:
        return []

    def deger(kaydirma):
        return [min(max(i + kaydirma, a), u) for i, a, u in zip(istek, alt, ust)]

    sinir = abs(toplam) + max(abs(i) for i in istek) + max(ust) + 1
    bas, son = -sinir, sinir
    for _ in range(60):
        orta = (bas + son) / 2
        if sum(deger(orta)) < toplam:
            bas = orta
        else:
            son = orta
    return deger(son)


def telafi_miktari(fark, en_cok):
    """Bu ay hedefe eklenecek miktar: eksik tutana artı, fazla tutana eksi; en çok ±en_cok."""
    return max(-en_cok, min(en_cok, -fark))


def hedefler(vardiya, kisi_payi, sinirlar, telafi):
    """Bu ayın kişi başı hedefleri: {ölçüt: [hedef]}.

    vardiya   : {ölçüt: bu aydaki açık vardiya sayısı}
    kisi_payi : kişi başına göreli pay (eşit adalette 1, orantılıda müsait gün)
    sinirlar  : kişi başına (en az, en çok) aylık nöbet
    telafi    : {ölçüt: {kişi_idx: miktar}}
    """
    N = len(kisi_payi)
    alt, ust = [a for a, _ in sinirlar], [u for _, u in sinirlar]
    toplam_pay = sum(kisi_payi) or 1
    esit = [vardiya[TOPLAM] * p / toplam_pay for p in kisi_payi]
    taban = paylastir(vardiya[TOPLAM], esit, alt, ust)
    sonuc = {}
    for o in OLCUTLER:
        ek = telafi.get(o, {})
        if o == TOPLAM:
            istek, a, u = taban, alt, ust
        else:  # hafta sonu/bayram payı, kişinin toplam nöbet payıyla orantılı
            istek = [vardiya[o] * t / (sum(taban) or 1) for t in taban]
            a, u = [0] * N, ust
        sonuc[o] = paylastir(vardiya[o], [i + ek.get(k, 0) for k, i in enumerate(istek)], a, u)
    return sonuc


def ay_etiketi(yil, ay):
    return date(yil, ay, 1).strftime("%m.%Y")
