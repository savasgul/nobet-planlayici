# 03 — Sert Kurallar (Kısıtlar)

Sert kurallar hiçbir koşulda çiğnenmez. Hepsi birlikte sağlanamıyorsa program
"Çözüm bulunamadı" der ve 1 koduyla çıkar.

## Kural 1 — Her vardiya tam olarak bir kişi

Her gün, her alan için **tam bir** nöbetçi atanır (`AddExactlyOne`).
Boş vardiya ya da aynı vardiyada iki kişi olamaz.

## Kural 2 — İzinli / mazeretli günde nöbet yok

Kişinin izin günlerinde (CLI: `izin_gunleri`; uygulama: Mazeretler alanındaki **mazeret**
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

Uygulamada Mazeretler alanında "X 12'de nöbet istiyor" denen gün, kişi o gün **uygun olduğu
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

---

# Kalıcı kurallar (Ayarlar > Kurallar, 15.12.2026)

Kullanıcının Ayarlar'dan bir kez tanımlayıp açıp kapatabildiği kurallar. Kod:
`nobet/kurallar_kalici.py` (tanım, açıklama, aylık derleme, ön kontrol, bağımsız denetim),
model kısmı `cozucu._kurallari_ekle`. Saklama: `ayarlar.json` → `"kurallar"` listesi.

Her kural **Kesin** (çözücüde kısıt, asla çiğnenmez; `dogrula` denetler, `on_kontrol` erken
uyarır) ya da **Mümkünse** (ihlal başına 200 ceza puanı; karşılanamayanlar günlükte ve
Excel Özet'te listelenir) olabilir. Kuralda adı geçen kişi o ay seçili değilse kural o ay
atlanır ve günlüğe yazılır. Kişi silinince ona başvuran kurallar, alan silinince o alanın
"alan kapalı" kuralları da silinir.

| # | Tür (`tur`) | Anlamı | Varsayılan |
|---|---|---|---|
| K1 | `ayni_gun_olmasin` | İki kişi hiçbir gün birlikte nöbette olmaz (ör. küçük çocuğu olan eşler) | Kesin |
| K2 | `birlikte` | Seçilen günlerde (haftanın günü ve/veya tarih) iki kişi de nöbette; diğer günlerde zorunluluk yok | Mümkünse |
| K3 | `kisi_sinir` | Kişiye özel aylık en az / en çok nöbet | Kesin |
| K4 | `genel_en_cok` | Herkes ayda en çok N nöbet | Kesin |
| K5 | `ardisik_hafta_sonu` | Bir hafta sonu (Cmt/Paz) nöbet tutan ertesi hafta sonu tutmaz; ay geçişinde önceki ay arşivi | Mümkünse |
| K6 | `haftalik_en_cok` | Takvim haftasında (Pzt–Paz) en çok N nöbet; ay başındaki yarım haftada önceki ayın nöbetleri sayılır | Mümkünse |
| K7 | `izne_cikis` | İzin bloğundan hemen önceki tatil/hafta sonu günleri ve ondan önceki son iş günü nöbetsiz | Kesin |
| K8 | `alan_kapali` | Seçilen alan seçilen günlerde nöbetsiz; Excel'de "—" | Her zaman kesin |
| K9 | `orantili` | Hedef nöbet sayısı müsait gün sayısıyla orantılı (bkz. `04`) | Aç/kapa |
| K10 | `birikimli` | Geçmiş ayların toplam / hafta sonu / bayram farkı bu ay dengelenir; mümkünse herkese en az bir hafta sonu/tatil (30–31.12.2026, bkz. `04` Hedef 7) | Aç/kapa, eklenmedikçe kapalı |

**K7 ayrıntısı (kullanıcının anlattığı bölüm alışkanlığı):** İzne pazartesi çıkacak kişi
genellikle perşembe nöbet tutar, cuma nöbet ertesidir; cumartesi ve pazar nöbet yazılmaz.
Yani izin pazartesi başlıyorsa cuma, cumartesi, pazar nöbetsiz; izin çarşamba başlıyorsa
yalnız salı nöbetsiz. Araya kırmızı gün girerse o da atlanır (cuma bayramsa perşembe de
nöbetsiz). İzin günleri Mazeretler alanındaki mazeret günleridir (her mazeret bloğu için
uygulanır). İzinden dönüş günü normal nöbete açıktır; istisna Mazeretler'e yazılır.
Ayın 1'inde başlayan izin için önceki ay bilinmediğinden bir şey yapılmaz.

**Bu aya özel "aynı gün olmasın":** Mazeretler alanına "A ile B aynı gün nöbet
tutmasın" yazılırsa Claude ve yerel ayrıştırıcı bunu tanır (`KuralSonucu.ciftler`), onay
penceresinde gösterir ve o ay K1 gibi **kesin** uygular. Başka türden ilişki/sayı kuralları
Mazeretler'den uygulanmaz; "Ayarlar > Kurallar'dan eklenir" uyarısı verilir.

**Ön kontroller (kesin kurallar için):** K1 iki kişi aynı gün nöbet istiyorsa; K2 seçilen
günde kişilerden biri mazeretli/dinlenmede, seçilen günler en az aralıktan yakın ya da o
gün iki açık alan yok; K3 en az sayısı kişinin kapasitesini aşıyor ya da istenen gün sayısı
en çoktan fazla; K4 istenen günler sınırı aşıyor ya da sınırla toplam vardiya
doldurulamıyor; K5/K6 istenen günler kuralı zaten çiğniyor; K7 istenen gün izin öncesine
denk geliyor; K8 sabit nöbet kapalı alana yazılmış, açık alan sayısı istenen kişiden az.
