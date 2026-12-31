"""Birikimli adalet (K10) ve API hata iletileri:  .venv/bin/python -m unittest discover tests -v"""
import os
import sys
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOK)

from openpyxl import load_workbook  # noqa: E402

from nobet import birikim, kurallar_kalici as kk  # noqa: E402
from nobet.kurallar import _api_hata_metni  # noqa: E402
from nobet.planlama import plan_olustur  # noqa: E402
from nobet.takvim import BAYRAM, HAFTA_SONU, hafta_sonlari  # noqa: E402

from test_kurallar_kalici import AY, YIL, Temel, kural  # noqa: E402

T = birikim.TOPLAM


def kayit(yil, ay, nobetler, kirmizi=(), **ek):
    """nobetler: {ad: [gün, ...]}"""
    return {"yil": yil, "ay": ay, "alanlar": ["X"], "kirmizi": list(kirmizi),
            "atamalar": [{"gun": g, "alan": "X", "kisi": ad} for ad, gs in nobetler.items() for g in gs], **ek}


class TestHesap(unittest.TestCase):
    def test_pencere(self):
        self.assertEqual(birikim.onceki_aylar(2027, 2, "6"),
                         [(2026, 8), (2026, 9), (2026, 10), (2026, 11), (2026, 12), (2027, 1)])
        self.assertEqual(birikim.onceki_aylar(2027, 3, "yil"), [(2027, 1), (2027, 2)])
        self.assertEqual(birikim.onceki_aylar(2027, 1, "yil"), [])
        self.assertEqual(len(birikim.onceki_aylar(2027, 1, "12")), 12)

    def test_fark_turlere_gore(self):
        # Kasım 2026: 7 ve 8 hafta sonu; 10 kırmızı. A 4 nöbet (2 hs, 1 bayram), B 2 nöbet
        f = birikim.birikmis_farklar([kayit(2026, 11, {"A": [2, 7, 10, 15], "B": [4, 18]}, kirmizi=[10])])
        self.assertEqual(f["A"], {T: 1.0, HAFTA_SONU: 1.0, BAYRAM: 0.5})
        self.assertEqual(f["B"], {T: -1.0, HAFTA_SONU: -1.0, BAYRAM: -0.5})

    def test_mazeret_borc_sayilmaz(self):
        # B ayın yarısında (15/30 gün) mazeretli: beklenen 6'nın 1/3'ü = 2
        k = kayit(2026, 11, {"A": [2, 5, 9, 12], "B": [17, 20]},
                  mazeret_sayilari={"A": {}, "B": {"hafta_ici": 10, "hafta_sonu": 5, "bayram": 0}})
        f = birikim.birikmis_farklar([k])
        self.assertAlmostEqual(f["A"][T], 0)
        self.assertAlmostEqual(f["B"][T], 0)

    def test_nobet_almayan_dahil_kisi_ve_haric(self):
        k = kayit(2026, 11, {"A": [2, 5]}, mazeret_sayilari={"A": {}, "B": {}})
        self.assertEqual(birikim.birikmis_farklar([k])["B"][T], -1.0)
        haric = birikim.birikmis_farklar([k], haric_aylar={("B", "2026-11")})
        self.assertNotIn("B", haric)
        self.assertEqual(haric["A"][T], 0)

    def test_bulunmadigi_ay_sayilmaz(self):
        f = birikim.birikmis_farklar([kayit(2026, 10, {"A": [1, 5], "B": [2, 6]}),
                                      kayit(2026, 11, {"A": [1], "B": [2], "C": [3]})])
        self.assertEqual(f["C"][T], 0)

    def test_hedefler_toplami_korur(self):
        h = birikim.hedefler({T: 120, HAFTA_SONU: 32, BAYRAM: 4}, [1] * 16, [(0, 30)] * 15 + [(0, 4)],
                             {T: {0: 1, 1: -1}, HAFTA_SONU: {0: 1}, BAYRAM: {2: -1}})
        self.assertAlmostEqual(sum(h[T]), 120, places=3)
        self.assertAlmostEqual(sum(h[HAFTA_SONU]), 32, places=3)
        self.assertAlmostEqual(sum(h[BAYRAM]), 4, places=3)
        self.assertAlmostEqual(h[T][0] - h[T][1], 2, places=3)
        self.assertLessEqual(h[T][15], 4.001)          # kişiye özel sınır
        self.assertLess(h[HAFTA_SONU][15], h[HAFTA_SONU][5])  # az nöbet tutana az hafta sonu
        self.assertEqual(h[BAYRAM][2], 0)              # eksi hedef olmaz

    def test_telafi_siniri(self):
        self.assertEqual(birikim.telafi_miktari(3.4, 1), -1)
        self.assertEqual(birikim.telafi_miktari(-0.4, 1), 0.4)


