# 09 — Masaüstü Uygulaması Yol Haritası

Henüz karar verilmiş bir mimari yok; bu dosya önerilerdir. Kararlar alındıkça
"Kararlar" bölümüne işlenmeli.

## Önerilen yaklaşım

Çözücü Python'da (OR-Tools) olduğu için en az sürtünmeli yol **arayüzü de Python'da**
yazmaktır:

- **Arayüz:** PySide6 (Qt). Yerel görünüm, tablo/takvim bileşenleri hazır, macOS ve
  Windows'ta çalışır.
- **Paketleme:** PyInstaller ya da Briefcase ile tek uygulama (`.app` / `.exe`).
  OR-Tools'un yerel kütüphaneleri pakete dahil edilmeli; ilk iş olarak "boş pencere +
  çözücü çağrısı" paketlenip test edilmeli.
- **Veri saklama:** Yerel SQLite dosyası. CSV içe/dışa aktarma korunur.

Alternatif: web arayüzü (Tauri/Electron) + Python çözücü yan süreci. Daha modern
görünüm, ama iki dil ve süreçler arası iletişim yükü getirir. Ancak arayüz çok
etkileşimli/görsel olacaksa düşünülmeli.

## Katmanlar

Mevcut tek dosya şu modüllere bölünmeli; arayüz çekirdeğe yalnızca bu katmanlar
üzerinden erişmeli:

```
nobet/
  model.py        # Veri sınıfları (Personel, Alan, İzin, ...)
  girdi.py        # CSV/Excel içe aktarma + doğrulama
  kurallar.py     # Kural tanımları ve ayarları (veri olarak)
  cozucu.py       # CP-SAT modeli (coz)
  dogrulama.py    # Bağımsız kontrol (dogrula)
  cikti.py        # Excel/PDF/ICS dışa aktarma
  depo.py         # SQLite okuma/yazma
arayuz/           # PySide6 pencereleri
cli.py            # Mevcut komut satırı davranışı (geriye uyumluluk)
tests/
```

İlk adım: davranışı değiştirmeden bölme + mevcut örnek veriyle aynı kuralları sağlayan
testler (sabit seed, `num_workers = 1`).

## Veri modeli (taslak)

| Varlık | Alanlar |
|---|---|
| **Personel** | id, ad, unvan (uzman/asistan), kıdem yılı, aktif mi, aylık hedef/üst sınır, notlar |
| **Alan** | id, ad, sıra, günlük gereken kişi sayısı, gereken yetkinlik, renk |
| **Yetkinlik** | personel_id, alan_id |
| **Dönem** | yıl, ay, durum (taslak / yayınlandı / kilitli) |
| **İzin** | personel_id, başlangıç, bitiş, tür (yıllık, rapor, kongre, rotasyon, tercih) |
| **Tercih** | personel_id, tarih, tür (istemiyor / istiyor), ağırlık |
| **SabitNöbet** | dönem, tarih, alan_id, personel_id |
| **TatilGünü** | tarih, ad, tür (resmi / dini / arife / bölüm özel), ağırlık |
| **Atama** | dönem, tarih, alan_id, personel_id, kaynak (çözücü / sabit / elle) |
| **Değişiklik** | atama_id, eski kişi, yeni kişi, neden, tarih, yapan |
| **Ayarlar** | min_aralık, hedef ağırlıkları, çözücü süresi |
| **Birikim** | personel_id, yıl, toplam, hafta sonu, bayram (aylar arası adalet için) |

`onceki_nobet` artık girdi olmaktan çıkar: bir önceki dönemin atamalarından hesaplanır.

## Ekranlar (öncelik sırasıyla)

1. **Personel yönetimi:** ekle/düzenle, yetkin olduğu alanlar, unvan.
2. **İzin takvimi:** ay görünümünde kişi × gün ızgarası, tıklayarak izin/tercih işaretleme.
3. **Planla:** ay seç, özel günleri işaretle, "Oluştur" → ilerleme göstergesi.
4. **Çizelge görünümü:** mevcut Excel düzeni; hücreyi sürükle-bırak ya da elle değiştir,
   değişiklik anında kurallara göre denetlensin (kırmızı uyarı).
5. **Özet / adalet paneli:** kişi başı toplam, ağır gün, alan dağılımı; aylar arası birikim.
6. **Dışa aktar:** Excel (mevcut format), PDF, kişiye özel liste, takvim (ICS).
7. **Ayarlar:** min aralık, ağırlıklar, tatil takvimi.

## Arayüzde olması gereken davranışlar

- Çözümsüzlükte açıklama: "12 Aralık ARS 5-6-7 için uygun kimse yok" gibi.
  (Yöntem: önce basit kapasite kontrolleri; sonra kuralları tek tek gevşeterek ya da
  CP-SAT varsayımlarıyla çelişen kısıtı bulma.)
