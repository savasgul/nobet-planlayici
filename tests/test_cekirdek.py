"""Çekirdek testleri:  .venv/bin/python -m unittest discover tests -v"""
import os
import sys
import tempfile
import unittest
from datetime import date

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOK)

from openpyxl import load_workbook  # noqa: E402

from nobet.cikti import yillik_sayimlar, yillik_excel_yaz  # noqa: E402
from nobet.cozucu import on_kontrol  # noqa: E402
from nobet.depo import Depo  # noqa: E402
from nobet.girdi import aylik_excel_oku, personel_csv_oku  # noqa: E402
from nobet.kurallar import KuralSonucu, maskele, yerel_yorumla  # noqa: E402
from nobet.planlama import cozucu_girdisi, plan_olustur  # noqa: E402
from nobet.takvim import BAYRAM, HAFTA_ICI, HAFTA_SONU  # noqa: E402

ORNEK = os.path.join(KOK, "ornek_veri", "personel_ornek.csv")


def ornek_depo(klasor):
    d = Depo(klasor)
    d.ayarlar["sure"] = 10
    for s in personel_csv_oku(ORNEK):
        ids = [d.alanlar[n - 1]["id"] for n in sorted(s["alanlar"])] if s["alanlar"] else None
        d.kisi_ekle(s["ad"], ids, s["onceki"])
    d.kaydet()
    return d


