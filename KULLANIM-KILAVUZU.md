# Nöbet Planlayıcı — Kullanım Kılavuzu

Bu kılavuz uygulamayı kullanacak kişiler içindir; programlama bilgisi gerekmez.

![Ana pencere](docs/gorseller/ana-pencere.png)

---

## 1. Kurulum

### Mac

1. `NobetPlanlayici.dmg` dosyasını çift tıklayıp açın.
2. Açılan pencerede **Nobet Planlayici** simgesini yanındaki **Applications** (Uygulamalar)
   klasörüne sürükleyin.
3. **İlk açılış:** Uygulamayı açmayı deneyin; macOS engellerse **Sistem Ayarları → Gizlilik ve
   Güvenlik** bölümünün altındaki **Yine de Aç**'a basın ve Mac parolanızı girin.
   (macOS 14 ve öncesinde: simgeye sağ tıklayın → Aç → Aç.)
   (Uygulama Apple'ın ücretli geliştirici imzasını taşımadığı için macOS bir kez uyarır.
   Bu işlem yalnızca ilk seferde gerekir; sonra normal çift tıklamayla açılır.)
4. Masaüstüne kayıt izni sorulursa **İzin Ver** deyin; Excel dosyaları Masaüstü'ne kaydedilir.

> **Uyumluluk:** Hazır paket Apple Silicon (M1, M2, M3, M4…) işlemcili Mac'lerde çalışır.
> Intel işlemcili bir Mac için paketin o Mac'te yeniden hazırlanması gerekir
> (bkz. README, "Geliştirme").

### Windows
1. `NobetPlanlayici-Kurulum.exe` dosyasını çift tıklayın ve adımları izleyin.
2. **"Windows kişisel bilgisayarınızı korudu"** uyarısı çıkarsa **Ek bilgi → Yine de çalıştır**
   deyin (uygulama ücretli yayımcı imzası taşımaz; yalnız ilk seferde çıkar).
3. Kurulum yalnız sizin kullanıcınıza yapılır, yönetici parolası istemez. Kurum bilgisayarında
   program kurulumu engelliyse bilgi işlem biriminden izin isteyin.
4. Güncellerken yeni kurulum dosyasını çalıştırmanız yeterlidir; verileriniz korunur.

> **Uyumluluk:** 64 bit Windows 10 (1809 ve sonrası) ve Windows 11.

---

## 2. İlk ayarlar (bir kez)

Sağ üstteki **Ayarlar…** düğmesine basın.

### 2.1 Kişiler
- **Kişi ekle:** ad soyad yazın (ör. `Dr. Ayşe Kara`).
- Sağ tarafta kişinin **tutabildiği alanları** işaretleyin. Varsayılan olarak hepsi işaretlidir.
- **Önceki ay son nöbet** (isteğe bağlı): Uygulamayı ilk kez kullanıyorsanız, kişinin bir
  önceki ayda tuttuğu son nöbetin tarihini yazın (ör. `28.11.2026`). Böylece ay başında
  dinlenme süresine uyulur. Sonraki aylarda uygulama bunu kendisi hesaplar.
- **CSV'den içe aktar:** Elinizde `ad;izin_gunleri;alanlar;onceki_nobet` başlıklı bir liste
  varsa kişileri topluca ekler (izin sütunu alınmaz; izinleri Mazeretler alanına yazın).
- **Sil:** Kişiyi listeden çıkarır. Geçmiş aylardaki nöbetleri yıllık dökümde kalır.

### 2.2 Alanlar
- Varsayılan 4 alan: Merkez Ameliyathane, Kadın Doğum Ameliyathane, ARS 1-2-3 / Genel YBÜ,
  ARS 5-6-7 YBÜ.
- **Alan ekle / Yeniden adlandır / Sil / Yukarı / Aşağı.** Buradaki sıra Excel'deki sütun
  sırasıdır.
- Yeni eklenen alan herkese açılır; tutamayacak kişilerin işaretini Kişiler sekmesinden
  kaldırın.

### 2.3 Genel
- **İki nöbet arası en az gün farkı:** `3` = iki nöbet arasında en az 2 boş gün
  (5'inde tutan en erken 8'inde tutar). Kişi sayısı azsa `2` yapılabilir.
- **Çözücü süre sınırı:** Çizelge hesaplaması için ayrılan süre (varsayılan 30 sn).
- **Claude modeli / Effort:** Mazeretleri yorumlayan yapay zekâ ayarı. Varsayılanlar
  (`claude-opus-5-5`, `high`) önerilir.
