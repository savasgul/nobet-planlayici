# 04 — Adalet Hedefleri (Yumuşak Kurallar)

Sert kuralları sağlayan çözümler arasından, aşağıdaki ağırlıklı toplamı **en küçük**
olan seçilir. Her hedef bir "yayılım"dır: ilgili sayının kişiler arasındaki
**en büyük – en küçük** farkı.

```
hedef = 100 × yayılım(toplam nöbet)
      +  40 × yayılım(ağır gün nöbeti)
      +   1 × Σ_kişi yayılım(kişinin alanlar arası dağılımı)
      + 200 × (istenmeyen günde yazılan nöbet sayısı)
```

Ağırlıklar `nobet/cozucu.py` başındaki `AGIRLIK_*` sabitleridir.

## Hedef 4 — Nöbet istenmeyen günler (ağırlık 200, 15.12.2026)

Mazeretler alanında "X hafta sonları istemiyor" gibi yazılan günler yumuşak kuraldır:
her ihlal 200 puan cezadır, yani toplam eşitlikte 1 birimlik bozulmadan (100) daha
pahalıdır; ancak sert kurallar ve kapasite gerektirirse yazılabilir. Karşılanamayanlar
uygulama günlüğünde ve Excel Özet sayfasındaki "İstenmeyen günde nöbet" sütununda
gösterilir.

## Hedef 1 — Toplam nöbet eşitliği (ağırlık 100)

Herkesin aylık nöbet sayısı birbirine olabildiğince yakın olsun.
124 vardiya / 16 kişi → ideal 7–8.

**Not:** İzin günü sayısı dikkate alınmaz. 10 gün izinli biri de diğerleriyle aynı
sayıya çekilmeye çalışılır (çoğu bölüm bunu orantılı ister; bkz. `11-ek-kural-onerileri.md`).

## Hedef 2 — Ağır gün eşitliği (ağırlık 40)

"Ağır gün" = hafta sonu (Cumartesi, Pazar) ∪ kırmızı günler (resmi tatil + `--ozel`).
Bu günlerde tutulan nöbet sayısı kişiler arasında eşit olsun.

Tüm ağır günler aynı değerdedir: Cumartesi = Pazar = Yılbaşı = Bayram.

## Hedef 3 — Alan rotasyonu (ağırlık 1, kişi başına)

Her kişi, yetkin olduğu alanlar arasında eşit sayıda nöbet tutsun
(ör. 8 nöbet, 4 alan → her alanda 2). Tek alanlı kişiler için hesaplanmaz.

## Ağırlıkların anlamı

Öncelik sırası: **toplam eşitlik > ağır gün eşitliği > alan rotasyonu**.
Toplamda 1 birimlik iyileşme, ağır günde 2 birimlik bozulmaya değer (100 > 2×40).
Ağırlıklar kodda sabittir; CLI'dan ve uygulamadan değiştirilemez.

## Çözücü ayarları

| Ayar | Değer | Not |
|---|---|---|
| `max_time_in_seconds` | 30 (`--sure`) | Süre dolunca en iyi bulunan çözüm döner |
| `num_workers` | 8 | Paralel arama; sonucu deterministik olmaktan çıkarır |
| `random_seed` | 1 (`--seed`) | Farklı çizelge için değiştirilir |

Durum `OPTIMAL` ise hedef kanıtlanmış en iyi değerdir; `FEASIBLE` ise geçerli ama
en iyi olduğu kanıtlanamamış bir çözümdür. Aralık 2026 örneğinde `FEASIBLE` alındı.

## Hedef 5 — Orantılı adalet (Ayarlar > Kurallar > K9, 15.12.2026)

Açıkken Hedef 1'in (toplam eşitliği) yerine geçer. Kişinin o ayki müsait gün sayısı
`m_k` = ay gün sayısı − (mazeret + ay geçişi dinlenmesi + kesin izne çıkış günleri);
hedef nöbet = toplam vardiya × m_k / Σm. Sapma onda bir nöbet biriminde ölçülür;
amaç `20 × en büyük sapma + toplam sapma` (1 nöbetlik en büyük sapma ≈ 200 puan).
Ağır gün eşitliği (Hedef 2) değişmez.

## Hedef 6 — "Mümkünse" kalıcı kurallar (ağırlık 200)

Ayarlar > Kurallar'da "Mümkünse" işaretli her kuralın her ihlali (`AGIRLIK_KURAL`):
aynı gün birlikte nöbet, birlikte olunması gereken günde birlikte olmama, sınırı aşan
her nöbet, üst üste hafta sonu, izin öncesi nöbet. İstenmeyen gün cezasıyla aynı
ağırlıktadır. Karşılanamayanlar günlükte ve Excel Özet'in altında listelenir.
