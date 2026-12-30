# 06 — Çıktı Formatı (Excel)

Varsayılan dosya adı: `nobet_YYYY_AA.xlsx` (`--cikti` ile değiştirilebilir).
Format, kullanıcının elindeki mevcut bir nöbet listesi ekran görüntüsünü taklit eder.

## Sayfa 1 — Çizelge (`AA-YYYY`, ör. `12-2026`)

| A | B | C | D | E |
|---|---|---|---|---|
| TARİH | Merkez Ameliyathane | Kadın Doğum Ameliyathane | ARS 1-2-3 / Genel YBÜ | ARS 5-6-7 YBÜ |
| 1.12.2026 | Ad | Ad | Ad | Ad |

- Başlık satırı: kalın, ortalı, yeşil (`#92D050`), ince siyah kenarlık.
- Tarih sütunu: gerçek tarih değeri, biçim `d.mm.yyyy`, kalın, ortalı.
- Hafta sonu satırları: yeşil (`#92D050`).
- Kırmızı günler: kırmızı (`#FF0000`), hafta sonu renginin önüne geçer.
- Tüm hücrelerde ince kenarlık.
- Sütun genişlikleri: A = 13, diğerleri = 30.
- Bölmeler `B2`'den dondurulur (başlık ve tarih sütunu sabit kalır).

Alan sütunları uygulamada Ayarlar > Alanlar'daki sıradan gelir (alan sayısı değişebilir).

## Sayfa 2 — Özet

Adalet kontrolü için kişi başı tablo:

| Sütun | İçerik |
|---|---|
| Ad | Kişi |
| Toplam | Aylık nöbet sayısı |
| Hafta sonu / tatil | Ağır gün nöbet sayısı |
| (4 alan sütunu) | Her alandaki nöbet sayısı |
| Nöbet günleri | Gün numaraları, virgülle (ör. `2, 9, 14, 17`) |
| İstenmeyen günde nöbet | Kişinin istemediği halde nöbet yazılan günler (15.12.2026'da eklendi; boşsa hepsi karşılandı) |

Tablonun altında (kalıcı kurallar varsa, 15.12.2026):
- **Uygulanan kurallar:** o ay uygulanan her kuralın cümlesi; seçili olmadığı için
  uygulanmayanlar da not olarak yazılır.
- **Karşılanamayan 'mümkünse' kurallar:** ihlal edilen yumuşak kurallar ve ayrıntısı,
  ya da "Hepsi karşılandı."

Çizelge sayfasında kapalı alan-gün hücreleri (Ayarlar > Kurallar > Alan kapalı) **"—"**
yazar; arşive ve yıllık sayıma girmez, içe aktarmada da atlanır.

## Sayfa 3 — Birikimli denge (yalnız K10 açıksa, 30.12.2026)

Seçilen her ölçüt (toplam, hafta sonu, bayram/tatil) için kişi başı dört sütun: önceki fark,
bu ay tutulan, beklenen, kalan fark. Artı = payından fazla, eksi = az tutmuş; "—" = geçmişi
yok ya da dengelemeye girmiyor.

## Konsol çıktısı

```
16 kişi, 31 gün, 4 alan -> 124 vardiya
Çözüm: FEASIBLE | kişi başı nöbet: en az 7, en çok 8
Kaydedildi: nobet_2026_12.xlsx
```

## Çıkış kodları

| Kod | Anlamı |
|---|---|
| 0 | Başarılı |
| 1 | Çözüm bulunamadı (kurallar birlikte sağlanamıyor) |
| 2 | Çözüm bulundu ama bağımsız doğrulamadan geçemedi |
| (Python hatası) | Girdi dosyası hatalı (ör. tanımsız kişi, bozuk tarih) |

## Yıllık döküm

Uygulamanın "Yıllık çizelge" çıktısı (`nobet_yillik_YYYY.xlsx`) için bkz. `12-masaustu-uygulamasi.md`.
