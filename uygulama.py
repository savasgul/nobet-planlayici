#!/usr/bin/env python3
"""Nöbet Planlayıcı — masaüstü uygulaması (PySide6).

Çalıştırma:  .venv/bin/python uygulama.py
"""
import sys

from PySide6.QtWidgets import QApplication

from arayuz.ana_pencere import AnaPencere


def oz_test():
    """Paketlenmiş uygulamada çözücünün ve Excel yazımının çalıştığını sınar (--oz-test)."""
    import tempfile

    from nobet.cikti import excel_yaz
    from nobet.cozucu import coz
    from nobet.takvim import hafta_sonlari

    kisiler = [{"ad": f"Kişi {i}", "izin": set(), "alanlar": {0, 1}, "onceki": None,
                "istenen": {i + 1}, "istenmeyen": set()} for i in range(8)]
    cizelge, durum = coz(kisiler, 2, 2027, 2, hafta_sonlari(2027, 2), 3, 10, 1)
    assert cizelge is not None, durum
    with tempfile.TemporaryDirectory() as tmp:
        excel_yaz(cizelge, kisiler, ["A", "B"], 2027, 2, hafta_sonlari(2027, 2), set(),
                  f"{tmp}/t.xlsx")
    import anthropic
    import keyring

    arka_uc = type(keyring.get_keyring()).__module__
    assert "fail" not in arka_uc, f"Anahtar Zinciri arka ucu yok: {arka_uc}"
    print(f"OZ-TEST TAMAM: {durum}, {len(cizelge)} vardiya | anthropic {anthropic.__version__} "
          f"| keyring {arka_uc}")


def main():
    if "--oz-test" in sys.argv:
        oz_test()
        return
    app = QApplication(sys.argv)
    app.setApplicationName("Nöbet Planlayıcı")
    pencere = AnaPencere()
    pencere.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
