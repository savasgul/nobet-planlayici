"""Kalıcı kurallar (Ayarlar > Kurallar) testleri:  .venv/bin/python -m unittest discover tests -v"""
import os
import sys
import tempfile
import unittest
from datetime import date

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOK)

from openpyxl import load_workbook  # noqa: E402

from nobet import kurallar_kalici as kk  # noqa: E402
from nobet.cozucu import on_kontrol  # noqa: E402
from nobet.girdi import aylik_excel_oku  # noqa: E402
from nobet.kurallar import KuralSonucu, yerel_yorumla  # noqa: E402
from nobet.planlama import cozucu_girdisi, kurallari_derle, plan_olustur  # noqa: E402
from nobet.takvim import hafta_sonlari  # noqa: E402

from test_cekirdek import ornek_depo  # noqa: E402

# Aralık 2026: 1'i Salı; Pazartesiler 7, 14, 21, 28; Pazarlar 6, 13, 20, 27.
YIL, AY = 2026, 12


def kural(tur, **alanlar):
    k = kk.yeni_kural(tur)
    k.update(alanlar)
    return k


class Temel(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.depo = ornek_depo(os.path.join(self.tmp.name, "veri"))
        self.cikti = os.path.join(self.tmp.name, "cikti")
        os.makedirs(self.cikti)
        self.id = {k["ad"]: k["id"] for k in self.depo.kisiler}
        self.secili = set(self.id.values())

    def tearDown(self):
        self.tmp.cleanup()

    def girdi(self, mazeretler="", secili=None):
        sonuc = yerel_yorumla(mazeretler, list(self.id), YIL, AY) if mazeretler else None
        kisiler, alanlar, _ = cozucu_girdisi(self.depo, YIL, AY, secili or self.secili, sonuc)
        return kisiler, alanlar, sonuc

    def derle(self, kisiler, kirmizi=(), sonuc=None):
        return kurallari_derle(self.depo, YIL, AY, kisiler, set(kirmizi), sonuc)

    def gunleri(self, ad):
        kayit = self.depo.arsiv_oku(YIL, AY)
        return {a["gun"] for a in kayit["atamalar"] if a["kisi"] == ad}


class TestYardimcilar(unittest.TestCase):
    def test_izne_cikis_pazartesi_ve_carsamba(self):
        tatil = hafta_sonlari(YIL, AY)
        # Pazartesi başlayan izin: Cuma + Cumartesi + Pazar nöbetsiz
        self.assertEqual(kk.izne_cikis_gunleri({14, 15, 16}, YIL, AY, tatil), {11, 12, 13})
        # Çarşamba başlayan izin: yalnız Salı
        self.assertEqual(kk.izne_cikis_gunleri({16, 17}, YIL, AY, tatil), {15})
        # Bayram araya girerse (Cuma kırmızı) son iş günü Perşembe olur
        self.assertEqual(kk.izne_cikis_gunleri({14}, YIL, AY, tatil | {11}), {10, 11, 12, 13})
        # Ayın 1'inde başlayan izin için önceki ay bilinmez
        self.assertEqual(kk.izne_cikis_gunleri({1, 2}, YIL, AY, tatil), set())

    def test_tarih_ve_gun_secimi(self):
        self.assertEqual(kk.tarihleri_oku("15.12.2026, 3.1.2027"), ["2026-12-15", "2027-01-03"])
        with self.assertRaises(ValueError):
            kk.tarihleri_oku("31.02.2027")
        k = kural("alan_kapali", hafta_gunleri=[6], tarihler=["2026-12-15", "2027-01-03"])
        self.assertEqual(kk.ay_gunleri(k, YIL, AY), {6, 13, 15, 20, 27})

    def test_tanim_hatalari(self):
        k = kural("ayni_gun_olmasin", kisiler=["a", "a"])
        self.assertTrue(kk.tanim_hatalari(k, {"a"}, set()))
        k = kural("kisi_sinir", kisi="a", en_az=6, en_cok=4)
        self.assertTrue(any("büyük" in h for h in kk.tanim_hatalari(k, {"a"}, set())))
        self.assertEqual(kk.tanim_hatalari(kural("izne_cikis"), set(), set()), [])


class TestDerleme(Temel):
    def test_secili_olmayan_kisinin_kurali_atlanir(self):
        self.depo.kurallar.append(kural("ayni_gun_olmasin", kisiler=[self.id["Dr. Ayşe Kara"],
                                                                     self.id["Dr. Burak Öztürk"]]))
        secili = self.secili - {self.id["Dr. Burak Öztürk"]}
        kisiler, _, _ = self.girdi(secili=secili)
        derlenmis, notlar = self.derle(kisiler)
        self.assertEqual(derlenmis, [])
        self.assertTrue(any("Burak" in n and "dahil değil" in n for n in notlar))

    def test_kapali_kural_uygulanmaz(self):
        self.depo.kurallar.append(kural("genel_en_cok", en_cok=3, acik=False))
        kisiler, _, _ = self.girdi()
        self.assertEqual(self.derle(kisiler)[0], [])

    def test_kisi_silinince_kurali_da_silinir(self):
        self.depo.kurallar.append(kural("kisi_sinir", kisi=self.id["Dr. Ayşe Kara"], en_cok=4))
        self.depo.kurallar.append(kural("genel_en_cok", en_cok=9))
        self.depo.kisi_sil(self.id["Dr. Ayşe Kara"])
        self.assertEqual([k["tur"] for k in self.depo.kurallar], ["genel_en_cok"])

    def test_mazeretlerden_ayni_gun_cifti(self):
        sonuc = yerel_yorumla("Murat Çetin ile Nihan Acar aynı gün nöbet tutmasın\n"
                              "Ayşe Kara ile Burak Öztürk aynı gün birlikte olsun",
                              list(self.id), YIL, AY)
        self.assertEqual(sonuc.ciftler, [("Dr. Murat Çetin", "Dr. Nihan Acar")])
        self.assertTrue(any("Ayarlar > Kurallar" in u for u in sonuc.uyarilar))
        kisiler, _, _ = self.girdi()
        derlenmis, _ = self.derle(kisiler, sonuc=sonuc)
        self.assertEqual(len(derlenmis), 1)
        self.assertTrue(derlenmis[0]["kesin"])


class TestOnKontrol(Temel):
    def test_cakismalar_adiyla_soylenir(self):
        ayse, burak = self.id["Dr. Ayşe Kara"], self.id["Dr. Burak Öztürk"]
        self.depo.kurallar.extend([
            kural("ayni_gun_olmasin", kisiler=[ayse, burak]),
            kural("kisi_sinir", kisi=self.id["Dr. Cemre Aydın"], en_az=12),
            kural("izne_cikis"),
        ])
        kisiler, alanlar, _ = self.girdi("Ayşe Kara 10'da nöbet istiyor\n"
                                         "Burak Öztürk 10'da nöbet istiyor\n"
                                         "Deniz Yıldız 14-18 izinli, 13'te nöbet istiyor")
        derlenmis, _ = self.derle(kisiler)
        hatalar = on_kontrol(kisiler, len(alanlar), YIL, AY, 3, kurallar=derlenmis)
        metin = "\n".join(hatalar)
        self.assertIn("ikisi de 10. gün", metin)
        self.assertIn("Cemre Aydın mazeret ve dinlenme", metin)
        self.assertIn("izne çıkış", metin)


class TestCozum(Temel):
    def test_tum_kesin_kurallar_birlikte(self):
        ad = self.id
        alan4 = self.depo.alanlar[3]["id"]
        self.depo.kurallar.extend([
            kural("ayni_gun_olmasin", kisiler=[ad["Dr. Leyla Bozkurt"], ad["Dr. Deniz Yıldız"]]),
            kural("birlikte", kesin=True, kisiler=[ad["Dr. Cemre Aydın"], ad["Dr. Oğuz Kılıç"]],
                  tarihler=["2026-12-08"]),
            kural("kisi_sinir", kisi=ad["Dr. Hande Erdem"], en_cok=5),
            kural("genel_en_cok", en_cok=9),
            kural("ardisik_hafta_sonu", kesin=True),
            kural("haftalik_en_cok", kesin=True, en_cok=2),
            kural("izne_cikis"),
            kural("alan_kapali", alan=alan4, hafta_gunleri=[6]),  # 4. alan pazarları kapalı
            kural("orantili"),
        ])
        kisiler, alanlar, sonuc = self.girdi("Fatma Arslan 14-18 izinli")
        plan = plan_olustur(self.depo, YIL, AY, kisiler, alanlar, {31}, self.cikti,
                            kural_sonucu=sonuc)
        self.assertTrue(plan.basarili, plan.mesajlar)

        kayit = self.depo.arsiv_oku(YIL, AY)
        self.assertEqual(len(kayit["atamalar"]), 31 * 4 - 4)
        alan4_ad = self.depo.alanlar[3]["ad"]
        self.assertFalse({a["gun"] for a in kayit["atamalar"] if a["alan"] == alan4_ad} & {6, 13, 20, 27})
        self.assertFalse(self.gunleri("Dr. Leyla Bozkurt") & self.gunleri("Dr. Deniz Yıldız"))
        self.assertIn(8, self.gunleri("Dr. Cemre Aydın") & self.gunleri("Dr. Oğuz Kılıç"))
        self.assertLessEqual(len(self.gunleri("Dr. Hande Erdem")), 5)
        self.assertFalse(self.gunleri("Dr. Fatma Arslan") & {11, 12, 13, 14, 15, 16, 17, 18})
        for k in kisiler:
            self.assertLessEqual(len(self.gunleri(k["ad"])), 9)

        # Excel: kapalı hücre "—", geri okumada sayılmaz; Özet'te kural listesi
        ws = load_workbook(plan.yol)["12-2026"]
        self.assertEqual(ws.cell(row=7, column=5).value, "—")  # 6 Aralık, 4. alan
        self.assertEqual(len(aylik_excel_oku(plan.yol)["atamalar"]), 31 * 4 - 4)
        oz = load_workbook(plan.yol)["Özet"]
        degerler = [c.value for c in oz["A"] if c.value]
        self.assertIn("Uygulanan kurallar", degerler)
        self.assertTrue(any("aynı gün nöbet tutmasın" in str(v) for v in degerler))

    def test_mumkunse_kural_raporlanir(self):
        ayse, burak = self.id["Dr. Ayşe Kara"], self.id["Dr. Burak Öztürk"]
        self.depo.kurallar.append(kural("ayni_gun_olmasin", kesin=False, kisiler=[ayse, burak]))
        kisiler, alanlar, sonuc = self.girdi("Ayşe Kara 10'da nöbet istiyor\n"
                                             "Burak Öztürk 10'da nöbet istiyor")
        plan = plan_olustur(self.depo, YIL, AY, kisiler, alanlar, set(), self.cikti,
                            kural_sonucu=sonuc)
        self.assertTrue(plan.basarili, plan.mesajlar)
        self.assertTrue(any("10. gün birlikte nöbette" in m for m in plan.mesajlar))
        oz = load_workbook(plan.yol)["Özet"]
        self.assertTrue(any("10. gün birlikte" in str(c.value) for c in oz["A"]))

    def test_ihlaller_bagimsiz_denetler(self):
        kisiler = [{"ad": "A", "izin": set()}, {"ad": "B", "izin": set()}]
        derlenmis = [
            {"tur": "ayni_gun_olmasin", "kesin": True, "metin": "A-B", "k": (0, 1)},
            {"tur": "haftalik_en_cok", "kesin": False, "metin": "hafta", "en_cok": 1},
            {"tur": "ardisik_hafta_sonu", "kesin": True, "metin": "hs"},
            {"tur": "alan_kapali", "kesin": True, "metin": "kapali", "a": 1, "gunler": {5}},
        ]
        cizelge = {(5, 0): 0, (5, 1): 1, (12, 0): 0, (2, 0): 1}
        sonuc = kk.ihlaller(cizelge, kisiler, derlenmis, YIL, AY)
        metinler = [m for _, m in sonuc]
        self.assertTrue(any(m.startswith("A-B: 5.") for m in metinler))
        self.assertTrue(any(m.startswith("hafta: B") for m in metinler))  # 2 ve 5 aynı hafta
        self.assertTrue(any(m.startswith("hs: A") for m in metinler))     # 5 ve 12 (Cmt)
        self.assertTrue(any(m.startswith("kapali: 5.") for m in metinler))
        self.assertEqual({kesin for kesin, m in sonuc if m.startswith("hafta")}, {False})

    def test_ay_gecisinde_hafta_sonu(self):
        # Kasım'ın son hafta sonu (28-29 Kasım) nöbet tutan kişi 5-6 Aralık'ta tutmaz
        kisi = self.depo.kisiler[0]
        self.depo.arsiv_kaydet({"yil": 2026, "ay": 11, "alanlar": ["X"], "kirmizi": [],
                                "atamalar": [{"gun": 29, "alan": "X", "kisi": kisi["ad"]}]})
        self.depo.kurallar.append(kural("ardisik_hafta_sonu", kesin=True))
        kisiler, alanlar, _ = self.girdi()
        self.assertEqual(kisiler[0]["onceki_gunler"], [date(2026, 11, 29)])
        plan = plan_olustur(self.depo, YIL, AY, kisiler, alanlar, set(), self.cikti)
        self.assertTrue(plan.basarili, plan.mesajlar)
        self.assertFalse(self.gunleri(kisi["ad"]) & {5, 6})


class TestBosKurallar(unittest.TestCase):
    def test_kural_sonucu_ciftler(self):
        s = KuralSonucu()
        self.assertTrue(s.bos_mu())
        s.cift_ekle("A", "B")
        s.cift_ekle("B", "A")
        self.assertEqual(s.ciftler, [("A", "B")])
        self.assertFalse(s.bos_mu())


if __name__ == "__main__":
    unittest.main()
