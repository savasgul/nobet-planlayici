"""İlerleme çubuğu: çizelge oluştururken %0'dan dolar, yalnız iş bitince %100 olur."""
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtWidgets import QApplication  # noqa: E402

from arayuz import ana_pencere  # noqa: E402
from tests.test_cekirdek import ornek_depo  # noqa: E402


class TestIlerleme(unittest.TestCase):
    def setUp(self):
        self.app = QApplication.instance() or QApplication([])
        self.tmp = tempfile.TemporaryDirectory()
        self.p = ana_pencere.AnaPencere(ornek_depo(os.path.join(self.tmp.name, "veri")))

    def tearDown(self):
        self.p.close()
        self.tmp.cleanup()

    def test_yuzde_sureye_gore_dolar(self):
        self.p._mesgul(True, "Hesaplanıyor…", sure=30)
        self.assertEqual((self.p.ilerleme.maximum(), self.p.ilerleme.value()), (100, 0))
        self.p._baslangic = time.monotonic() - 15
        self.p._sure_guncelle()
        self.assertEqual(self.p.ilerleme.value(), 50)
        self.assertIn("%50", self.p.ilerleme_etiket.text())
        self.p._baslangic = time.monotonic() - 300
        self.p._sure_guncelle()
        self.assertEqual(self.p.ilerleme.value(), 99)
        self.p._mesgul(False)  # hata ya da çözümsüzlük: %100 gösterilmez
        self.assertEqual((self.p.ilerleme.value(), self.p.ilerleme_etiket.text()), (0, ""))

    def test_cizelge_bitince_yuz(self):
        degerler = []
        self.p.ilerleme.valueChanged.connect(degerler.append)
        with mock.patch.object(ana_pencere, "MASAUSTU", self.tmp.name), \
                mock.patch.object(ana_pencere, "dosyayi_goster"), \
                mock.patch.object(ana_pencere.QMessageBox, "warning"):
            self.p._cizelge_olustur()
            self.assertEqual(self.p.ilerleme.maximum(), 100)
            son = time.monotonic() + 60
            while not self.p.olustur_dugme.isEnabled() and time.monotonic() < son:
                self.app.processEvents()
                time.sleep(0.02)
            self.p._isci.wait()
        self.assertEqual(self.p.ilerleme.value(), 100, self.p.gunluk.toPlainText())
        self.assertEqual(degerler, sorted(degerler))
        self.assertIn("tamamlandı", self.p.ilerleme_etiket.text())


if __name__ == "__main__":
    unittest.main()
