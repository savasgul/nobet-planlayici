# 01 — Genel Bakış

## Amaç

Bir anestezi/yoğun bakım bölümü için aylık doktor nöbet çizelgesini otomatik hazırlamak:
her gün, her alana tam bir doktor atanır; izinlere, alan yetkinliklerine ve dinlenme
kuralına uyulur; nöbet yükü kişiler arasında olabildiğince eşit dağıtılır.

## Nöbet alanları (sütunlar)

Sıra önemlidir; kullanıcı tarafındaki alan numarası bu sıradan gelir.

| No | Alan |
|---|---|
| 1 | Merkez Ameliyathane |
| 2 | Kadın Doğum Ameliyathane |
| 3 | ARS 1-2-3 / Genel YBÜ |
| 4 | ARS 5-6-7 YBÜ |

Kodda `ALANLAR` listesi. Alan sayısı değişirse CSV'deki alan numarası aralığı ve Excel
sütunları otomatik uyum sağlar.

## Varsayılan nöbet tipi

Kodda açıkça yazmasa da model şunu varsayar:

- Her alan için günde **tek vardiya** vardır (pratikte 24 saatlik nöbet).
- Her vardiyaya **tek kişi** atanır.
- Gündüz/gece ayrımı, icap nöbeti, yarım nöbet gibi kavramlar yoktur.

## Mimari (ilk sürüm, tek dosya)

> 15.12.2026'dan beri kod `nobet/` paketine bölündü ve bir masaüstü arayüzü eklendi;
> fonksiyonlar aynı adlarla modüllerde duruyor. Güncel yapı: `CLAUDE.md` ve `12-masaustu-uygulamasi.md`.

```
CSV girdileri ──► personel_oku / sabit_oku ──► coz (CP-SAT modeli)
                                                   │
                                                   ▼
                                     dogrula (bağımsız kontrol)
                                                   │
                                                   ▼
                                     excel_yaz (çizelge + Özet)
```

| Fonksiyon | Görevi |
|---|---|
| `sayilari_ayikla` | `"3 4 10-12"` gibi metni sayı kümesine çevirir |
| `tarih_oku` | Üç farklı tarih biçimini okur |
| `personel_oku` | Personel CSV'sini kişi sözlüklerine çevirir |
| `sabit_oku` | Önceden belirlenmiş nöbetleri `{(gün, alan): kişi}` olarak okur |
| `coz` | Optimizasyon modelini kurar ve çözer |
| `dogrula` | Çözümü modelden bağımsız olarak yeniden kontrol eder |
| `excel_yaz` | Excel dosyasını üretir |
| `main` | CLI parametreleri, tatil günleri, akış |

## Bağımlılıklar

- `ortools` (CP-SAT çözücü)
- `openpyxl` (Excel yazma)
- Standart kütüphane: `argparse`, `calendar`, `csv`, `re`, `datetime`

## Karar değişkeni

`x[k, g, a]` — k. kişi, g. gün, a. alanda nöbetçi mi (0/1).
Boyut: kişi × gün × alan (16 × 31 × 4 = 1984 değişken örnek veride).
