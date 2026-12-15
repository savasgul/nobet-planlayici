#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Nöbet çizelgesi planlayıcı — komut satırı (Python + OR-Tools CP-SAT)

Masaüstü uygulaması: python3 uygulama.py
Çekirdek kod: nobet/ paketi.

Kullanım:
    pip install ortools openpyxl
    python nobet_planlayici.py --yil 2026 --ay 12 --personel personel_ornek.csv --ozel 31

Girdi (CSV, Excel'den "CSV (noktalı virgülle ayrılmış)" olarak kaydedilebilir):
    ad;izin_gunleri;alanlar;onceki_nobet
    Doktor 01;3 4 10-12;;28.11.2026
    Doktor 02;;1 2;
  - izin_gunleri : o ay nöbet tutamayacağı günler (boşlukla ayır, aralık için 10-12)
  - alanlar      : sadece belirli alanlarda tutabiliyorsa alan numaraları (1-4); boşsa hepsi
  - onceki_nobet : önceki ayın son nöbet tarihi (ay başındaki aralık kuralı için); boş olabilir

Opsiyonel: --sabit sabit.csv (tarih;alan;ad) ile önceden belirlenmiş nöbetler sabitlenir.

Çıktı: Ekran görüntüsündeki formatta Excel çizelgesi + "Özet" sayfası.
"""
import argparse
import sys

from nobet import VARSAYILAN_ALANLAR, VARSAYILAN_MIN_ARALIK
from nobet.cikti import excel_yaz
from nobet.cozucu import coz, on_kontrol
from nobet.dogrulama import dogrula
from nobet.girdi import personel_oku, sabit_oku
from nobet.takvim import gun_sayisi, hafta_sonlari, resmi_tatiller

ALANLAR = VARSAYILAN_ALANLAR


def main():
    ap = argparse.ArgumentParser(description="Nöbet çizelgesi planlayıcı")
    ap.add_argument("--yil", type=int, required=True)
    ap.add_argument("--ay", type=int, required=True)
    ap.add_argument("--personel", required=True, help="Personel CSV dosyası")
    ap.add_argument("--cikti", help="Çıktı Excel dosyası (varsayılan: nobet_YYYY_AA.xlsx)")
    ap.add_argument(
        "--ozel", type=int, nargs="*", default=[],
        help="Kırmızı işaretlenecek özel/tatil günleri (ayın gün numaraları, örn. 31)",
    )
    ap.add_argument("--min-aralik", type=int, default=VARSAYILAN_MIN_ARALIK,
                    help="İki nöbet arası en az gün farkı (varsayılan 3)")
    ap.add_argument("--sabit", help="Önceden belirlenmiş nöbetler CSV (tarih;alan;ad)")
    ap.add_argument("--sure", type=int, default=30, help="Çözücü süre sınırı (sn)")
    ap.add_argument("--seed", type=int, default=1, help="Farklı bir çizelge için değiştirin")
    a = ap.parse_args()

    n_gun = gun_sayisi(a.yil, a.ay)
    A = len(ALANLAR)
    kisiler = personel_oku(a.personel, n_gun, A)

    hafta_sonu = hafta_sonlari(a.yil, a.ay)
    kirmizi = resmi_tatiller(a.yil, a.ay) | set(a.ozel)
    agir_gunler = hafta_sonu | kirmizi

    sabit = sabit_oku(a.sabit, kisiler, a.yil, a.ay, A) if a.sabit else {}

    sorunlar = on_kontrol(kisiler, A, a.yil, a.ay, a.min_aralik, sabit)
    if sorunlar:
        print("Çözüm mümkün değil, önce şunlar düzeltilmeli:", *sorunlar, sep="\n  ")
        sys.exit(1)

    print(f"{len(kisiler)} kişi, {n_gun} gün, {A} alan -> {n_gun * A} vardiya")
    cizelge, durum = coz(kisiler, A, a.yil, a.ay, agir_gunler, a.min_aralik, a.sure, a.seed, sabit)
    if cizelge is None:
        print(f"Çözüm bulunamadı ({durum}). Olası nedenler: çok fazla izin, kişi sayısı yetersiz,")
        print("alan kısıtları çok dar ya da --min-aralik çok yüksek. Bunlardan birini gevşetin.")
        sys.exit(1)

    hatalar = dogrula(cizelge, kisiler, ALANLAR, a.yil, a.ay, n_gun, a.min_aralik, sabit)
    if hatalar:
        print("DOĞRULAMA HATASI:", *hatalar, sep="\n  ")
        sys.exit(2)

    cikti = a.cikti or f"nobet_{a.yil}_{a.ay:02d}.xlsx"
    try:
        excel_yaz(cizelge, kisiler, ALANLAR, a.yil, a.ay, hafta_sonu, kirmizi, cikti)
    except PermissionError:
        print(f"{cikti} yazılamadı: dosya Excel'de açık olabilir. Kapatıp tekrar deneyin.")
        sys.exit(3)
    toplamlar = [sum(1 for kk in cizelge.values() if kk == k) for k in range(len(kisiler))]
    print(f"Çözüm: {durum} | kişi başı nöbet: en az {min(toplamlar)}, en çok {max(toplamlar)}")
    print(f"Kaydedildi: {cikti}")


if __name__ == "__main__":
    main()
