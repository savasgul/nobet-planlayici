"""Uzun işleri (çözücü, Claude çağrısı) arayüzü dondurmadan arka planda çalıştırır."""
import traceback

from PySide6.QtCore import QThread, Signal


class Isci(QThread):
    bitti = Signal(object)
    hata = Signal(object)  # istisna nesnesi

    def __init__(self, is_fonksiyonu, parent=None):
        super().__init__(parent)
        self._fn = is_fonksiyonu
        self.ayrinti = ""

    def run(self):
        try:
            self.bitti.emit(self._fn())
        except Exception as e:  # arayüze iletilir
            self.ayrinti = traceback.format_exc()
            self.hata.emit(e)