- **Claude API anahtarı:** Anthropic'ten aldığınız anahtarı (`sk-ant-…`) yapıştırıp
  **Anahtarı kaydet**'e basın. Anahtar bilgisayarın güvenli deposunda saklanır
  (Mac: Anahtar Zinciri, Windows: Kimlik Bilgisi Yöneticisi).
  Anahtar olmadan da uygulama çalışır; o zaman mazeretler basit bir yerel yöntemle okunur
  (bkz. 4.3).

### 2.4 Kurallar (her ay kendiliğinden uygulanan)
Bölümünüzün aydan aya değişmeyen kuralları buraya **bir kez** girilir; her çizelgede
kendiliğinden uygulanır. Kod ya da yeniden kurulum gerekmez.

- **Kural ekle…** → kural türünü seçin, istenen bilgileri doldurun, **Tamam**.
- Listede bir kurala çift tıklayarak ya da **Düzenle…** ile değiştirin; **Sil** ile silin.
- Kuralın başındaki kutucuğu kaldırırsanız kural silinmeden **geçici olarak kapanır**.
- Her kural **Kesin** (asla çiğnenmez) ya da **Mümkünse** (uyulmaya çalışılır, uyulamazsa
  günlükte ve Excel'in Özet sayfasında yazılır) olabilir.

| Kural türü | Örnek | Varsayılan |
|---|---|---|
| İki kişi aynı gün nöbet tutmasın | Küçük çocuğu olan eşler | Kesin |
| İki kişi belirli günlerde birlikte nöbet tutsun | Yeni asistan ile kıdemli, her salı | Mümkünse |
| Kişiye özel aylık en az / en çok nöbet | Bölüm başkanı ayda en çok 4 | Kesin |
| Herkes için aylık en çok nöbet | Kimse ayda 9'dan fazla tutmasın | Kesin |
| Üst üste iki hafta sonu nöbet olmasın | Ay geçişinde önceki aya da bakılır | Mümkünse |
| Bir haftada (Pzt–Paz) en çok N nöbet | Haftada en çok 2 | Mümkünse |
| İzne çıkış | İzin pazartesi başlıyorsa cuma, cumartesi, pazar nöbet yazılmaz (perşembe nöbetinin ertesi izne çıkılır); izin çarşamba başlıyorsa salı yazılmaz | Kesin |
| Alan belirli günlerde kapalı | Kadın Doğum ameliyathanesi pazarları nöbetsiz; Excel'de “—” | Her zaman kesin |
| Nöbet sayısı müsait gün sayısıyla orantılı | Çok izinli kişiye daha az nöbet düşer | Aç / kapa |
| Birikimli adalet | Geçen aylarda az hafta sonu tutan bu ay biraz fazla, çok tutan biraz az tutar | Aç / kapa |

Notlar:
- İzne çıkış kuralı izin günlerini o ayın Mazeretler alanından alır. İzinden dönüş günü
  normal nöbete açıktır; istisna varsa Mazeretler'e yazın.
- Kuralda adı geçen kişi o ay nöbete dahil değilse kural o ay atlanır ve günlükte belirtilir.
- Bir kişiyi silerseniz onu içeren kurallar da silinir (uygulama önce sorar).
- Ana ekranın sağ üstünde **"Etkin kurallar: N"** yazar.
- Listede olmayan yeni bir kural *türü* gerekirse proje klasöründe Claude Code ile eklenir.

**Birikimli adalet** (eklemediğiniz sürece kapalıdır):
- **Geriye bakış:** son 6 ay (önerilen), son 12 ay ya da bu takvim yılı. Geçmiş, arşivdeki
  aylardan okunur; arşivde olmayan eski ayları önce "Eski Excel içe aktar…" ile ekleyin.
- **Dengelenecekler:** toplam, hafta sonu, bayram/tatil. Hafta sonu ya da bayram seçiliyse
  geçmişte çok tutan da mümkünse en az bir hafta sonu/tatil nöbeti alır; yazılamayan olursa
  günlükte ve Excel Özet'te adı belirtilir (kişiye özel sınırı olanlar bunun dışındadır).
- **Bir ayda en çok fark:** 1 ise kimse yalnız geçmiş yüzünden bir ayda yaklaşık 1 nöbetten
  fazla ya da az almaz; büyük farklar birkaç aya yayılır.
- **Hesaba katılmasın:** doğum izni, uzun rapor gibi nedenlerle bir ayı sayılmayacak kişiyi
  ve ayı ekleyin. Uygulamada oluşturulan aylarda mazeret günleri zaten kendiliğinden düşülür;
  içe aktarılan eski aylarda bu bilgi yoktur.
- Kişinin adı arşivde ve Ayarlar'da aynı yazılmış olmalıdır; geçmişi bulunamayanlar günlükte
  yazılır.
- Excel'e **"Birikimli denge"** sayfası eklenir: önceki fark, bu ay, beklenen, kalan fark.

**Kaydet** ile çıkın.

---

## 3. Aylık çizelge hazırlama

### Adım 1 — Ay ve yıl
Sol üstten **Ay** ve **Yıl**'ı seçin. Açılışta gelecek ay seçili gelir.

### Adım 2 — Nöbete dahil olanlar
Soldaki listede o ay nöbet tutacak kişileri işaretleyin (**Tümünü seç / Hiçbiri**).
İşareti kaldırılan kişi o ay hiç nöbet almaz. Seçim bir sonraki açılışta hatırlanır.

### Adım 3 — Özel / kırmızı günler
Ortadaki takvimde bayram ve tatil günlerine tıklayın (kırmızı olur).
- Sabit resmi tatiller (1 Ocak, 23 Nisan, 1 Mayıs, 19 Mayıs, 15 Temmuz, 30 Ağustos,
  29 Ekim) kendiliğinden seçilidir.
- **Ramazan ve Kurban Bayramı** (arife günleri dahil) 2026–2030 yılları için Diyanet
  takviminden kendiliğinden seçilidir. Arife yarım gün tatil olduğu için işaretlidir;
  istemezseniz tıklayıp kaldırın. Bir günün üzerine gelince adı görünür (ör. 19 Mayıs 2027:
  "Atatürk'ü Anma, Gençlik ve Spor Bayramı + Kurban Bayramı 4. gün").
- 2030'dan sonraki yıllarda bayramları elle işaretleyin (uygulama günlükte hatırlatır).
- 28 Ekim (yarım gün) ve 31 Aralık gibi günleri isterseniz elle işaretleyin.
- Kırmızı günler Excel'de kırmızı görünür, hafta sonlarıyla birlikte "ağır gün" sayılıp
  kişiler arasında eşit dağıtılmaya çalışılır ve yıllık dökümde "Bayram" sütununa yazılır.

### Adım 4 — Mazeretler
Sağdaki kutuya o ayın isteklerini **normal cümlelerle** yazın. Örnekler:

```
Dr. Ayşe Kara 3-5 arası mazeretli, 12'de nöbet istiyor.
Burak Öztürk hafta sonları nöbet istemiyor.
Cemre Aydın 24'ünden 26'sına kadar kongrede; 31'inde tutmak istemiyor.
İlker Şen ayın 20'sinde nöbet istiyor, cumaları mümkünse olmasın.
```

Üç tür kayıt vardır:

| Tür | Ne demek | Örnek ifadeler | Uygulama nasıl davranır |
|---|---|---|---|
| **Mazeret** | O gün nöbet tutamaz | mazeretli, izinli, raporlu, kongrede, yok, gelemez | **Kesin**: o gün asla yazılmaz |
| **Nöbet istenen** | O gün nöbet tutmak istiyor | istiyor, tutmak istiyor, yazılsın | **Kesin**: o gün mutlaka bir alana yazılır |
| **Nöbet istenmeyen** | Tercihen o gün olmasın | istemiyor, mümkünse olmasın | **Mümkün olduğunca** uyulur; uyulamazsa raporlanır |

İpuçları:
- Kişi adını Ayarlar'daki gibi yazın. Yalnız ad ya da soyad da olur ("Burak", "Öztürk"),
  yeter ki listede başka biriyle karışmasın.
- "hafta sonları", "cumaları", "ayın ilk haftası", "yılbaşı gecesi" gibi ifadeler anlaşılır.
- **Mazeretin nedenini (rapor, gebelik vb.) yazmayın**, yalnızca günler yeterlidir.
- Metin her ay için ayrı saklanır; ay değiştirince o ayın metni gelir.
- Yalnız bu aya özel bir **"aynı gün olmasın"** gerekiyorsa buraya da yazabilirsiniz:
  `Murat Çetin ile Nihan Acar bu ay aynı gün nöbet tutmasın`. Onay penceresinde ayrı bir
  tabloda görünür ve o ay kesin uygulanır. Kalıcı olanları Ayarlar > Kurallar'a girin;
  başka türden kurallar (sayı sınırı, birlikte nöbet vb.) bu alandan uygulanmaz.

### Adım 5 — Mazeretleri yorumla ve onayla
**Mazeretleri yorumla**'ya basın. Birkaç saniye içinde bir onay penceresi açılır:
- Tabloda her kişi için mazeret / nöbet istenen / istenmeyen günler görünür.
- Hücreleri düzeltebilirsiniz: günleri `3-5 12` biçiminde yazın (3, 4, 5 ve 12).
- **Satır ekle / Seçili satırı sil** ile kayıt ekleyip çıkarabilirsiniz.
- Üstteki **"Dikkat edilmesi gerekenler"** listesini okuyun: anlaşılamayan cümleler,
  listede olmayan isimler, başka aya ait tarihler burada yazar.
- Doğruysa **Onayla**. Kutunun altında yeşil "✓ Onaylandı" yazısı görünür.

Metni sonradan değiştirirseniz yeniden yorumlamanız gerekir (uygulama uyarır).
Mazeret yazmak zorunlu değildir; kutu boşsa yalnızca temel kurallar uygulanır.

### Adım 6 — Çizelge oluştur
**Çizelge oluştur**'a basın. İlerleme çubuğu ayarlardaki süreye göre %0'dan
%100'e dolar; en iyi çizelge erken bulunursa doğrudan %100 olur. **İptal** o ana kadar bulunan en iyi çizelgeyi kullanır.

Bitince:
- Excel dosyası **Masaüstü'ne** `nobet_2026_12.xlsx` gibi bir adla kaydedilir ve klasöründe
  gösterilir. Aynı adda dosya varsa `_2`, `_3` eklenir; eskisi silinmez.
- Alttaki günlükte kişi başı en az / en çok nöbet sayısı, uygulanan kurallar,
  karşılanamayan "istenmeyen gün" istekleri ve karşılanamayan "mümkünse" kurallar yazar.

**Beğenmediniz mi?** **Varyasyon** numarasını değiştirip (ör. 2) tekrar oluşturun; aynı
kurallarla farklı bir dağılım gelir.

---

## 4. Excel dosyası

**1. sayfa (ör. `12-2026`):** Tarih ve her alan için nöbetçi. Hafta sonları yeşil, kırmızı
günler kırmızı. Kapalı alan-günlerde “—” yazar.

**2. sayfa "Özet":** Kişi başına toplam nöbet, hafta sonu/tatil nöbeti, alan dağılımı,
nöbet günleri ve "İstenmeyen günde nöbet" (karşılanamayan istekler). Tablonun altında
o ay uygulanan kurallar ve karşılanamayan "mümkünse" kurallar listelenir.

### Kurallar neye göre?

Kesin kurallar (hiç çiğnenmez):
- Her gün her alanda tam bir nöbetçi.
- Mazeretli günde nöbet yok; kişi yalnızca yetkin olduğu alanlara yazılır.
- İki nöbet arasında en az ayarlanan gün kadar fark (ay geçişi dahil).
- Nöbet istenen günde mutlaka nöbet.
- Ayarlar > Kurallar'daki "Kesin" kurallar.

Bunlara uyan çizelgeler arasından en adili seçilir: toplam nöbet sayıları birbirine yakın,
hafta sonu/bayram nöbetleri eşit, herkes alanları arasında dönüşümlü; istenmeyen günlerden
olabildiğince kaçınılır.

---

## 5. Yıllık çizelge (geriye dönük tarama)

**Yıllık çizelge…** → yılı seçin. Masaüstüne `nobet_yillik_2027.xlsx` kaydedilir:

- **Yıllık 2027:** Her kişi için her ay *Hafta içi / Hafta sonu / Bayram / Toplam*
  (ör. Dr. Ali, Ocak 2027: 5 / 2 / 2 / 9) ve yıl toplamı.
- **Ayrıntı:** Filtrelenebilir liste ve alan bazında sayılar.
- **Yıl Toplamı:** Kişi başı yıllık toplamlar.
- **Bilgi:** Hangi ayların arşivde olduğu.

Bir gün yalnızca bir türde sayılır: bayram/tatil > hafta sonu > hafta içi
(ör. Cumartesiye denk gelen bayram "Bayram" sayılır).

Yalnızca **arşivdeki** aylar sayılır. Uygulamada oluşturulan her ay otomatik arşivlenir.
Bir ayı yeniden oluşturursanız arşivde son oluşturulan geçerli olur (uygulama sorar).

### Eski aylık Excel'leri ekleme
Uygulamadan önce hazırlanmış çizelgeler için **Eski Excel içe aktar…** → bir ya da birden
fazla `.xlsx` seçin. Dosyanın ilk sayfası şu düzende olmalıdır: A1 hücresinde `TARİH`,
yanında alan adları, altında tarih + nöbetçi adları. Kırmızı boyalı tarihler bayram sayılır.

---

## 6. Sorun çözme

| Durum | Ne yapmalı |
|---|---|
| "Çözüm mümkün değil, önce şunlar düzeltilmeli" | Mesaj hangi kişi ve günde sorun olduğunu söyler (ör. aynı gün hem mazeret hem istek, bir günde yeterli kişi yok). Kuralı ya da kişi seçimini düzeltin. |
| "Çözüm bulunamadı (INFEASIBLE)" | Kurallar birlikte sağlanamıyor: mazeretleri, istenen günleri ya da alan kısıtlarını gevşetin; kişi ekleyin veya en az gün farkını 2 yapın. Ayarlar > Kurallar'daki bir kesin kuralı "Mümkünse" yapmak ya da geçici kapatmak da işe yarar. |
| "Bu ay uygulanmadı: … nöbete dahil değil" | Kuralda adı geçen kişi bu ay seçili değil; bilgi amaçlıdır. |
| "Çözüm bulunamadı (UNKNOWN)" | Süre yetmedi: Ayarlar > Genel'den süreyi artırın (ör. 120 sn). |
| "API anahtarı yok" uyarısı | Anahtar her bilgisayarda ayrı kaydedilir. Ayarlar > Genel'den anahtarı girin ya da yerel ayrıştırıcıyla devam edin. |
| "Claude ile yorumlanamadı" | Mesaj nedeni söyler (bağlantı, geçersiz anahtar, biten kredi); uygulama yerel ayrıştırıcıyı önerir. |
| Mac, "Anahtar Zinciri" için parola istiyor | Yeni sürüm kurulunca bir kez sorulur (kayıtlı API anahtarını okumak için). Mac parolanızı yazıp **Her Zaman İzin Ver**'e basın; aynı sürümde bir daha sorulmaz. |
| Excel kaydedilemedi | Aynı adlı dosya Excel'de açık olabilir; kapatıp tekrar deneyin. |
| Bir kişinin adı onay tablosunda yok | Adı Ayarlar'daki yazılışıyla, ya da adı + soyadıyla yazın. |

### Yerel ayrıştırıcı (anahtar ya da internet yokken)
Basit kurallarla çalışır. Her satıra bir kişi yazın:

```
Ayşe Kara: mazeret 3-5; ister 12; istemez 20 25
Burak Öztürk hafta sonları istemiyor
```

Anahtar sözcükler: *mazeret / izin / rapor / yok* — *ister / istiyor* — *istemez / istemiyor*.
Sonuç yine onay penceresinde gösterilir.

---

## 7. Gizlilik ve maliyet

- **Gizlilik:** Mazeretler Claude'a gönderilmeden önce kişi adları bilgisayarınızda
  `K01, K02…` kodlarına çevrilir; Claude isimleri görmez. (Ayarlar'da kayıtlı olmayan bir
  isim yazarsanız o isim kodlanamaz, olduğu gibi gider.) Mazeret nedenlerini yazmayın.
- **Çizelgenin kendisi** bilgisayarınızda hesaplanır (Google OR-Tools); internet gerekmez,
  ücretsizdir.
- **Maliyet:** Yalnızca "Mazeretleri yorumla" ücretlidir ve sizin API hesabınıza yazılır.
  Ölçülen örnek: 8 satırlık mazeret metni ≈ **0,03 dolar**. Her yorumlamanın tutarı onay
  penceresinde ve günlükte gösterilir.

---

## 8. Verileriniz nerede? Yedekleme ve başka bilgisayara taşıma

Tüm veriler bu klasördedir.

Mac (Finder → Git → Klasöre Git… → yapıştırın):

```
~/Library/Application Support/NobetPlanlayici
```

Windows (Dosya Gezgini'nin adres çubuğuna yapıştırın):

```
%LOCALAPPDATA%\NobetPlanlayici
```

| İçerik | Dosya |
|---|---|
| Kişiler, alanlar, ayarlar | `ayarlar.json` |
| Oluşturulan aylar (yıllık döküm için) | `arsiv/` |
| Her ayın mazeret metni | `kurallar/` |

- **Yedek:** Bu klasörü kopyalayın.
- **Başka bilgisayara taşıma:** Uygulamayı yeni bilgisayara kurun, bir kez açıp kapatın, sonra
  bu klasörün içindekileri oradaki klasöre kopyalayın (Mac ile Windows arasında da olur). API anahtarı taşınmaz; Ayarlar'dan yeniden girin.
- Bu klasör kişisel veri içerir (isimler, mazeret günleri). Herkese açık yerlere
  (GitHub, paylaşılan klasörler) koymayın.
