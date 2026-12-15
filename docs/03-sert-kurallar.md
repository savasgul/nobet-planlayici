# 03 — Sert Kurallar (Kısıtlar)

Sert kurallar hiçbir koşulda çiğnenmez. Hepsi birlikte sağlanamıyorsa program
"Çözüm bulunamadı" der ve 1 koduyla çıkar.

## Kural 1 — Her vardiya tam olarak bir kişi

Her gün, her alan için **tam bir** nöbetçi atanır (`AddExactlyOne`).
Boş vardiya ya da aynı vardiyada iki kişi olamaz.

## Kural 2 — İzinli / mazeretli günde nöbet yok

Kişinin izin günlerinde (CLI: `izin_gunleri`; uygulama: Kurallar alanındaki **mazeret**
günleri) hiçbir alanda nöbeti olamaz. (İzin nedeni ayrımı yoktur: yıllık izin, rapor,
kongre hepsi aynı şekilde işlenir; neden saklanmaz.)

## Kural 3 — Yalnızca yetkin olduğu alanlarda nöbet

`alanlar` doluysa kişi yalnızca o alanlara atanabilir. Boşsa dört alanın hepsine.

## Kural 4 — Ay geçişinde dinlenme (önceki nöbet)

Önceki ayın son nöbet tarihi verilmişse, bu tarihle yeni ay içindeki bir nöbet arasında
en az `min_aralik` gün fark olmalıdır.

`min_aralik = 3` iken: 30.11'de nöbet tutan biri 1 ve 2 Aralık'ta tutamaz,
en erken 3 Aralık'ta tutabilir.

Yalnızca **son** nöbet tarihi tutulur; `min_aralik` ≤ önceki ayın son günlerine
kadar uzanıyorsa bu yeterlidir.

## Kural 5 — Nöbetler arası en az aralık (dinlenme kuralı)

Bir kişi, ardışık herhangi bir `min_aralik` günlük pencerede **en fazla 1** nöbet tutar.
Bu, aynı gün iki farklı alanda nöbet tutmayı da engeller.

- Varsayılan `min_aralik = 3` → iki nöbet arasında **en az 2 boş gün**.
  Örnek: 5'inde nöbet tutan en erken 8'inde tutar.
- `--min-aralik 2` → nöbet ertesi 1 gün boş (gün aşırı nöbet mümkün).
- `--min-aralik 1` → yalnızca aynı gün iki nöbet yasak.

Bu kural tüm alanlar için aynıdır; alan bazlı farklı dinlenme yoktur.

## Kural 6 — Sabit nöbetler

`--sabit` dosyasındaki atamalar zorunludur (yalnız CLI). Çözümden önce `on_kontrol`
izinli güne, yetkisiz alana ya da geçersiz alan numarasına denk gelen satırı söyler.

## Kural 7 — Nöbet istenen günler (15.12.2026, kullanıcı kararı: sert)

Uygulamada Kurallar alanında "X 12'de nöbet istiyor" denen gün, kişi o gün **uygun olduğu
alanlardan birine mutlaka** yazılır (alan çözücüye bırakılır). Kodda: `coz` 2c,
`dogrula` "nöbet istediği günde nöbeti yok", `on_kontrol` çakışmaları.

Çözümden önce yakalanan çakışmalar (`on_kontrol`): istenen gün mazeretle ya da önceki ayın
son nöbetine göre dinlenmeyle çakışıyor; aynı kişinin iki istenen günü `min_aralik`'ten
yakın; aynı gün istenen kişi sayısı alan sayısını aşıyor; aynı gün hem isteniyor hem
istenmiyor.

## Ön kontroller (`on_kontrol`)

Çözücü çalışmadan önce, anlaşılır mesajla: alanı olmayan kişi, Kural 7 çakışmaları,
her gün her alan için müsait ve yetkin kişi var mı, toplam kapasite yeterli mi,
sabit nöbet çakışmaları.

## Kapasite sınırı (sonuç olarak çıkan kural)

Kural 5 nedeniyle bir kişi ayda en fazla `ceil(gün_sayısı / min_aralik)` nöbet tutabilir
(31 gün, aralık 3 → 11). Ayda `gün × alan` vardiya olduğundan
(31 × 4 = 124) en az **12 kişi** gerekir; izinler ve alan kısıtlarıyla bu sayı artar.
Örnek veride 16 kişi kullanıldı.

## Bağımsız doğrulama (`dogrula`)

Çözümden sonra şu kontroller modelden bağımsız olarak tekrar yapılır:

- İzinli günde nöbet var mı
- Yetkin olmadığı alanda nöbet var mı
- Aynı kişinin iki nöbeti `min_aralik`'ten yakın mı
- Tüm vardiyalar dolu mu

Hata bulunursa program 2 koduyla çıkar.
15.12.2026'dan beri Kural 4 (önceki ay), Kural 6 (sabitler) ve Kural 7 (istenen günler)
de kontrol edilir.
