"""Arayüzle çekirdek arasındaki akış: girdileri hazırla -> ön kontrol -> çöz -> doğrula -> Excel + arşiv."""
import os
from dataclasses import dataclass, field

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
            "ad": k["ad"],
            "izin": set(kural.get("mazeret", ())),
            "alanlar": {alan_idx[a] for a in k["alanlar"] if a in alan_idx},
            "onceki": depo.onceki_nobet(k, yil, ay),
            "istenen": set(kural.get("istenen", ())),
            "istenmeyen": set(kural.get("istenmeyen", ())),
        })
    for ad in kurallar:
        if ad not in secili_adlar:
            uyarilar.append(f"{ad} için kural yazılmış ama bu ay nöbete dahil edilmemiş (yok sayıldı).")
    return kisiler, depo.alan_adlari(), uyarilar


def plan_olustur(depo, yil, ay, kisiler, alanlar, kirmizi, cikti_klasoru,
                 seed=1, cozucu_kaydet=None, dosya_adi=None):
    n_gun = gun_sayisi(yil, ay)
    A = len(alanlar)
    min_aralik = int(depo.ayarlar["min_aralik"])
    sure = int(depo.ayarlar["sure"])

    if not kisiler:
        return PlanSonucu(False, ["Nöbete dahil edilecek kimse seçilmedi."])
    if not A:
        return PlanSonucu(False, ["Hiç nöbet alanı tanımlı değil (Ayarlar > Alanlar)."])

    sorunlar = on_kontrol(kisiler, A, yil, ay, min_aralik)
    if sorunlar:
        return PlanSonucu(False, ["Çözüm mümkün değil, önce şunlar düzeltilmeli:"] + sorunlar)

    hafta_sonu = hafta_sonlari(yil, ay)
    kirmizi = set(kirmizi)
    cizelge, durum = coz(kisiler, A, yil, ay, hafta_sonu | kirmizi, min_aralik, sure, seed,
                         cozucu_kaydet=cozucu_kaydet)
    if cizelge is None:
        if durum == "UNKNOWN":
            neden = (f"{sure} saniyede çözüm bulunamadı ya da işlem iptal edildi. "
                     "Ayarlar'dan çözücü süresini artırıp tekrar deneyin.")
        else:
            neden = ("Kurallar birlikte sağlanamıyor. Olası nedenler: çok fazla mazeret, kişi sayısı "
                     "yetersiz, alan kısıtları çok dar, nöbet istenen günler birbirini kilitliyor "
                     "ya da en az aralık çok yüksek.")
        return PlanSonucu(False, [f"Çözüm bulunamadı ({durum}).", neden], durum=durum)

    hatalar = dogrula(cizelge, kisiler, alanlar, yil, ay, n_gun, min_aralik)
    if hatalar:
        return PlanSonucu(False, ["DOĞRULAMA HATASI (çizelge kaydedilmedi):"] + hatalar, durum=durum)

    ihlaller = istenmeyen_ihlalleri(cizelge, kisiler)
    yol = bos_yol(cikti_klasoru, dosya_adi or f"nobet_{yil}_{ay:02d}.xlsx")
    excel_yaz(cizelge, kisiler, alanlar, yil, ay, hafta_sonu, kirmizi, yol, ihlaller)

    depo.arsiv_kaydet({
        "yil": yil,
        "ay": ay,
        "alanlar": list(alanlar),
        "kirmizi": sorted(kirmizi),
        "atamalar": [
            {"gun": g, "alan": alanlar[a], "kisi": kisiler[k]["ad"]}
            for (g, a), k in sorted(cizelge.items())
        ],
        "kaynak": "uygulama",
        "excel": os.path.basename(yol),
    })

    toplamlar = [sum(1 for kk in cizelge.values() if kk == k) for k in range(len(kisiler))]
    mesajlar = [
        f"{len(kisiler)} kişi, {n_gun} gün, {A} alan → {n_gun * A} vardiya",
        f"Çözüm: {durum} | kişi başı nöbet: en az {min(toplamlar)}, en çok {max(toplamlar)}",
    ]
    if ihlaller:
        mesajlar.append("Karşılanamayan 'istenmeyen gün' istekleri:")
        mesajlar += [f"  {kisiler[k]['ad']}: {', '.join(map(str, g))}" for k, g in ihlaller.items()]
    else:
        mesajlar.append("İstenmeyen gün isteklerinin hepsi karşılandı.")
    return PlanSonucu(True, mesajlar, yol=yol, durum=durum, ozet=mesajlar[1])
