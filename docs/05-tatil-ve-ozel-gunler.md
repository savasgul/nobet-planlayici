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

## Elle verilen özel günler (`--ozel`)

Ramazan ve Kurban Bayramı her yıl değiştiği için koda gömülü değildir; ayın gün
numaraları olarak elle verilir:

```bash
--ozel 31          # 31 Aralık (yılbaşı gecesi)
--ozel 19 20 21    # ör. bayram günleri
```

## Renk önceliği

Bir gün hem hafta sonu hem kırmızıysa **kırmızı** gösterilir.

## Eksikler

- 28 Ekim (Cumhuriyet Bayramı arifesi, yarım gün) ve dini bayram arifeleri yok.
- Yarım gün tatil kavramı yok; gün ya ağır ya normal.
- Dini bayram tarihleri her yıl elle girilmeli; yıllık tatil takvimi dosyası yok.
- Cuma günü (hafta sonuna bağlanan nöbet) ayrı değerlendirilmez.
