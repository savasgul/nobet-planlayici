"""Gün türleri: hafta sonu, resmi tatil, kırmızı (özel) gün."""
import calendar
from datetime import date

# Sabit tarihli resmi tatiller (ay, gün). Dini bayramlar her yıl değiştiği için
# elle (özel gün olarak) verilir.
SABIT_TATILLER = {(1, 1), (4, 23), (5, 1), (5, 19), (7, 15), (8, 30), (10, 29)}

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


def resmi_tatiller(yil, ay):
    return {g for g in range(1, gun_sayisi(yil, ay) + 1) if (ay, g) in SABIT_TATILLER}


def gun_turu(yil, ay, gun, kirmizi):
    """Öncelik: bayram/tatil > hafta sonu > hafta içi."""
    if gun in kirmizi:
        return BAYRAM
    if date(yil, ay, gun).weekday() >= 5:
        return HAFTA_SONU
    return HAFTA_ICI