class TestPlanlama(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.depo = ornek_depo(os.path.join(self.tmp.name, "veri"))
        self.cikti = os.path.join(self.tmp.name, "cikti")
        os.makedirs(self.cikti)

    def tearDown(self):
        self.tmp.cleanup()

    def _kurallar(self, metin, yil=2026, ay=12):
        return yerel_yorumla(metin, [k["ad"] for k in self.depo.kisiler], yil, ay)

    def test_kurallarla_aralik(self):
        kural = self._kurallar(
            "Ayşe Kara 15-20 mazeretli, 9'da nöbet istiyor\n"
            "Burak Öztürk hafta sonları istemiyor\n"
            "Cemre Aydın 20'de istiyor"
        )
        secili = {k["id"] for k in self.depo.kisiler}
        kisiler, alanlar, uyarilar = cozucu_girdisi(self.depo, 2026, 12, secili, kural)
        self.assertEqual(uyarilar, [])
        sonuc = plan_olustur(self.depo, 2026, 12, kisiler, alanlar, {31}, self.cikti)
        self.assertTrue(sonuc.basarili, sonuc.mesajlar)
        self.assertTrue(os.path.exists(sonuc.yol))

        kayit = self.depo.arsiv_oku(2026, 12)
        self.assertEqual(len(kayit["atamalar"]), 31 * 4)
        ayse = {a["gun"] for a in kayit["atamalar"] if a["kisi"] == "Dr. Ayşe Kara"}
        self.assertIn(9, ayse)
        self.assertFalse(ayse & set(range(15, 21)))
        cemre = {a["gun"] for a in kayit["atamalar"] if a["kisi"] == "Dr. Cemre Aydın"}
        self.assertIn(20, cemre)
        burak = {a["gun"] for a in kayit["atamalar"] if a["kisi"] == "Dr. Burak Öztürk"}
        self.assertFalse({g for g in burak if date(2026, 12, g).weekday() >= 5})

    def test_secilmeyen_kisi_plana_girmez(self):
        secili = {k["id"] for k in self.depo.kisiler if k["ad"] != "Dr. Deniz Yıldız"}
        kural = self._kurallar("Deniz Yıldız 5'te istiyor")
        kisiler, alanlar, uyarilar = cozucu_girdisi(self.depo, 2026, 12, secili, kural)
        self.assertEqual(len(kisiler), 15)
        self.assertTrue(any("Deniz" in u for u in uyarilar))

    def test_cakisma_on_kontrolde_yakalanir(self):
        kural = KuralSonucu()
        kural.kisi("Dr. Ayşe Kara")["mazeret"] |= {5}
        kural.kisi("Dr. Ayşe Kara")["istenen"] |= {5}
        kural.kisi("Dr. Burak Öztürk")["istenen"] |= {10, 11}
        secili = {k["id"] for k in self.depo.kisiler}
        kisiler, alanlar, _ = cozucu_girdisi(self.depo, 2026, 12, secili, kural)
        hatalar = on_kontrol(kisiler, len(alanlar), 2026, 12, 3)
        self.assertTrue(any("hem mazeretli hem" in h for h in hatalar))
        self.assertTrue(any("istenen 10. ve 11." in h for h in hatalar))
        sonuc = plan_olustur(self.depo, 2026, 12, kisiler, alanlar, set(), self.cikti)
        self.assertFalse(sonuc.basarili)

    def test_az_kisi_kapasite_hatasi(self):
        secili = {k["id"] for k in self.depo.kisiler[:6]}
        kisiler, alanlar, _ = cozucu_girdisi(self.depo, 2026, 12, secili)
        hatalar = on_kontrol(kisiler, len(alanlar), 2026, 12, 3)
        self.assertTrue(any("yetersiz" in h for h in hatalar))

    def test_alan_ekle_sil(self):
        alan = self.depo.alan_ekle("Acil")
        self.assertEqual(len(self.depo.alan_adlari()), 5)
        self.assertTrue(all(alan["id"] in k["alanlar"] for k in self.depo.kisiler))
        tek = self.depo.kisiler[9]  # Jale Tunç: yalnız alan 2
        alansiz = self.depo.alan_sil(self.depo.alanlar[1]["id"])
        self.assertNotIn(tek["ad"], alansiz)  # Acil eklendiği için hâlâ bir alanı var
        self.assertEqual(len(self.depo.alanlar), 4)

    def test_onceki_ay_arsivden(self):
        kisi = self.depo.kisiler[0]
        self.depo.arsiv_kaydet({"yil": 2026, "ay": 11, "alanlar": ["X"], "kirmizi": [],
                                "atamalar": [{"gun": 29, "alan": "X", "kisi": kisi["ad"]}]})
        self.assertEqual(self.depo.onceki_nobet(kisi, 2026, 12), date(2026, 11, 29))
        self.assertIsNone(self.depo.onceki_nobet(self.depo.kisiler[1], 2026, 12))


class TestYillik(unittest.TestCase):
    def test_sayim_ve_excel(self):
        kayitlar = {
            1: {"yil": 2027, "ay": 1, "alanlar": ["A", "B"], "kirmizi": [1],
                "atamalar": [
                    {"gun": 1, "alan": "A", "kisi": "Dr. Ali"},   # Cuma, yılbaşı -> bayram
                    {"gun": 2, "alan": "B", "kisi": "Dr. Ali"},   # Cumartesi -> hafta sonu
                    {"gun": 5, "alan": "A", "kisi": "Dr. Ali"},   # Salı -> hafta içi
                    {"gun": 5, "alan": "B", "kisi": "Dr. Veli"},
                ]},
            3: {"yil": 2027, "ay": 3, "alanlar": ["A", "B"], "kirmizi": [],
                "atamalar": [{"gun": 6, "alan": "A", "kisi": "Dr. Ali"}]},  # Cumartesi
        }
        sayim, alanlar = yillik_sayimlar(2027, kayitlar)
        self.assertEqual(sayim["Dr. Ali"][1][BAYRAM], 1)
        self.assertEqual(sayim["Dr. Ali"][1][HAFTA_SONU], 1)
        self.assertEqual(sayim["Dr. Ali"][1][HAFTA_ICI], 1)
        self.assertEqual(sayim["Dr. Ali"][3][HAFTA_SONU], 1)
        with tempfile.TemporaryDirectory() as tmp:
            yol = os.path.join(tmp, "y.xlsx")
            self.assertEqual(yillik_excel_yaz(2027, kayitlar, yol), 2)
            wb = load_workbook(yol)
            ws = wb["Yıllık 2027"]
            self.assertEqual(ws.cell(3, 1).value, "Dr. Ali")
            self.assertEqual([ws.cell(3, c).value for c in range(2, 6)], [1, 1, 1, 3])
            self.assertEqual(ws.cell(3, 6).value, "veri yok")  # Şubat
            top = wb["Yıl Toplamı"]
            self.assertEqual([top.cell(2, c).value for c in range(1, 6)], ["Dr. Ali", 1, 2, 1, 4])


class TestExcelIceAktar(unittest.TestCase):
    def test_uretilen_excel_geri_okunur(self):
        with tempfile.TemporaryDirectory() as tmp:
            depo = ornek_depo(os.path.join(tmp, "veri"))
            secili = {k["id"] for k in depo.kisiler}
            kisiler, alanlar, _ = cozucu_girdisi(depo, 2026, 12, secili)
            sonuc = plan_olustur(depo, 2026, 12, kisiler, alanlar, {31}, tmp)
            self.assertTrue(sonuc.basarili, sonuc.mesajlar)
            kayit = aylik_excel_oku(sonuc.yol)
            arsiv = depo.arsiv_oku(2026, 12)
            self.assertEqual((kayit["yil"], kayit["ay"]), (2026, 12))
            self.assertEqual(kayit["kirmizi"], [31])
            self.assertEqual(kayit["alanlar"], arsiv["alanlar"])
            self.assertEqual(sorted(map(str, kayit["atamalar"])), sorted(map(str, arsiv["atamalar"])))


class TestTakvim(unittest.TestCase):
    def test_dini_bayramlar_otomatik(self):
        from nobet.takvim import resmi_tatiller, tatil_adi
        self.assertEqual(resmi_tatiller(2027, 3), {8, 9, 10, 11})        # Ramazan, arife 8 Mart
        self.assertEqual(resmi_tatiller(2027, 5), {1, 15, 16, 17, 18, 19})  # 1 Mayıs + Kurban
        # 19 Mayıs 2027: hem Atatürk'ü Anma hem Kurban Bayramı 4. gün
        self.assertEqual(tatil_adi(2027, 5, 19),
                         "Atatürk'ü Anma, Gençlik ve Spor Bayramı + Kurban Bayramı 4. gün")
        self.assertIn("arifesi", tatil_adi(2028, 2, 25))
        self.assertEqual(resmi_tatiller(2026, 12), set())


class TestKurallar(unittest.TestCase):
    ADLAR = ["Dr. Ayşe Kara", "Dr. Ali Kara", "Dr. İlker Şen"]

    def test_maskeleme_adlari_gizler(self):
        metin, kodlar = maskele("Dr. Ayşe Kara 3'te yok, İLKER ŞEN'in 5'i, Kara 7", self.ADLAR)
        self.assertNotIn("Ayşe", metin)
        self.assertNotIn("İLKER", metin)
        self.assertIn("K01", metin)
        self.assertIn("K03'in", metin)
        self.assertIn("Kara 7", metin)  # iki Kara var: belirsiz, değiştirilmez
        self.assertEqual(kodlar["K02"], "Dr. Ali Kara")

    def test_yerel_ayristirici(self):
        r = yerel_yorumla("Ali Kara: mazeret 10-12; ister 20, istemez cuma", self.ADLAR, 2026, 12)
        k = r.kurallar["Dr. Ali Kara"]
        self.assertEqual(k["mazeret"], {10, 11, 12})
        self.assertEqual(k["istenen"], {20})
        self.assertEqual(k["istenmeyen"], {4, 11, 18, 25})


if __name__ == "__main__":
    unittest.main()
