"""İşletim sistemine bağlı işler: Masaüstü yolu, dosyayı klasöründe gösterme, sistem adları."""
import subprocess
import sys

from PySide6.QtCore import QStandardPaths

WINDOWS = sys.platform == "win32"

# Windows'ta Masaüstü OneDrive altında olabilir; Qt gerçek yolu sistemden alır.
MASAUSTU = QStandardPaths.writableLocation(QStandardPaths.DesktopLocation)

# API anahtarının saklandığı yerin kullanıcıya görünen adı
ANAHTAR_DEPOSU = "Windows Kimlik Bilgisi Yöneticisi" if WINDOWS else "macOS Anahtar Zinciri"


def dosyayi_goster(yol):
    """Dosyayı Finder'da / Dosya Gezgini'nde seçili gösterir."""
    if WINDOWS:
        # explorer başarıda da 1 döndürür; tırnaklama liste biçiminde bozulduğu için tek dizge
        subprocess.Popen('explorer /select,"{}"'.format(yol.replace("/", "\\")))
    else:
        subprocess.run(["open", "-R", yol], check=False)
