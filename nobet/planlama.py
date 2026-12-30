"""Arayüzle çekirdek arasındaki akış: girdileri hazırla -> ön kontrol -> çöz -> doğrula -> Excel + arşiv."""
import os
from dataclasses import dataclass, field

from . import birikim
from . import kurallar_kalici as kk
from .cikti import bos_yol, excel_yaz
from .cozucu import coz, istenmeyen_ihlalleri, on_kontrol
from .dogrulama import dogrula
from .takvim import gun_sayisi, hafta_sonlari


@dataclass
class PlanSonucu:
    basarili: bool
    mesajlar: list = field(default_factory=list)
    yol: str | None = None
    durum: str = ""
    ozet: str = ""


def cozucu_girdisi(depo, yil, ay, secili_idler, kural_sonucu=None):
    """Seçili kişileri çözücünün beklediği sözlüklere çevirir. Dönüş: (kisiler, alan_adlari, uyarılar)"""
    alan_idx = {a["id"]: i for i, a in enumerate(depo.alanlar)}
    kurallar = kural_sonucu.kurallar if kural_sonucu else {}
    kisiler, uyarilar = [], []
    secili_adlar = set()
    for k in depo.kisiler:
        if k["id"] not in secili_idler:
            continue
        secili_adlar.add(k["ad"])
        kural = kurallar.get(k["ad"], {})
        kisiler.append({
            "id": k["id"],
            "ad": k["ad"],
            "izin": set(kural.get("mazeret", ())),
            "alanlar": {alan_idx[a] for a in k["alanlar"] if a in alan_idx},
            "onceki": depo.onceki_nobet(k, yil, ay),
            "istenen": set(kural.get("istenen", ())),
            "istenmeyen": set(kural.get("istenmeyen", ())),
            "onceki_gunler": depo.onceki_ay_nobetleri(k, yil, ay),
        })
    for ad in kurallar:
        if ad not in secili_adlar:
            uyarilar.append(f"{ad} için mazeret/istek yazılmış ama bu ay nöbete dahil edilmemiş (yok sayıldı).")
    return kisiler, depo.alan_adlari(), uyarilar


def kurallari_derle(depo, yil, ay, kisiler, kirmizi, kural_sonucu=None):
    """Ayarlar > Kurallar + Mazeretler alanındaki 'aynı gün olmasın' çiftleri. Dönüş: (derlenmiş, notlar)"""
    return kk.derle(
        depo.kurallar, kisiler,
        {k["id"]: k["ad"] for k in depo.kisiler},
        [a["id"] for a in depo.alanlar],
        {a["id"]: a["ad"] for a in depo.alanlar},
        yil, ay, hafta_sonlari(yil, ay) | set(kirmizi),
        kural_sonucu.ciftler if kural_sonucu else (),
        arsiv_oku=depo.arsiv_oku, kirmizi=kirmizi,
    )


def denge_raporu(kural, kayit, kisiler):
    """Birikimli adalet tablosu: kişi başına ölçütlerin aya giriş farkı, bu ay ve kalan fark.

    Dönüş: (ölçüt adları, [(ad, [(giriş | None, tutulan, beklenen, kalan) | None, ...])])
    """
    haric = set(kural["haric_adlar"]) | {a for a, e in kural["haric_aylar"]
                                         if e == f"{kayit['yil']}-{kayit['ay']:02d}"}
    bu_ay = birikim.ay_farklari(kayit, haric)
    satirlar = []
    for i, p in enumerate(kisiler):
        hucreler = []
        for o in kural["olcutler"]:
            if p["ad"] not in bu_ay:
                hucreler.append(None)
                continue
            giris = kural["fark"][i][o] if i in kural["fark"] else None
            tutulan, beklenen = bu_ay[p["ad"]][o]
            hucreler.append((giris, tutulan, beklenen, (giris or 0) + tutulan - beklenen))
        satirlar.append((p["ad"], hucreler))
    return [birikim.OLCUT_ADLARI[o] for o in kural["olcutler"]], satirlar


