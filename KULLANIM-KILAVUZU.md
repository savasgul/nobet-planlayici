# Nöbet Planlayıcı — Kullanım Kılavuzu

Bu kılavuz uygulamayı kullanacak kişiler içindir; programlama bilgisi gerekmez.

![Ana pencere](docs/gorseller/ana-pencere.png)

---

## 1. Kurulum

1. `NobetPlanlayici.dmg` dosyasını çift tıklayıp açın.
2. Açılan pencerede **Nobet Planlayici** simgesini yanındaki **Applications** (Uygulamalar)
   klasörüne sürükleyin.
3. **İlk açılış:** Uygulamalar klasöründe simgeye **sağ tıklayın → Aç → Aç**.
   (Uygulama Apple'ın ücretli geliştirici imzasını taşımadığı için macOS bir kez uyarır.
   Bu işlem yalnızca ilk seferde gerekir; sonra normal çift tıklamayla açılır.)
4. Masaüstüne kayıt izni sorulursa **İzin Ver** deyin; Excel dosyaları Masaüstü'ne kaydedilir.

> **Uyumluluk:** Hazır paket Apple Silicon (M1, M2, M3, M4…) işlemcili Mac'lerde çalışır.
> Intel işlemcili bir Mac için paketin o Mac'te yeniden hazırlanması gerekir
> (bkz. README, "Geliştirme").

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
  varsa kişileri topluca ekler (izin sütunu alınmaz; izinleri Kurallar'a yazın).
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
- **Claude modeli / Effort:** Kuralları yorumlayan yapay zekâ ayarı. Varsayılanlar
  (`claude-opus-5-5`, `high`) önerilir.
- **Claude API anahtarı:** Anthropic'ten aldığınız anahtarı (`sk-ant-…`) yapıştırıp
  **Anahtarı kaydet**'e basın. Anahtar Mac'in Anahtar Zinciri'nde güvenle saklanır.
  Anahtar olmadan da uygulama çalışır; o zaman kurallar basit bir yerel yöntemle okunur
  (bkz. 4.3).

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
- **Ramazan ve Kurban Bayramı her yıl değiştiği için elle işaretlenmelidir.**
- Kırmızı günler Excel'de kırmızı görünür, hafta sonlarıyla birlikte "ağır gün" sayılıp
  kişiler arasında eşit dağıtılmaya çalışılır ve yıllık dökümde "Bayram" sütununa yazılır.

### Adım 4 — Kurallar
Sağdaki kutuya o ayın isteklerini **normal cümlelerle** yazın. Örnekler:

```
Dr. Ayşe Kara 3-5 arası mazeretli, 12'de nöbet istiyor.
Burak Öztürk hafta sonları nöbet istemiyor.
Cemre Aydın 24'ünden 26'sına kadar kongrede; 31'inde tutmak istemiyor.
İlker Şen ayın 20'sinde nöbet istiyor, cumaları mümkünse olmasın.
```

Üç tür kural vardır:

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

### Adım 5 — Kuralları yorumla ve onayla
**Kuralları yorumla**'ya basın. Birkaç saniye içinde bir onay penceresi açılır:
- Tabloda her kişi için mazeret / nöbet istenen / istenmeyen günler görünür.
- Hücreleri düzeltebilirsiniz: günleri `3-5 12` biçiminde yazın (3, 4, 5 ve 12).
- **Satır ekle / Seçili satırı sil** ile kural ekleyip çıkarabilirsiniz.
- Üstteki **"Dikkat edilmesi gerekenler"** listesini okuyun: anlaşılamayan cümleler,
  listede olmayan isimler, başka aya ait tarihler burada yazar.
- Doğruysa **Onayla**. Kutunun altında yeşil "✓ Onaylandı" yazısı görünür.

Metni sonradan değiştirirseniz yeniden yorumlamanız gerekir (uygulama uyarır).
Kural yazmak zorunlu değildir; kutu boşsa yalnızca temel kurallar uygulanır.

### Adım 6 — Çizelge oluştur
**Çizelge oluştur**'a basın. İlerleme çubuğu geçen süreyi gösterir (en çok ayarlardaki süre
kadar). **İptal** o ana kadar bulunan en iyi çizelgeyi kullanır.

