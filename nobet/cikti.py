"""Excel çıktıları: aylık çizelge (+ Özet) ve yıllık döküm."""
import os
from datetime import date

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from .takvim import AY_ADLARI, BAYRAM, HAFTA_ICI, HAFTA_SONU, gun_sayisi, gun_turu

YESIL = PatternFill("solid", fgColor="92D050")
KIRMIZI = PatternFill("solid", fgColor="FF0000")
GRI = PatternFill("solid", fgColor="D9D9D9")
_INCE = Side(style="thin", color="000000")
KENAR = Border(left=_INCE, right=_INCE, top=_INCE, bottom=_INCE)
ORTA = Alignment(horizontal="center", vertical="center", wrap_text=True)


def bos_yol(klasor, dosya_adi):
    """Aynı adla dosya varsa _2, _3 ... ekleyerek kullanılmayan bir yol döndürür."""
    kok, uzanti = os.path.splitext(dosya_adi)
    yol = os.path.join(klasor, dosya_adi)
    i = 2
    while os.path.exists(yol):
        yol = os.path.join(klasor, f"{kok}_{i}{uzanti}")
        i += 1
    return yol


def _baslik(ws, satir, sutun, deger):
    c = ws.cell(row=satir, column=sutun, value=deger)
    c.font = Font(bold=True)
    c.fill = YESIL
    c.alignment = ORTA
    c.border = KENAR
    return c


# --------------------------------------------------------------------------
# Aylık çizelge
# --------------------------------------------------------------------------
KAPALI = "—"  # kapalı alan-gün hücresi (Ayarlar > Kurallar > Alan kapalı)


def excel_yaz(cizelge, kisiler, alanlar, yil, ay, hafta_sonu, kirmizi, yol,
              istenmeyen_ihlal=None, kural_raporu=None, denge=None):
    """kural_raporu: {"uygulanan": [...], "karsilanamayan": [...], "notlar": [...]} (Özet'in altına)
    denge: planlama.denge_raporu() çıktısı (birikimli adalet açıksa "Birikimli denge" sayfası)"""
    n_gun = gun_sayisi(yil, ay)
    istenmeyen_ihlal = istenmeyen_ihlal or {}

    wb = Workbook()
    ws = wb.active
    ws.title = f"{ay:02d}-{yil}"

    basliklar = ["TARİH"] + list(alanlar)
    for j, b in enumerate(basliklar, start=1):
        _baslik(ws, 1, j, b)

    for g in range(1, n_gun + 1):
        satir = g + 1
        t = ws.cell(row=satir, column=1, value=date(yil, ay, g))
        t.number_format = "d.mm.yyyy"
        t.font = Font(bold=True)
        t.alignment = Alignment(horizontal="center")
        dolgu = KIRMIZI if g in kirmizi else (YESIL if g in hafta_sonu else None)
        for a in range(len(alanlar)):
            k = cizelge.get((g, a))
            c = ws.cell(row=satir, column=a + 2, value=kisiler[k]["ad"] if k is not None else KAPALI)
            if k is None:
                c.alignment = Alignment(horizontal="center")
        for j in range(1, len(basliklar) + 1):
            c = ws.cell(row=satir, column=j)
            c.border = KENAR
            if dolgu:
                c.fill = dolgu

    ws.column_dimensions["A"].width = 13
    for j in range(2, len(basliklar) + 1):
        ws.column_dimensions[get_column_letter(j)].width = 30
    ws.freeze_panes = "B2"

    # Özet sayfası: adalet kontrolü için
    oz = wb.create_sheet("Özet")
    ozet_baslik = (["Ad", "Toplam", "Hafta sonu / tatil"] + list(alanlar)
                   + ["Nöbet günleri", "İstenmeyen günde nöbet"])
    for j, b in enumerate(ozet_baslik, start=1):
        _baslik(oz, 1, j, b)
    agir = set(hafta_sonu) | set(kirmizi)
    for i, p in enumerate(kisiler, start=2):
        k = i - 2
        benim = sorted((g, a) for (g, a), kk in cizelge.items() if kk == k)
        satir = [
            p["ad"],
            len(benim),
            sum(1 for g, _ in benim if g in agir),
            *[sum(1 for _, a in benim if a == aa) for aa in range(len(alanlar))],
            ", ".join(str(g) for g, _ in benim),
            ", ".join(str(g) for g in istenmeyen_ihlal.get(k, [])),
        ]
        for j, v in enumerate(satir, start=1):
            oz.cell(row=i, column=j, value=v).border = KENAR
    oz.column_dimensions["A"].width = 32
    for j in range(2, len(ozet_baslik) - 1):
        oz.column_dimensions[get_column_letter(j)].width = 22
    oz.column_dimensions[get_column_letter(len(ozet_baslik) - 1)].width = 45
    oz.column_dimensions[get_column_letter(len(ozet_baslik))].width = 24

    if kural_raporu and (kural_raporu.get("uygulanan") or kural_raporu.get("notlar")):
        r = len(kisiler) + 4
        oz.cell(row=r, column=1, value="Uygulanan kurallar").font = Font(bold=True)
        for metin in kural_raporu.get("uygulanan") or ["(yok)"]:
            r += 1
            oz.cell(row=r, column=1, value=metin)
        for metin in kural_raporu.get("notlar") or []:
            r += 1
            oz.cell(row=r, column=1, value=metin)
        r += 2
        oz.cell(row=r, column=1, value="Karşılanamayan 'mümkünse' kurallar").font = Font(bold=True)
        for metin in kural_raporu.get("karsilanamayan") or ["Hepsi karşılandı."]:
            r += 1
            oz.cell(row=r, column=1, value=metin)

    if denge:
        _denge_sayfasi(wb, *denge)
    wb.save(yol)


