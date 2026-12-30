#!/usr/bin/env python3
"""Nöbet Planlayıcı — masaüstü uygulaması (PySide6).

Çalıştırma:  .venv/bin/python uygulama.py
Paket sınaması:  uygulama --oz-test [rapor klasörü]
"""
import os
import sys
import traceback

from PySide6.QtWidgets import QApplication

from arayuz.ana_pencere import AnaPencere


def oz_test(rapor_klasoru=None):
    """Paketlenmiş uygulamada çözücü, Excel, anahtar deposu ve pencerelerin çalıştığını sınar."""
    import tempfile

    from arayuz.ayarlar import AyarlarPenceresi
    from arayuz.sistem import MASAUSTU
    from nobet import SURUM
    from nobet.cikti import excel_yaz
    from nobet.cozucu import coz
    from nobet.depo import Depo, veri_klasoru
    from nobet.takvim import hafta_sonlari

    kisiler = [{"ad": f"Kişi {i}", "izin": set(), "alanlar": {0, 1}, "onceki": None,
                "istenen": {i + 1}, "istenmeyen": set()} for i in range(8)]
    cizelge, durum = coz(kisiler, 2, 2027, 2, hafta_sonlari(2027, 2), 3, 10, 1)
    assert cizelge is not None, durum

    import anthropic
    import keyring

    anthropic.Anthropic(api_key="oz-test")  # istek göndermez; HTTP/TLS bileşenleri yükleniyor mu
    arka_uc = type(keyring.get_keyring()).__module__
    assert "fail" not in arka_uc, f"Güvenli anahtar deposu yok: {arka_uc}"
    if sys.platform == "win32":  # macOS'te parola penceresi açabileceği için yalnız burada
        keyring.set_password("NobetPlanlayici-oz-test", "deneme", "ğüşıöç")
        assert keyring.get_password("NobetPlanlayici-oz-test", "deneme") == "ğüşıöç"
        keyring.delete_password("NobetPlanlayici-oz-test", "deneme")

    app = QApplication.instance() or QApplication(sys.argv)
    with tempfile.TemporaryDirectory() as tmp:
        excel_yaz(cizelge, kisiler, ["A", "B"], 2027, 2, hafta_sonlari(2027, 2), set(),
                  f"{tmp}/t.xlsx")
        depo = Depo(os.path.join(tmp, "veri"))
        for i in range(8):
            depo.kisi_ekle(f"Dr. Örnek Kişi {i + 1}")
        pencere = AnaPencere(depo)
        pencere.show()
        app.processEvents()
        if rapor_klasoru:
            pencere.grab().save(os.path.join(rapor_klasoru, "ana-pencere.png"))
            ayarlar = AyarlarPenceresi(depo, pencere)
            ayarlar.show()
            app.processEvents()
            ayarlar.grab().save(os.path.join(rapor_klasoru, "ayarlar.png"))
            ayarlar.close()
        pencere.close()
    return (f"OZ-TEST TAMAM: sürüm {SURUM} | {durum}, {len(cizelge)} vardiya | "
            f"anthropic {anthropic.__version__} | keyring {arka_uc} | "
            f"masaüstü {'var' if os.path.isdir(MASAUSTU) else 'YOK'} | veri {veri_klasoru()}")


def _oz_test_calistir():
    """Pencereli Windows paketinde konsol yoktur; sonuç rapor dosyasına ve çıkış koduna yazılır."""
    i = sys.argv.index("--oz-test")
    klasor = sys.argv[i + 1] if len(sys.argv) > i + 1 else None
    if klasor:
        os.makedirs(klasor, exist_ok=True)
    try:
        sonuc, kod = oz_test(klasor), 0
    except Exception:
        sonuc, kod = "OZ-TEST HATA:\n" + traceback.format_exc(), 1
    if klasor:
        with open(os.path.join(klasor, "oz-test.txt"), "w", encoding="utf-8") as f:
            f.write(sonuc + "\n")
    if sys.stdout:
        print(sonuc)
    sys.exit(kod)


def main():
    if "--oz-test" in sys.argv:
        _oz_test_calistir()
    app = QApplication(sys.argv)
    app.setApplicationName("Nöbet Planlayıcı")
    pencere = AnaPencere()
    pencere.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
