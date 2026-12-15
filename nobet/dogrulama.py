"""Çözümü modelden bağımsız olarak tekrar kontrol eder."""
from datetime import date


def dogrula(cizelge, kisiler, alanlar, yil, ay, n_gun, min_aralik, sabit=None):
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

    if len(cizelge) != n_gun * len(alanlar):
        hatalar.append("Bazı vardiyalar boş kaldı")
    return hatalar