def _denge_sayfasi(wb, olcut_adlari, satirlar):
    """Birikimli adalet: her ölçüt için aya giriş farkı, bu ay tutulan/beklenen, kalan fark."""
    ws = wb.create_sheet("Birikimli denge")
    _baslik(ws, 1, 1, "Ad")
    ws.merge_cells(start_row=1, start_column=1, end_row=2, end_column=1)
    for i, olcut in enumerate(olcut_adlari):
        bas = 2 + i * 4
        _baslik(ws, 1, bas, olcut[0].upper() + olcut[1:])
        ws.merge_cells(start_row=1, start_column=bas, end_row=1, end_column=bas + 3)
        for j, b in enumerate(("Önceki fark", "Bu ay", "Beklenen", "Kalan fark")):
            _baslik(ws, 2, bas + j, b)
    for r, (ad, hucreler) in enumerate(satirlar, start=3):
        ws.cell(row=r, column=1, value=ad).border = KENAR
        for i, h in enumerate(hucreler):
            for j in range(4):
                deger = "—" if h is None or h[j] is None else round(h[j], 1)
                c = ws.cell(row=r, column=2 + i * 4 + j, value=deger)
                c.border = KENAR
                c.alignment = ORTA
                if j in (0, 3) and deger != "—":
                    c.number_format = '+0.0;-0.0;0.0'
                    c.font = Font(bold=j == 3)
                elif j == 2 and deger != "—":
                    c.number_format = "0.0"
    r = len(satirlar) + 4
    for metin in ("Artı: payından fazla tutmuş, eksi: payından az tutmuş.",
                  "Beklenen: ayın nöbetlerinin müsait gün sayısına göre paylaşımı.",
                  "“—”: geçmişi yok ya da dengelemeye girmiyor (kişiye özel sınır / hariç tutulan ay)."):
        ws.cell(row=r, column=1, value=metin)
        r += 1
    ws.column_dimensions["A"].width = 32
    for j in range(2, 2 + 4 * len(olcut_adlari)):
        ws.column_dimensions[get_column_letter(j)].width = 12
    ws.freeze_panes = "B3"


# --------------------------------------------------------------------------
# Yıllık döküm (geriye dönük tarama)
# --------------------------------------------------------------------------
TUR_BASLIK = [(HAFTA_ICI, "Hafta içi"), (HAFTA_SONU, "Hafta sonu"), (BAYRAM, "Bayram / tatil")]


def yillik_sayimlar(yil, kayitlar):
    """kayitlar: {ay: arşiv kaydı}. Dönüş: ({ad: {ay: {tür: sayı, 'alan': {alan: sayı}}}}, alan adları)"""
    sayim = {}
    alan_adlari = []
    for ay, kayit in sorted(kayitlar.items()):
        kirmizi = set(kayit.get("kirmizi", []))
        for alan in kayit.get("alanlar", []):
            if alan not in alan_adlari:
                alan_adlari.append(alan)
        for atama in kayit["atamalar"]:
            ad, g, alan = atama["kisi"], atama["gun"], atama["alan"]
            hucre = sayim.setdefault(ad, {}).setdefault(
                ay, {HAFTA_ICI: 0, HAFTA_SONU: 0, BAYRAM: 0, "alan": {}}
            )
            hucre[gun_turu(yil, ay, g, kirmizi)] += 1
            hucre["alan"][alan] = hucre["alan"].get(alan, 0) + 1
            if alan not in alan_adlari:
                alan_adlari.append(alan)
    return sayim, alan_adlari