- Çizelge yayınlandıktan sonra bir kişi rapor alırsa **en az değişiklikle yeniden
  planlama**: mevcut atamalardan sapmayı cezalandıran hedef.
- Çözücü arka planda çalışmalı; arayüz donmamalı, iptal edilebilmeli.
- Her elle değişiklik kayıt altına alınmalı (kim, ne zaman, neden).

## Kararlar

**15.12.2026** (kullanıcıyla planlandı ve onaylandı; uygulandı — ayrıntı `12-masaustu-uygulamasi.md`)

- Teknoloji: PySide6 + mevcut OR-Tools çözücüsü; PyInstaller ile `.app`, `hdiutil` ile `.dmg`.
- Veri saklama: SQLite yerine JSON (`~/Library/Application Support/NobetPlanlayici/`).
- Ay ve yıl ekrandan seçilir; Excel Masaüstü'ne kaydedilir.
- Kişiler ekranda checkbox ile o aya dahil edilir; Ayarlar'da kişi ekle/sil.
- Alanlar: 4 alan varsayılan, ekleme/silme/yeniden adlandırma mümkün.
- Kurallar serbest metin alanına yazılır, Claude API yorumlar: mazeret (sert), nöbet istenen
  günler (**sert**, kullanıcı kararı), nöbet istenmeyen günler (yumuşak).
  Model `claude-opus-5-5`, effort `high` (kullanıcı kararı); Ayarlar'dan değiştirilebilir.
  Kullanıcının kendi API anahtarı, macOS Anahtar Zinciri'nde.
- Kişi adları Claude'a gönderilmeden önce kodlanır (KVKK); sonuç kullanıcı onayından geçer.
- Yıllık çizelge: tüm çalışanların ay ay hafta içi / hafta sonu / bayram sayıları
  (geriye dönük tarama); eski aylık Excel'ler içe aktarılabilir.

**15.12.2026 (ikinci plan, onaylandı ve uygulandı)** — kalıcı kurallar:

- Ana ekrandaki "Kurallar" alanının adı **Mazeretler** oldu (yalnız o aya ait günler).
- Aydan aya değişmeyen kurallar Ayarlar'a yeni **Kurallar** sekmesinden bir kez girilir;
  ekleme/düzenleme/silme/geçici kapatma arayüzden yapılır, yeniden derleme gerekmez.
  Yalnız listede olmayan yeni bir kural *türü* kod değişikliği + yeniden paketleme ister.
- Dokuz tür (K1–K9, `03`): aynı gün olmasın (küçük çocuklu eşler; varsayılan kesin),
  belirli günlerde birlikte (her nöbette değil, seçilen günlerde), kişiye özel en az/en çok,
  herkes için en çok, üst üste hafta sonu, haftalık en çok, izne çıkış (bölüm alışkanlığı:
  izne cumadan çıkılır; dönüş günü nöbete açık), alan kapalı günler, orantılı adalet.
- Her kural Kesin ya da Mümkünse; mümkünse ihlaller günlük + Excel Özet'te raporlanır.
- "Bu ay A ile B aynı gün olmasın" Mazeretler'e yazılırsa da tanınır ve o ay kesin uygulanır.

Henüz yapılmayanlar: Intel paketi,
Apple Developer ID imzası, çizelgenin uygulama içinde görüntülenip elle düzenlenmesi.

## Birikimli adalet (plan 16.12.2026, uygulandı 30.12.2026, v1.2.0)

Kaynak: `11-ek-kural-onerileri.md` öneri 22. Kullanıcı uygulanmasını istedi; aşağıdaki yedi
soruya ayrı yanıt gelmediği için **işaretli öneriler** esas alındı (1c, 2 üçü de, 3 a+b, 4b,
5a, 6a, 7a). Dönem (1), ölçütler (2) ve telafi hızı (4) kural penceresinden değiştirilebilir;
5 ve 6 kodda sabittir. Son hali: `04` Hedef 7.

Plandan farklar: Excel'de Özet'e iki sütun yerine ayrı "Birikimli denge" sayfası; kişiye özel
sınırı (K3) olanlar dengelemeye girmez.

### Sorun

Bugün her ayın adaleti sıfırdan hesaplanır. Arşivden yalnız önceki ayın son günleri
kullanılır (dinlenme aralığı, K5, K6). Geçmiş aylarda fazla hafta sonu ya da bayram tutan
biri yeni ayda bunun karşılığını almaz; fark yalnız "Yıllık çizelge" Excel'inde görünür.

### Önerilen çözüm (yapay zekâ kullanılmaz, hesap OR-Tools'ta)

