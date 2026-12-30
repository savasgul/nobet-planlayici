# 08 — Bilinen Sınırlamalar ve Açıklar

Kod incelenirken fark edilenler. Masaüstü uygulamasına geçerken düzeltilmesi önerilir.
Öncelik: **Y** = yüksek, **O** = orta, **D** = düşük. ✅ = 15.12.2026'da düzeltildi (bkz. `12`).

## Girdi ve doğrulama

| # | Öncelik | Sorun | Etkisi |
|---|---|---|---|
| 1 | Y | Çözümsüz durumda **hangi kuralın** çeliştiği söylenmiyor | Kullanıcı neyi gevşeteceğini bilemiyor | ✅ kısmen: `on_kontrol` sık çelişkileri adıyla söyler; CP-SAT çekirdek analizi yok
| 2 | Y | Sabit nöbet izinli güne/yetkisiz alana/aralık kuralına çarparsa önceden uyarı yok | Sadece "çözüm yok" görülür | ✅
| 3 | O | Sabit dosyada alan numarası 1–4 dışındaysa `KeyError` | Anlaşılmaz hata | ✅
| 4 | O | Aynı isimde iki kişi kontrol edilmiyor; sabit dosyada sonuncusu eşleşir | Yanlış kişiye sabit nöbet |
| 5 | O | Aynı gün+alan için iki sabit satır varsa sonuncusu sessizce kazanır | Veri kaybı |
| 6 | O | Ters aralık (`12-10`) sessizce boş; ay dışı izin günleri sessizce atılıyor | Girilen izin uygulanmaz, fark edilmez |
| 7 | O | Sütun adları büyük/küçük harf duyarlı (`Ad` ≠ `ad`) | "Kimse bulunamadı" hatası |
| 8 | D | Sayı olmayan değerlerde Python yığın izi çıkıyor | Kullanıcı dostu değil |
| 9 | O | Çözümden önce kapasite kontrolü yok (kişi × uygun gün yeterli mi) | Boşuna 30 sn bekleme | ✅

## Model

| # | Öncelik | Sorun |
|---|---|---|
| 10 | Y | Toplam nöbet eşitliği izin günlerini hesaba katmıyor (izinli kişi de aynı sayıya zorlanıyor) — ✅ K9 açılırsa |
| 11 | O | Tüm ağır günler eşit ağırlıkta (bayram = sıradan Cumartesi) |
| 12 | O | Ağırlıklar (100/40/1) kodda sabit, ayarlanamıyor |
| 13 | O | Aylar arası adalet yok: her ay sıfırdan başlıyor (geçen ay 3 hafta sonu tutan bu ay da 3 tutabilir) — ✅ K10 açılırsa (30.12.2026) |
| 14 | D | Nöbetlerin ay içine yayılması hedeflenmiyor (ilk yarıda yığılma olabilir) |
| 15 | D | Hafta içi gün dağılımı (herkes Cuma tutmasın) hedeflenmiyor |

## Doğrulama (`dogrula`)

| # | Öncelik | Sorun |
|---|---|---|
| 16 | O | Önceki ay nöbetine göre aralık kuralı kontrol edilmiyor | ✅
| 17 | O | Sabit nöbetlere uyulduğu kontrol edilmiyor | ✅

## Çıktı

| # | Öncelik | Sorun |
|---|---|---|
| 18 | D | Sütun harfi `chr(64 + j)` ile üretiliyor; 26'dan fazla sütunda bozulur (`get_column_letter` kullanılmalı) | ✅
| 19 | D | Çıktı dosyası Excel'de açıkken yazma hatası anlaşılır biçimde yakalanmıyor | ✅ (CLI ve uygulamada anlaşılır mesaj)
| 20 | D | Sonraki ay için `onceki_nobet` değerleri otomatik üretilmiyor; elle girilmeli | ✅ (uygulama arşivden hesaplar)

## Diğer

- Çözüm deterministik değil (`num_workers = 8`); aynı girdiden farklı çizelge çıkabilir.
  Tekrarlanabilirlik gerekiyorsa `num_workers = 1` + sabit seed.
- Kullanıcının taklit edilen Excel ekran görüntüsü bu klasörde yok.