def yillik_excel_yaz(yil, kayitlar, yol):
    sayim, alan_adlari = yillik_sayimlar(yil, kayitlar)
    kisiler = sorted(sayim, key=lambda s: s.casefold())
    aylar = range(1, 13)
    turler = [t for t, _ in TUR_BASLIK]

    wb = Workbook()

    # Sayfa 1: kişi × ay tablosu (her ay için Hİ / HS / B / Top)
    ws = wb.active
    ws.title = f"Yıllık {yil}"
    alt = ["Hafta içi", "Hafta sonu", "Bayram", "Toplam"]
    _baslik(ws, 1, 1, "Ad")
    ws.merge_cells(start_row=1, start_column=1, end_row=2, end_column=1)
    for i, ay in enumerate(list(aylar) + ["YIL"]):
        bas = 2 + i * 4
        etiket = f"{AY_ADLARI[ay - 1]} {yil}" if ay != "YIL" else f"{yil} TOPLAM"
        _baslik(ws, 1, bas, etiket)
        ws.merge_cells(start_row=1, start_column=bas, end_row=1, end_column=bas + 3)
        for j, a in enumerate(alt):
            c = _baslik(ws, 2, bas + j, a)
            c.font = Font(bold=True, size=9)

    for r, ad in enumerate(kisiler, start=3):
        ws.cell(row=r, column=1, value=ad).border = KENAR
        yil_top = {t: 0 for t in turler}
        for i, ay in enumerate(aylar):
            bas = 2 + i * 4
            if ay not in kayitlar:
                for j in range(4):
                    c = ws.cell(row=r, column=bas + j, value="veri yok" if j == 0 else None)
                    c.fill = GRI
                    c.border = KENAR
                    c.alignment = ORTA
                ws.merge_cells(start_row=r, start_column=bas, end_row=r, end_column=bas + 3)
                continue
            h = sayim[ad].get(ay, {})
            degerler = [h.get(t, 0) for t in turler]
            for t, v in zip(turler, degerler):
                yil_top[t] += v
            for j, v in enumerate(degerler + [sum(degerler)]):
                c = ws.cell(row=r, column=bas + j, value=v)
                c.border = KENAR
                c.alignment = ORTA
                if j == 3:
                    c.font = Font(bold=True)
        bas = 2 + 12 * 4
        degerler = [yil_top[t] for t in turler]
        for j, v in enumerate(degerler + [sum(degerler)]):
            c = ws.cell(row=r, column=bas + j, value=v)
            c.border = KENAR
            c.alignment = ORTA
            c.font = Font(bold=True)
    ws.column_dimensions["A"].width = 28
    for j in range(2, 2 + 13 * 4):
        ws.column_dimensions[get_column_letter(j)].width = 9
    ws.freeze_panes = "B3"

    # Sayfa 2: ayrıntı (uzun liste, filtrelenebilir)
    ay_ws = wb.create_sheet("Ayrıntı")
    basliklar = ["Ad", "Ay", "Hafta içi", "Hafta sonu", "Bayram / tatil", "Toplam"] + alan_adlari
    for j, b in enumerate(basliklar, start=1):
        _baslik(ay_ws, 1, j, b)
    r = 2
    for ad in kisiler:
        for ay in aylar:
            if ay not in kayitlar:
                continue
            h = sayim[ad].get(ay)
            if not h:
                continue
            degerler = [h[t] for t in turler]
            satir = ([ad, f"{AY_ADLARI[ay - 1]} {yil}"] + degerler + [sum(degerler)]
                     + [h["alan"].get(al, 0) for al in alan_adlari])
            for j, v in enumerate(satir, start=1):
                ay_ws.cell(row=r, column=j, value=v).border = KENAR
            r += 1
    ay_ws.column_dimensions["A"].width = 28
    ay_ws.column_dimensions["B"].width = 16
    for j in range(3, len(basliklar) + 1):
        ay_ws.column_dimensions[get_column_letter(j)].width = 16
    ay_ws.auto_filter.ref = f"A1:{get_column_letter(len(basliklar))}{max(r - 1, 1)}"
    ay_ws.freeze_panes = "B2"

    # Sayfa 3: yıl toplamı ve alan dağılımı
    top = wb.create_sheet("Yıl Toplamı")
    basliklar = ["Ad", "Hafta içi", "Hafta sonu", "Bayram / tatil", "Toplam"] + alan_adlari
    for j, b in enumerate(basliklar, start=1):
        _baslik(top, 1, j, b)
    for r, ad in enumerate(kisiler, start=2):
        aylik = sayim[ad].values()
        degerler = [sum(h[t] for h in aylik) for t in turler]
        alan_say = [sum(h["alan"].get(al, 0) for h in aylik) for al in alan_adlari]
        for j, v in enumerate([ad] + degerler + [sum(degerler)] + alan_say, start=1):
            top.cell(row=r, column=j, value=v).border = KENAR
    top.column_dimensions["A"].width = 28
    for j in range(2, len(basliklar) + 1):
        top.column_dimensions[get_column_letter(j)].width = 18

    # Sayfa 4: hangi aylar arşivde
    bilgi = wb.create_sheet("Bilgi")
    _baslik(bilgi, 1, 1, "Ay")
    _baslik(bilgi, 1, 2, "Durum")
    for i, ay in enumerate(aylar, start=2):
        bilgi.cell(row=i, column=1, value=f"{AY_ADLARI[ay - 1]} {yil}").border = KENAR
        durum = "arşivde" if ay in kayitlar else "veri yok"
        if ay in kayitlar and kayitlar[ay].get("kaynak"):
            durum += f" ({kayitlar[ay]['kaynak']})"
        bilgi.cell(row=i, column=2, value=durum).border = KENAR
    bilgi.column_dimensions["A"].width = 18
    bilgi.column_dimensions["B"].width = 50
    n = len(aylar) + 3
    bilgi.cell(row=n, column=1, value="Gün türü önceliği: bayram/tatil > hafta sonu > hafta içi.")

    wb.save(yol)
    return len(kisiler)
