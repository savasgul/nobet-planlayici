"""Gün türleri: hafta sonu, resmi tatil, dini bayram, kırmızı (özel) gün."""
import calendar
from datetime import date, timedelta

# Sabit tarihli resmi tatiller (ay, gün). Dini bayramlar her yıl değiştiği için
# elle (özel gün olarak) verilir.
SABIT_TATILLER = {(1, 1), (4, 23), (5, 1), (5, 19), (7, 15), (8, 30), (10, 29)}
SABIT_TATIL_ADLARI = {
    (1, 1): "Yılbaşı", (4, 23): "Ulusal Egemenlik ve Çocuk Bayramı",
    (5, 1): "Emek ve Dayanışma Günü", (5, 19): "Atatürk'ü Anma, Gençlik ve Spor Bayramı",
    (7, 15): "Demokrasi ve Millî Birlik Günü", (8, 30): "Zafer Bayramı",
    (10, 29): "Cumhuriyet Bayramı",
}

# Dini bayramların 1. günü — Diyanet İşleri Başkanlığı "Dinî Günler" listeleri
# (vakithesaplama.diyanet.gov.tr, 15.12.2026'da doğrulandı). Arife = 1. günden önceki gün.
# Ramazan Bayramı 3, Kurban Bayramı 4 gün. Listede olmayan yıllar elle işaretlenir.
DINI_BAYRAM_BASLANGIC = {
    2026: {"Ramazan Bayramı": date(2026, 3, 20), "Kurban Bayramı": date(2026, 5, 27)},
    2027: {"Ramazan Bayramı": date(2027, 3, 9), "Kurban Bayramı": date(2027, 5, 16)},
    2028: {"Ramazan Bayramı": date(2028, 2, 26), "Kurban Bayramı": date(2028, 5, 5)},
    2029: {"Ramazan Bayramı": date(2029, 2, 14), "Kurban Bayramı": date(2029, 4, 24)},
    2030: {"Ramazan Bayramı": date(2030, 2, 4), "Kurban Bayramı": date(2030, 4, 13)},
}
BAYRAM_GUN_SAYISI = {"Ramazan Bayramı": 3, "Kurban Bayramı": 4}


def dini_bayramlar(yil):
    """{tarih: ad} — arife (yarım gün) dahil. Bilinmeyen yıl için boş."""
    sonuc = {}
    for ad, ilk in DINI_BAYRAM_BASLANGIC.get(yil, {}).items():
        sonuc[ilk - timedelta(days=1)] = f"{ad} arifesi (yarım gün)"
        for i in range(BAYRAM_GUN_SAYISI[ad]):
            sonuc[ilk + timedelta(days=i)] = f"{ad} {i + 1}. gün"
    return sonuc


def dini_bayram_bilinir_mi(yil):
    return yil in DINI_BAYRAM_BASLANGIC

AY_ADLARI = [
    "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
    "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık",
]
GUN_ADLARI = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]

# Yıllık çizelgedeki gün türleri (bir gün yalnız birinde sayılır)
HAFTA_ICI, HAFTA_SONU, BAYRAM = "hafta_ici", "hafta_sonu", "bayram"


def gun_sayisi(yil, ay):
    return calendar.monthrange(yil, ay)[1]


def hafta_sonlari(yil, ay):
    return {g for g in range(1, gun_sayisi(yil, ay) + 1) if date(yil, ay, g).weekday() >= 5}


def tatil_adi(yil, ay, gun):
    """Resmi tatil / dini bayram (arife dahil) ise adı, değilse None.
    Aynı güne iki tatil düşerse ikisi birlikte yazılır (ör. 19 Mayıs 2027)."""
    adlar = [a for a in (SABIT_TATIL_ADLARI.get((ay, gun)), dini_bayramlar(yil).get(date(yil, ay, gun))) if a]
    return " + ".join(adlar) or None


def resmi_tatiller(yil, ay):
    """Otomatik kırmızı günler: sabit resmi tatiller + dini bayramlar (arife dahil)."""
    return {g for g in range(1, gun_sayisi(yil, ay) + 1) if tatil_adi(yil, ay, g)}


def gun_turu(yil, ay, gun, kirmizi):
    """Öncelik: bayram/tatil > hafta sonu > hafta içi."""
    if gun in kirmizi:
        return BAYRAM
    if date(yil, ay, gun).weekday() >= 5:
        return HAFTA_SONU
    return HAFTA_ICI