def plan_olustur(depo, yil, ay, kisiler, alanlar, kirmizi, cikti_klasoru,
                 seed=1, cozucu_kaydet=None, dosya_adi=None, kural_sonucu=None):
    """kural_sonucu: onaylanan Mazeretler (bu aya özel 'aynı gün olmasın' çiftleri için)."""
    n_gun = gun_sayisi(yil, ay)
    A = len(alanlar)
    min_aralik = int(depo.ayarlar["min_aralik"])
    sure = int(depo.ayarlar["sure"])

    if not kisiler:
        return PlanSonucu(False, ["Nöbete dahil edilecek kimse seçilmedi."])
    if not A:
        return PlanSonucu(False, ["Hiç nöbet alanı tanımlı değil (Ayarlar > Alanlar)."])

    kirmizi = set(kirmizi)
    kurallar, notlar = kurallari_derle(depo, yil, ay, kisiler, kirmizi, kural_sonucu)

    sorunlar = on_kontrol(kisiler, A, yil, ay, min_aralik, kurallar=kurallar)
    if sorunlar:
        return PlanSonucu(False, notlar + ["Çözüm mümkün değil, önce şunlar düzeltilmeli:"] + sorunlar)

    hafta_sonu = hafta_sonlari(yil, ay)
    cizelge, durum = coz(kisiler, A, yil, ay, hafta_sonu | kirmizi, min_aralik, sure, seed,
                         cozucu_kaydet=cozucu_kaydet, kurallar=kurallar)
    if cizelge is None:
        if durum == "UNKNOWN":
            neden = (f"{sure} saniyede çözüm bulunamadı ya da işlem iptal edildi. "
                     "Ayarlar'dan çözücü süresini artırıp tekrar deneyin.")
        else:
            neden = ("Kurallar birlikte sağlanamıyor. Olası nedenler: çok fazla mazeret, kişi sayısı "
                     "yetersiz, alan kısıtları çok dar, nöbet istenen günler birbirini kilitliyor, "
                     "en az aralık çok yüksek ya da Ayarlar > Kurallar'daki kesin kurallar çok sıkı "
                     "(birini 'Mümkünse' yapmayı ya da geçici kapatmayı deneyin).")
        return PlanSonucu(False, notlar + [f"Çözüm bulunamadı ({durum}).", neden], durum=durum)

    hatalar = dogrula(cizelge, kisiler, alanlar, yil, ay, n_gun, min_aralik, kurallar=kurallar)
    if hatalar:
        return PlanSonucu(False, ["DOĞRULAMA HATASI (çizelge kaydedilmedi):"] + hatalar, durum=durum)

    ihlaller = istenmeyen_ihlalleri(cizelge, kisiler)
    karsilanamayan = [metin for kesin, metin in kk.ihlaller(cizelge, kisiler, kurallar, yil, ay)
                      if not kesin]
    kayit = {
        "yil": yil,
        "ay": ay,
        "alanlar": list(alanlar),
        "kirmizi": sorted(kirmizi),
        "atamalar": [
            {"gun": g, "alan": alanlar[a], "kisi": kisiler[k]["ad"]}
            for (g, a), k in sorted(cizelge.items())
        ],
        # Yalnız gün sayısı (neden yok): sonraki aylarda izinli gün borç sayılmasın diye
        "mazeret_sayilari": {p["ad"]: birikim.tur_sayilari(p["izin"], yil, ay, kirmizi)
                             for p in kisiler},
        "kaynak": "uygulama",
    }
    bk = kk.birikimli(kurallar)
    yol = bos_yol(cikti_klasoru, dosya_adi or f"nobet_{yil}_{ay:02d}.xlsx")
    excel_yaz(cizelge, kisiler, alanlar, yil, ay, hafta_sonu, kirmizi, yol, ihlaller,
              kural_raporu={"uygulanan": [d["metin"] for d in kurallar],
                            "karsilanamayan": karsilanamayan, "notlar": notlar},
              denge=denge_raporu(bk, kayit, kisiler) if bk else None)
    depo.arsiv_kaydet({**kayit, "excel": os.path.basename(yol)})

    toplamlar = [sum(1 for kk in cizelge.values() if kk == k) for k in range(len(kisiler))]
    mesajlar = notlar + [
        f"{len(kisiler)} kişi, {n_gun} gün, {A} alan → {len(cizelge)} vardiya",
        f"Çözüm: {durum} | kişi başı nöbet: en az {min(toplamlar)}, en çok {max(toplamlar)}",
    ]
    if kurallar:
        mesajlar.append(f"Uygulanan kurallar ({len(kurallar)}): "
                        + "; ".join(d["metin"] for d in kurallar))
    if karsilanamayan:
        mesajlar.append("Karşılanamayan 'mümkünse' kurallar:")
        mesajlar += [f"  {m}" for m in karsilanamayan]
    if ihlaller:
        mesajlar.append("Karşılanamayan 'istenmeyen gün' istekleri:")
        mesajlar += [f"  {kisiler[k]['ad']}: {', '.join(map(str, g))}" for k, g in ihlaller.items()]
    else:
        mesajlar.append("İstenmeyen gün isteklerinin hepsi karşılandı.")
    return PlanSonucu(True, mesajlar, yol=yol, durum=durum, ozet=mesajlar[len(notlar) + 1])
