"""Girdi okuma: personel/sabit CSV'leri ve daha önce üretilmiş aylık Excel'ler."""
import csv
import re
from datetime import date, datetime

from openpyxl import load_workbook


def sayilari_ayikla(metin):
    """'3 4 10-12' -> {3, 4, 10, 11, 12}"""
    sonuc = set()
    for parca in re.split(r"[\s/,]+", (metin or "").strip()):
        if not parca:
            continue
        if "-" in parca:
            bas, son = parca.split("-", 1)
            sonuc.update(range(int(bas), int(son) + 1))
        else:
            sonuc.add(int(parca))
    return sonuc


def tarih_oku(metin):
    metin = (metin or "").strip()
    if not metin:
        return None
    for bicim in ("%d.%m.%Y", "%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(metin, bicim).date()
        except ValueError:
            pass
    raise ValueError(f"Tarih anlaşılamadı: {metin!r} (GG.AA.YYYY biçiminde yazın)")


def _csv_satirlari(yol):
    with open(yol, encoding="utf-8-sig", newline="") as f:
        ilk = f.readline()
        f.seek(0)
        ayirac = ";" if ilk.count(";") >= ilk.count(",") else ","
        yield from csv.DictReader(f, delimiter=ayirac)


def personel_csv_oku(yol):
    """Ham satırlar: [{'ad', 'izin_gunleri', 'alanlar' (1'den), 'onceki'}]"""
    sonuc = []
    for satir in _csv_satirlari(yol):
        ad = (satir.get("ad") or "").strip()
        if not ad:
            continue
        sonuc.append({
            "ad": ad,
            "izin_gunleri": sayilari_ayikla(satir.get("izin_gunleri")),
            "alanlar": sayilari_ayikla(satir.get("alanlar")),
            "onceki": tarih_oku(satir.get("onceki_nobet")),
        })
    return sonuc


def personel_oku(yol, n_gun, alan_sayisi):
    """CLI için: çözücüye hazır kişi sözlükleri."""
    kisiler = []
    for s in personel_csv_oku(yol):
        izin = {g for g in s["izin_gunleri"] if 1 <= g <= n_gun}
        alan_no = s["alanlar"]
        if alan_no and not alan_no <= set(range(1, alan_sayisi + 1)):
            raise ValueError(f"{s['ad']}: alan numaraları 1-{alan_sayisi} arasında olmalı")
        alanlar = {a - 1 for a in alan_no} if alan_no else set(range(alan_sayisi))
        kisiler.append({"ad": s["ad"], "izin": izin, "alanlar": alanlar, "onceki": s["onceki"],
                        "istenen": set(), "istenmeyen": set()})
    if not kisiler:
        raise ValueError("Personel dosyasında kimse bulunamadı.")
    return kisiler


def sabit_oku(yol, kisiler, yil, ay, alan_sayisi):
    """CSV: tarih;alan;ad  ->  {(gün, alan_idx): kişi_idx}"""
    isim_idx = {p["ad"]: k for k, p in enumerate(kisiler)}
    sabit = {}
    for satir in _csv_satirlari(yol):
        t = tarih_oku(satir.get("tarih"))
        if t is None:
            continue
        if (t.year, t.month) != (yil, ay):
            raise ValueError(f"Sabit nöbet bu aya ait değil: {t}")
        ad = (satir.get("ad") or "").strip()
        if ad not in isim_idx:
            raise ValueError(f"Sabit nöbette tanımsız kişi: {ad!r}")
        alan = int(satir["alan"])
        if not 1 <= alan <= alan_sayisi:
            raise ValueError(f"Sabit nöbette alan numarası 1-{alan_sayisi} arasında olmalı: {alan}")
        sabit[(t.day, alan - 1)] = isim_idx[ad]
    return sabit


# --------------------------------------------------------------------------
# Daha önce üretilmiş aylık Excel'i arşive almak için okuma
# --------------------------------------------------------------------------
def _kirmizi_mi(hucre):
    renk = hucre.fill.fgColor.rgb if hucre.fill and hucre.fill.fgColor else None
    return isinstance(renk, str) and renk.upper().endswith("FF0000")


def aylik_excel_oku(yol):
    """İlk sayfası 'TARİH | alan1 | alan2 ...' düzeninde olan Excel'i arşiv kaydına çevirir."""
    wb = load_workbook(yol)
    ws = wb.worksheets[0]
    baslik = [c.value for c in ws[1]]
    if not baslik or str(baslik[0]).strip().upper() not in ("TARİH", "TARIH"):
        raise ValueError("İlk sayfanın A1 hücresi 'TARİH' değil; bu dosya aylık çizelge gibi görünmüyor.")
    alanlar = [str(b).strip() for b in baslik[1:] if b not in (None, "")]

    atamalar, kirmizi = [], []
    yil = ay = None
    for satir in ws.iter_rows(min_row=2):
        t = satir[0].value
        if t is None:
            continue
        if isinstance(t, datetime):
            t = t.date()
        if not isinstance(t, date):
            t = tarih_oku(str(t))
        if yil is None:
            yil, ay = t.year, t.month
        elif (t.year, t.month) != (yil, ay):
            raise ValueError(f"Dosyada birden fazla aya ait tarih var: {t:%d.%m.%Y}")
        if _kirmizi_mi(satir[0]):
            kirmizi.append(t.day)
        for a, alan in enumerate(alanlar):
            ad = satir[a + 1].value if a + 1 < len(satir) else None
            if ad is not None and str(ad).strip() not in ("", "—", "–", "-"):  # "—" = alan kapalı
                atamalar.append({"gun": t.day, "alan": alan, "kisi": str(ad).strip()})
    if yil is None:
        raise ValueError("Dosyada tarih satırı bulunamadı.")
    # Boş hücreler atlanır; yıllık sayımda yalnız dolu hücreler sayılır.
    return {"yil": yil, "ay": ay, "alanlar": alanlar, "kirmizi": sorted(kirmizi),
            "atamalar": atamalar}