1. Sayım: `cikti.yillik_sayimlar` mantığıyla arşivden, seçilen dönemde her kişinin toplam,
   hafta sonu ve bayram nöbetleri sayılır.
2. Beklenen pay: aynı dönemde ekipteki payına göre "tutması beklenen" sayı hesaplanır.
   Fark = tutulan − beklenen (artı: fazla tutmuş, eksi: eksik tutmuş).
3. Çözücü: bu ayın hedefi (Hedef 1/5 toplam, Hedef 2 ağır gün) farkın bir kısmı kadar
   kaydırılır; eksik tutan biraz fazla, fazla tutan biraz az alır. Sert kurallar değişmez.
4. Ayarlar > Kurallar'a yeni tür **K10 Birikimli adalet** (aç/kapa + seçenekler).
   Kalıcı kural yolu: `kurallar_kalici`, `cozucu._kurallari_ekle`, `arayuz/kural_duzenle.py`,
   `dogrula`/rapor, test, `03` ve `04`.
5. Arşiv kaydına o ayın mazeret gün sayıları eklenir (yalnız sayı, neden yok), böylece
   izinli ay "borç" sayılmaz. Eski kayıtlarda bu bilgi yoktur.
6. Excel Özet'e iki sütun: kişinin aya hangi farkla girdiği ve ay sonunda kalan fark.

### Karar verilecek sorular (diğer kullanıcıya iletilecek metin)

> Nöbet Planlayıcı'ya "geçmiş ayları da hesaba katan adalet" eklemeyi düşünüyoruz:
> önceki aylarda az nöbet (ya da az hafta sonu / bayram) tutan biri yeni ayda biraz
> daha fazla, çok tutan biraz daha az alacak. Aşağıdaki sorulara yanıtınız lazım.
> Her soruda önerdiğimiz seçenek işaretli; katılıyorsanız "öneri uygun" demeniz yeterli.
>
> **1. Ne kadar geriye bakılsın?**
> a) Yalnız bu takvim yılı (her Ocak sıfırlanır)
> b) Son 12 ay (kayan)
> c) Son 6 ay (kayan) ← öneri: eski dengesizlik yıllarca taşınmaz, Ocak'ta ani sıfırlanma olmaz
>
> **2. Neler dengelensin?** (birden fazla seçilebilir)
> a) Toplam nöbet sayısı
> b) Hafta sonu nöbetleri
> c) Bayram / resmî tatil nöbetleri
> ← öneri: üçü de, ayrı ayrı. Bayramlar az olduğu için tek ayda dengelenemez; asıl
> fayda burada.
>
> **3. İzinli, raporlu ya da uzun süre yok olan biri "borçlu" sayılmasın. Nasıl?**
> a) Otomatik: kişinin o aydaki mazeret günleri kadar beklentisi düşürülür
> b) Elle: Ayarlar'da kişi için "bu ay hesaba katılmasın" işaretlenir (doğum izni, uzun rapor)
> ← öneri: ikisi birlikte. Not: Eylül–Aralık 2026 arşivinde izin bilgisi yok; o aylar
> için gerekirse (b) ile düzeltilir.
>
> **4. Telafi ne kadar hızlı olsun?**
> a) Tek ayda tamamen kapatılsın
> b) Bir ayda en çok 1 nöbet fazla/eksik (hafta sonu ve bayram için de en çok 1) ← öneri
> c) Her ay farkın yarısı kapatılsın
>
> **5. Yeni başlayan ya da aradan sonra dönen kişi nasıl sayılsın?**
> a) Yalnız bulunduğu aylarla karşılaştırılsın, öncesi yok sayılsın ← öneri
> b) Ekip ortalamasıyla başlamış sayılsın
>
> **6. Çatışma olursa hangisi önce gelsin?**
> Kişinin bu ay "nöbet istemediği günler" ile geçmiş dengesi çakışabilir.
> a) İstenmeyen günler önce, geçmiş dengesi sonra ← öneri
> b) Geçmiş dengesi önce
>
> **7. Bu özellik açık mı gelsin?**
> a) Varsayılan kapalı, Ayarlar > Kurallar'dan açılsın ← öneri
> b) Varsayılan açık

### Başlamadan önce netleşmesi gerekenler (veri)

- Her Mac kendi arşiviyle hesaplar. Diğer Mac'te geçmiş aylar arşivde yoksa
  "Eski Excel içe aktar…" ile eklenmeli; yoksa o Mac'te geçmiş sıfır sayılır.
- Eylül–Kasım 2026 alan adı eşlemesi (sırayla eşlendi) doğrulanmalı.
- Arşivde olup Ayarlar'da olmayan kişiler eklenmeli; eklenmezse geçmişleri sayılmaz,
  adı farklı yazılmışsa aynı kişi iki kişi gibi görünür.