class TestCozum(Temel):
    AZ, COK = "Dr. Ayşe Kara", "Dr. Cemre Aydın"  # ikisi de tüm alanlarda, geçmişte az / çok

    def gecmis(self):
        """Kasım: AZ 1 nöbet, COK 9 nöbet (4 hafta sonu); kalanlar 5'er. Ay sonu boş."""
        nobetler = {k["ad"]: [2, 5, 9, 14, 18] for k in self.depo.kisiler}
        nobetler[self.AZ] = [3]
        nobetler[self.COK] = [1, 4, 7, 10, 13, 15, 18, 21, 24]
        self.depo.arsiv_kaydet(kayit(2026, 11, nobetler))

    def coz(self, mazeretler="", **alanlar):
        self.depo.ayarlar["kurallar"] = [kural("birikimli", **alanlar)]
        kisiler, alan_adlari, sonuc = self.girdi(mazeretler)
        plan = plan_olustur(self.depo, YIL, AY, kisiler, alan_adlari, {31}, self.cikti, kural_sonucu=sonuc)
        self.assertTrue(plan.basarili, plan.mesajlar)
        return plan

    def test_az_tutan_fazla_cok_tutan_az_alir(self):
        self.gecmis()
        plan = self.coz()
        az, cok = self.gunleri(self.AZ), self.gunleri(self.COK)
        self.assertGreater(len(az), len(cok))
        self.assertLessEqual(len(az) - len(cok), 3)  # telafi en çok ±1: fark sınırlı kalır
        hs = hafta_sonlari(YIL, AY)
        self.assertGreater(len(az & hs), len(cok & hs))
        self.assertTrue(any("bakılan aylar: 11.2026" in m for m in plan.mesajlar))

        # Arşiv: yalnız sayı; Excel: denge sayfası ve kalan fark = önceki + bu ay − beklenen
        k = self.depo.arsiv_oku(YIL, AY)
        self.assertEqual(set(k["mazeret_sayilari"][self.AZ]), {"hafta_ici", "hafta_sonu", "bayram"})
        ws = load_workbook(plan.yol)["Birikimli denge"]
        satir = next(r for r in ws.iter_rows(min_row=3, values_only=True) if r[0] == self.AZ)
        self.assertLess(satir[1], 0)
        self.assertEqual(satir[2], len(az))
        self.assertAlmostEqual(satir[4], satir[1] + satir[2] - satir[3], delta=0.11)

    def test_istenmeyen_gun_gecmisten_once(self):
        self.gecmis()
        plan = self.coz("Ayşe Kara hafta sonları istemiyor")
        self.assertFalse(self.gunleri(self.AZ) & hafta_sonlari(YIL, AY))
        self.assertTrue(any("hepsi karşılandı" in m for m in plan.mesajlar))

    def test_cok_tutan_da_en_az_bir_hafta_sonu_alir(self):
        # COK geçmişte hafta sonlarını ve bayramı hep tuttu; telafi 5 ile iki hedefi de 0'a iner
        # (taban olmadan hiç almaz), taban yine de 1 yazdırır
        nobetler = {k["ad"]: [2, 5, 9, 14, 18] for k in self.depo.kisiler}
        nobetler[self.COK] = [1, 7, 8, 10, 14, 15, 21, 22]
        self.depo.arsiv_kaydet(kayit(2026, 11, nobetler, kirmizi=[10]))
        agir = hafta_sonlari(YIL, AY) | {31}
        plan = self.coz(telafi=5)
        for ad in self.id:
            self.assertTrue(self.gunleri(ad) & agir, ad)
        self.assertFalse(any("en az bir hafta sonu" in m for m in plan.mesajlar))

    def test_taban_disinda_kalanlar(self):
        self.gecmis()
        self.depo.kurallar.extend([kural("birikimli"), kural("kisi_sinir", kisi=self.id[self.COK], en_cok=4)])
        agir = hafta_sonlari(YIL, AY) | {31}
        kisiler, _, _ = self.girdi()
        idx = {p["ad"]: i for i, p in enumerate(kisiler)}
        izinli, istemeyen = [i for ad, i in idx.items() if ad != self.COK][:2]
        kisiler[izinli]["izin"] = set(agir)
        kisiler[istemeyen]["istenmeyen"] = set(agir)
        derlenmis, _ = self.derle(kisiler, kirmizi={31})
        taban = kk.agir_taban_kisileri(kisiler, derlenmis, YIL, AY)
        self.assertEqual(taban, set(range(len(kisiler))) - {izinli, istemeyen, idx[self.COK]})

        # Boş çizelgede hepsi raporlanır ama kesin ihlal sayılmaz
        rapor = kk.ihlaller({}, kisiler, derlenmis, YIL, AY)
        self.assertEqual([kesin for kesin, metin in rapor if "en az bir hafta sonu" in metin], [False])

        # Yalnız toplam dengeleniyorsa taban yok
        self.depo.kurallar[0]["olcutler"] = [T]
        derlenmis, _ = self.derle(kisiler, kirmizi={31})
        self.assertEqual(kk.agir_taban_kisileri(kisiler, derlenmis, YIL, AY), set())

    def test_haric_ay_ve_ozel_sinir_dengelenmez(self):
        self.gecmis()
        self.depo.kurallar.extend([
            kural("birikimli", haric=[[self.id[self.AZ], "2026-11"]]),
            kural("kisi_sinir", kisi=self.id[self.COK], en_cok=4),
        ])
        kisiler, _, _ = self.girdi()
        derlenmis, notlar = self.derle(kisiler)
        bk = kk.birikimli(derlenmis)
        self.assertNotIn(next(i for i, p in enumerate(kisiler) if p["ad"] == self.AZ), bk["fark"])
        self.assertNotIn(next(i for i, p in enumerate(kisiler) if p["ad"] == self.COK), bk["fark"])
        self.assertTrue(any("Geçmişi bulunmayan" in n and self.AZ in n and self.COK not in n for n in notlar))
        self.depo.kisi_sil(self.id[self.AZ])
        self.assertEqual(self.depo.kurallar[0]["haric"], [])

    def test_arsiv_bossa_uygulanmaz(self):
        plan = self.coz()
        self.assertTrue(any("arşivde hiç ay yok" in m for m in plan.mesajlar))
        self.assertNotIn("Birikimli denge", load_workbook(plan.yol).sheetnames)


class TestApiHatalari(unittest.TestCase):
    def test_turkce_iletiler(self):
        self.assertIn("kredi", _api_hata_metni(400, "Your credit balance is too low"))
        self.assertIn("kredi", _api_hata_metni(402, "billing"))
        self.assertIn("devre dışı", _api_hata_metni(400, "This organization has been disabled."))
        self.assertIn("sunucu", _api_hata_metni(529, "Overloaded"))
        self.assertIn("max_tokens", _api_hata_metni(400, "max_tokens: too large"))


if __name__ == "__main__":
    unittest.main()
