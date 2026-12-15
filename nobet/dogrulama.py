"""Çözümü modelden bağımsız olarak tekrar kontrol eder."""
from datetime import date

from . import kurallar_kalici as kk


def dogrula(cizelge, kisiler, alanlar, yil, ay, n_gun, min_aralik, sabit=None, kurallar=None):
    """Kesin kuralların çiğnendiği her durumu döndürür (boş liste = çizelge geçerli)."""
    hatalar = []
    gunleri = {k: [] for k in range(len(kisiler))}
    for (g, a), k in cizelge.items():
        p = kisiler[k]
        gunleri[k].append(g)
        if g in p["izin"]:
            hatalar.append(f"{p['ad']} mazeretli/izinli olduğu {g}. günde nöbette")
        if a not in p["alanlar"]:
            hatalar.append(f"{p['ad']} uygun olmadığı alanda ({alanlar[a]})")

    for k, liste in gunleri.items():
        p = kisiler[k]
        liste.sort()
        for onceki, sonraki in zip(liste, liste[1:]):
            if sonraki - onceki < min_aralik:
                hatalar.append(f"{p['ad']}: {onceki}. ve {sonraki}. günler çok yakın")
        # Ay geçişi: önceki ayın son nöbetine göre aralık
        if liste and p.get("onceki") and p["onceki"] < date(yil, ay, 1):
            fark = (date(yil, ay, liste[0]) - p["onceki"]).days
            if fark < min_aralik:
                hatalar.append(
                    f"{p['ad']}: {liste[0]}. gün önceki ayın son nöbetine çok yakın"
                )
        # İstenen günler
        for g in sorted(p.get("istenen", ())):
            if g not in liste:
                hatalar.append(f"{p['ad']}: nöbet istediği {g}. günde nöbeti yok")

    for (g, a), k in (sabit or {}).items():
        if cizelge.get((g, a)) != k:
            hatalar.append(f"Sabit nöbete uyulmadı: {g}. gün {alanlar[a]}")

    kapali = {(g, a) for g, a in kk.kapali_slotlar(kurallar) if 1 <= g <= n_gun and a < len(alanlar)}
    acik_vardiya = {(g, a) for g in range(1, n_gun + 1) for a in range(len(alanlar))} - kapali
    if set(cizelge) != acik_vardiya:
        hatalar.append("Bazı vardiyalar boş kaldı ya da kapalı alana nöbet yazıldı")

    # Kalıcı kurallar (kesin olanlar); izne çıkış yasak günleri de burada denetlenir
    hatalar += [metin for kesin, metin in kk.ihlaller(cizelge, kisiler, kurallar, yil, ay) if kesin]
    return hatalar
