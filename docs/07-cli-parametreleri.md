# 07 — Komut Satırı Parametreleri

| Parametre | Zorunlu | Varsayılan | Açıklama |
|---|---|---|---|
| `--yil` | Evet | — | Planlanan yıl |
| `--ay` | Evet | — | Planlanan ay (1–12) |
| `--personel` | Evet | — | Personel CSV yolu |
| `--cikti` | Hayır | `nobet_YYYY_AA.xlsx` | Çıktı Excel yolu |
| `--ozel` | Hayır | yok | Kırmızı işaretlenecek gün numaraları (boşlukla) |
| `--min-aralik` | Hayır | 3 | İki nöbet arası en az gün farkı |
| `--sabit` | Hayır | yok | Sabit nöbet CSV yolu |
| `--sure` | Hayır | 30 | Çözücü süre sınırı (saniye) |
| `--seed` | Hayır | 1 | Rastgelelik tohumu; farklı çizelge için değiştirilir |

## Örnekler

```bash
# Temel kullanım
python3 nobet_planlayici.py --yil 2026 --ay 12 --personel personel.csv

# Özel gün, sabit nöbet, daha uzun arama
python3 nobet_planlayici.py --yil 2026 --ay 12 --personel personel.csv \
  --sabit sabit.csv --ozel 31 --sure 120

# Beğenilmeyen çizelge yerine alternatif
python3 nobet_planlayici.py --yil 2026 --ay 12 --personel personel.csv --seed 7

# Gün aşırı nöbete izin ver (kişi sayısı azken)
python3 nobet_planlayici.py --yil 2026 --ay 12 --personel personel.csv --min-aralik 2
```

## Dikkat

- `--sabit` verildiğinde içindeki isimler personel dosyasında yoksa program durur.
- Aynı `--seed` ile bile sonuç her çalıştırmada aynı olmayabilir (8 paralel işçi).