Bitince:
- Excel dosyası **Masaüstü'ne** `nobet_2026_12.xlsx` gibi bir adla kaydedilir ve Finder'da
  gösterilir. Aynı adda dosya varsa `_2`, `_3` eklenir; eskisi silinmez.
- Alttaki günlükte kişi başı en az / en çok nöbet sayısı ve karşılanamayan
  "istenmeyen gün" istekleri yazar.

**Beğenmediniz mi?** **Varyasyon** numarasını değiştirip (ör. 2) tekrar oluşturun; aynı
kurallarla farklı bir dağılım gelir.

---

## 4. Excel dosyası

**1. sayfa (ör. `12-2026`):** Tarih ve her alan için nöbetçi. Hafta sonları yeşil, kırmızı
günler kırmızı.

**2. sayfa "Özet":** Kişi başına toplam nöbet, hafta sonu/tatil nöbeti, alan dağılımı,
nöbet günleri ve "İstenmeyen günde nöbet" (karşılanamayan istekler).

### Kurallar neye göre?

Kesin kurallar (hiç çiğnenmez):
- Her gün her alanda tam bir nöbetçi.
- Mazeretli günde nöbet yok; kişi yalnızca yetkin olduğu alanlara yazılır.
- İki nöbet arasında en az ayarlanan gün kadar fark (ay geçişi dahil).
- Nöbet istenen günde mutlaka nöbet.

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
| "Çözüm bulunamadı (INFEASIBLE)" | Kurallar birlikte sağlanamıyor: mazeretleri, istenen günleri ya da alan kısıtlarını gevşetin; kişi ekleyin veya en az gün farkını 2 yapın. |
| "Çözüm bulunamadı (UNKNOWN)" | Süre yetmedi: Ayarlar > Genel'den süreyi artırın (ör. 120 sn). |
| "API anahtarı yok" uyarısı | Ayarlar > Genel'den anahtarı kaydedin ya da yerel ayrıştırıcıyla devam edin. |
| "Claude ile yorumlanamadı" | İnternet bağlantısını kontrol edin; uygulama yerel ayrıştırıcıyı önerir. |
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

- **Gizlilik:** Kurallar Claude'a gönderilmeden önce kişi adları bilgisayarınızda
  `K01, K02…` kodlarına çevrilir; Claude isimleri görmez. (Ayarlar'da kayıtlı olmayan bir
  isim yazarsanız o isim kodlanamaz, olduğu gibi gider.) Mazeret nedenlerini yazmayın.
- **Çizelgenin kendisi** bilgisayarınızda hesaplanır (Google OR-Tools); internet gerekmez,
  ücretsizdir.
- **Maliyet:** Yalnızca "Kuralları yorumla" ücretlidir ve sizin API hesabınıza yazılır.
  Ölçülen örnek: 8 satırlık kural metni ≈ **0,03 dolar**. Her yorumlamanın tutarı onay
  penceresinde ve günlükte gösterilir.

---

## 8. Verileriniz nerede? Yedekleme ve başka Mac'e taşıma

Tüm veriler bu klasördedir (Finder → Git → Klasöre Git… → yapıştırın):

```
~/Library/Application Support/NobetPlanlayici
```

| İçerik | Dosya |
|---|---|
| Kişiler, alanlar, ayarlar | `ayarlar.json` |
| Oluşturulan aylar (yıllık döküm için) | `arsiv/` |
| Her ayın kurallar metni | `kurallar/` |

- **Yedek:** Bu klasörü kopyalayın.
- **Başka Mac'e taşıma:** Uygulamayı yeni Mac'e kurun, bir kez açıp kapatın, sonra bu klasörü
  yeni Mac'teki aynı yere kopyalayın. API anahtarı taşınmaz; Ayarlar'dan yeniden girin.
- Bu klasör kişisel veri içerir (isimler, mazeret günleri). Herkese açık yerlere
  (GitHub, paylaşılan klasörler) koymayın.
