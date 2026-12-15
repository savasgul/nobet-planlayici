# 05 — Hafta Sonu, Resmi Tatil ve Özel Günler

## Hafta sonu

Cumartesi ve Pazar (`weekday() >= 5`). Excel'de **yeşil** satır, adalette "ağır gün".

## Sabit resmi tatiller (koda gömülü)

`SABIT_TATILLER` — her yıl aynı tarihte olanlar:

| Tarih | Tatil |
|---|---|
| 1 Ocak | Yılbaşı |
| 23 Nisan | Ulusal Egemenlik ve Çocuk Bayramı |
| 1 Mayıs | Emek ve Dayanışma Günü |
| 19 Mayıs | Atatürk'ü Anma, Gençlik ve Spor Bayramı |
| 15 Temmuz | Demokrasi ve Millî Birlik Günü |
| 30 Ağustos | Zafer Bayramı |
| 29 Ekim | Cumhuriyet Bayramı |

Bu günler otomatik **kırmızı** işaretlenir ve ağır gün sayılır.

## Dini bayramlar (koda gömülü, 2026–2030; 15.12.2026)

`takvim.DINI_BAYRAM_BASLANGIC` — Diyanet İşleri Başkanlığı'nın "Dinî Günler" listelerinden
(vakithesaplama.diyanet.gov.tr) doğrulanmış 1. gün tarihleri:

| Yıl | Ramazan Bayramı (3 gün) | Kurban Bayramı (4 gün) |
|---|---|---|
| 2026 | 20–22 Mart (arife 19 Mart) | 27–30 Mayıs (arife 26 Mayıs) |
| 2027 | 9–11 Mart (arife 8 Mart) | 16–19 Mayıs (arife 15 Mayıs) |
| 2028 | 26–28 Şubat (arife 25 Şubat) | 5–8 Mayıs (arife 4 Mayıs) |
| 2029 | 14–16 Şubat (arife 13 Şubat) | 24–27 Nisan (arife 23 Nisan) |
| 2030 | 4–6 Şubat (arife 3 Şubat) | 13–16 Nisan (arife 12 Nisan) |

Aynı güne iki tatil düşebilir (19 Mayıs 2027 hem Atatürk'ü Anma hem Kurban Bayramı 4. gün;
ipucunda ikisi birlikte yazar, gün bir kez kırmızı sayılır).
Bayram günleri ve **arifeler** otomatik kırmızı işaretlenir (arife öğleden sonra tatildir;
o günün gece nöbeti bayrama denk gelir). Uygulamada her gün tıklanarak kaldırılabilir;
seçim ay bazında saklanır (daha önce elle değiştirilmiş bir ayın kaydı otomatik seçimin
yerine geçer). 2030'dan sonraki yıllar için uygulama günlüğe uyarı yazar; tablo Diyanet'in
yeni listesinden genişletilmelidir. CLI'da `resmi_tatiller` bu günleri de kapsar.

## Elle verilen özel günler (`--ozel`)

Tabloda olmayan yıllar ya da başka özel günler ayın gün numaraları olarak elle verilir:

```bash
--ozel 31          # 31 Aralık (yılbaşı gecesi)
--ozel 19 20 21    # ör. bayram günleri
```

## Renk önceliği

Bir gün hem hafta sonu hem kırmızıysa **kırmızı** gösterilir.

## Eksikler

- 28 Ekim (Cumhuriyet Bayramı arifesi, yarım gün) otomatik değil; elle işaretlenir.
- Yarım gün tatil kavramı yok; arife dahil gün ya ağır ya normal.
- Dini bayram tablosu 2030'da bitiyor; sonrası için Diyanet listesinden eklenmeli.
- Cuma günü (hafta sonuna bağlanan nöbet) ayrı değerlendirilmez.
