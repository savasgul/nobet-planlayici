"""Nöbet planlayıcı çekirdeği: çözücü, doğrulama, Excel, kurallar ve veri saklama."""

# Pencere başlığında görünür; paketleme betikleri de buradan okur
SURUM = "1.3.2"

VARSAYILAN_ALANLAR = [
    "Merkez Ameliyathane",
    "Kadın Doğum Ameliyathane",
    "ARS 1-2-3 / Genel YBÜ",
    "ARS 5-6-7 YBÜ",
]

# İki nöbet arasındaki en az gün farkı (3 = arada en az 2 boş gün)
VARSAYILAN_MIN_ARALIK = 3
