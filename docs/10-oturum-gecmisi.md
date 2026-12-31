# 10 — Oturum Geçmişi

## 15.12.2026 — İlk inceleme ve test

**Yapılanlar**

1. İlk sürüm `nobet_planlayici.py` incelendi; girdi formatları çıkarıldı.
2. Kullanıcının bilgisayarındaki ilgisiz bir CSV bu programın biçiminde olmadığı
   (`ad` sütunu yok) için kullanılmadı; dosyaya dokunulmadı.
3. Dummy veri hazırlandı (`ornek_veri/`):
   - `personel_ornek.csv`: 16 hayali doktor. Kapsanan durumlar:
     - izin günleri (tekil ve aralık: `3 4 10-12`, `24-26`, `28-31`)
     - alan kısıtları (tek alan: `2`, `4`; çoklu: `1 2`, `3 4`, `1 3 4`, `1 2 3`)
     - Kasım sonu önceki nöbet tarihleri (25–30.11.2026)
   - `sabit_ornek.csv`: 1.12 Merkez, 24.12 Kadın Doğum, 31.12 ARS 1-2-3.
4. Çalıştırılan komut:
   ```bash
   python3 nobet_planlayici.py --yil 2026 --ay 12 --personel personel_ornek.csv \
     --sabit sabit_ornek.csv --ozel 31 --cikti nobet_2026_12_ornek.xlsx
   ```

**Sonuç**

- 16 kişi, 31 gün, 4 alan → 124 vardiya.
- Durum `FEASIBLE` (30 sn'de optimum kanıtlanamadı).
- Kişi başı nöbet 7–8; hafta sonu/tatil nöbeti 2–3.
- Alan kısıtı olmayanlar çoğunlukla her alanda 2'şer nöbet aldı.
- Tek alanlılar (Jale Tunç → alan 2, Pelin Aksoy → alan 4) 7 nöbetin hepsini kendi alanında tuttu.
- Doğrulama hatasız. Kullanıcı aynı komutu kendisi de çalıştırdı, aynı özet çıktı.

**Bu klasörün oluşturulması**

- Kod ve örnek veriler bu klasöre taşındı.
- Kurallar ve bulgular `docs/` altına ayrı dosyalar olarak yazıldı.
- Hedef: kullanıcı Claude ile bu klasörden devam edecek; ileride masaüstü uygulaması.

## Sıradaki olası adımlar

- `docs/11-ek-kural-onerileri.md` içinden kullanıcının bölümünde gerçekten geçerli
  olan kuralları seçmesi.
- `docs/08-bilinen-sinirlamalar.md`'deki yüksek öncelikli maddelerin düzeltilmesi.
- Masaüstü uygulaması teknolojisine karar (`docs/09`).

## 15.12.2026 — Masaüstü uygulaması v1.0

**Kullanıcı kararları:** ay/yıl ekrandan; Excel Masaüstü'ne; kişiler checkbox ile;
Ayarlar'da kişi ve alan ekle/sil (4 alan varsayılan); kurallar serbest metin, Claude API
yorumlar (Opus 5.5, effort high, kullanıcının API anahtarı); nöbet istenen günler **sert**;
`.app`/`.dmg` olarak başka Mac'lerde de kullanılacak; yıllık döküm Excel'i (kişi × ay,
hafta içi / hafta sonu / bayram) geriye dönük tarama için.

**Yapılanlar**

1. Tek dosya `nobet/` paketine bölündü (`takvim`, `cozucu`, `dogrulama`, `cikti`, `girdi`,
   `depo`, `kurallar`, `planlama`). `nobet_planlayici.py` aynı CLI'ı korur; Aralık 2026
   örneği yine FEASIBLE, kişi başı 7–8.
2. Yeni kurallar: istenen gün (sert), istenmeyen gün (ağırlık 200), `on_kontrol`;
   `dogrula` artık önceki ay, sabit ve istenen günleri de denetliyor.
3. PySide6 arayüzü (`arayuz/`, giriş `uygulama.py`), JSON veri saklama, arşiv, yıllık
   Excel, eski aylık Excel içe aktarma.
4. Claude yorumlama: adlar K01.. kodlarına maskelenir, JSON şemalı çıktı, sunucu taraflı
   fallback, kullanıcı onay penceresi; yerel yedek ayrıştırıcı.
   Önce sahte HTTP sunucusuyla istek biçimi, isim sızmaması ve yanıt işleme doğrulandı.
   Ardından kullanıcının izniyle **gerçek API ile denendi** (örnek verideki hayali adlar,
   Opus 5.5, effort high): 12,6 sn, 2.295 girdi + 920 çıktı token, **$0,028**. Mazeret,
   aralık ("24'ünden 26'sına"), hafta sonları, cumalar, "yılbaşı gecesi" doğru çözüldü;
   "ayın son haftası" 25–31 yorumlandı (belirsiz, onay tablosunda düzeltilebilir).
   Desteklenmeyen kural (iki kişi aynı gün olmasın), listede olmayan kişi ve başka aya ait
   tarih tahmin edilmeden "anlaşılamadı" olarak döndü.
   Not: listede olmayan adlar maskelenemez, Claude'a açık gider.
5. `tests/test_cekirdek.py`: 10 test, hepsi geçiyor.
6. `paketle.sh`: `dist/Nobet Planlayici.app` (214 MB, arm64) ve
   `dist/NobetPlanlayici.dmg` (97 MB). Paket içi `--oz-test` geçti (çözücü, Excel,
   anthropic, macOS keyring).

**API anahtarı:** uygulama anahtarı önce macOS Anahtar Zinciri'nde, yoksa
`ANTHROPIC_API_KEY` ortam değişkeninde arar. Kabuk dosyasında (`export`) tanımlanan
değişkeni yalnızca Terminal'den açılan uygulama görür; Finder/Dock'tan açılan `.app`
görmez — anahtar Ayarlar > Genel'den bir kez girilmeli.

**Sıradaki olası adımlar:** orantılı
adalet; Intel paketi; Developer ID imzası; uygulama içinde çizelge görüntüleme/düzenleme.

## 15.12.2026 — Kalıcı kurallar (Ayarlar > Kurallar)

- Ana ekrandaki "Kurallar" bölümü "Mazeretler" olarak yeniden adlandırıldı.
- Projeyi herkese açık GitHub'a yükledik (v1.0.0 sürümü, dmg ekli); kullanım kılavuzu eklendi.
- Plan → kullanıcı yorumları → onay ile dokuz kalıcı kural türü eklendi
  (`nobet/kurallar_kalici.py`, `arayuz/kural_duzenle.py`, Ayarlar'da Kurallar sekmesi).
  Kullanıcının verdiği ayrıntılar: aynı gün olmasın küçük çocuklu eşler için önemli;
  birlikte kuralı her nöbet değil belirli günler; izne çıkış alışkanlığı (perşembe nöbeti,
  cuma nöbet ertesi, hafta sonu boş, izin pazartesi); izin dönüşü normal.
- Testler: `tests/test_kurallar_kalici.py` (13 test; toplam 23, hepsi geçiyor).
- Kullanıcının bölümüne ait gerçek personel listesi, isteği üzerine hastanenin herkese açık
  doktor sayfasından `personel.csv` dosyasına alındı; dosya `.gitignore`'da, depoya girmez.
- Dini bayramlar (arife dahil) 2026–2030 için Diyanet listesinden takvime eklendi (`takvim.DINI_BAYRAM_BASLANGIC`); aynı güne düşen iki tatil birlikte adlandırılır.
- v1.1.0 sürümü GitHub'da yayımlandı.

## 30.12.2026 — v1.2.0: birikimli adalet ve üç düzeltme

- Bildirilen sorun ("Mazeretleri yorumla" etkin değil): düğmede hata bulunmadı; en olası neden
  o Mac'te API anahtarının kayıtlı olmaması. Anahtar her Mac'te ayrı girilir.
- Düzeltmeler: kredi / kapalı hesap / model / sunucu hataları Türkçe; onay satırında "aynı gün
  olmasın" çift sayısı artık kaybolmuyor; sürüm tek yerde (`nobet.SURUM`), paket ve pencere
  başlığı oradan okur (v1.1.0 paketi kendini 1.0.0 gösteriyordu).
- K10 birikimli adalet eklendi (`nobet/birikim.py`; `04` Hedef 7, `09`).
- Model kararı: Opus 5.5'te kalındı (iş için yeterli; 5.6 aynı fiyatta, kazanç beklenmiyor).
- Paketler güncellendi (anthropic 2.25.0); `protobuf` OR-Tools nedeniyle 6.x'te kalır.
- Testler: `tests/test_birikim.py` (12 test; toplam 36, hepsi geçiyor).

## 30.12.2026 — v1.3.0: Windows desteği

- Sisteme bağlı yerler `arayuz/sistem.py`'de toplandı; Windows kurulum exe'si GitHub Actions'ta
  üretiliyor (`docs/12` "Windows paketi"). 36 test Windows'ta da geçti; kurulan uygulamanın
  öz-testi çözücü, Excel, Kimlik Bilgisi Yöneticisi ve pencereleri doğruladı.
- Henüz denenmedi: gerçek bir kullanıcı bilgisayarında kurulum ve Windows'ta gerçek Claude çağrısı.

## 30.12.2026 — v1.3.1: ilerleme çubuğu

- Çizelge oluştururken gidip gelen çubuk yerine %0–100 dolan çubuk; yazı yandaki etikette (macOS
  çubuğun içine yazı çizmez). Çözücü kalan işi bildirmediği için yüzde süre sınırına göredir,
  %100 yalnız iş başarıyla bitince. Claude yorumlamasında süre belirsiz: çubuk hareketli kalır.
- v1.3.0 ve v1.3.1 Windows exe'siyle ön sürüm olarak yayımlandı. Testler: 38.
- Kullanıcı gerçek Windows bilgisayarındaki denemenin iyi geçtiğini bildirdi; `windows` dalı `main`'e
  alındı, v1.3.1 Mac dmg'si de eklenerek asıl sürüm yapıldı.

## 31.12.2026 — v1.3.2: birikimli adalet: kimse hafta sonu/tatilsiz kalmasın

- Bildirilen sorun: aynı ayın iki denemesinde birer kişiye hiç hafta sonu/tatil nöbeti yazılmadı.
  Neden K10: geçmişte fazla tutanın hedefi yaklaşık 0,5'e iniyor, 0 ile 1 eşit puanda kalıyordu.
- K10'a iki yumuşak hedef eklendi: en az bir hafta sonu/tatil ve ikisinin toplamının dengesi
  (`docs/04` Hedef 7, madde 5). Aynı ayla üç denemede boş kalan olmadı, en çok 3 yerine 2 oldu.
- Testler: 40. Mac dmg'si ve Windows exe'siyle asıl sürüm olarak yayımlandı.
- Mac'te yeni paketin `--oz-test <klasör>` sınaması Ayarlar penceresinde Anahtar Zinciri onayını bekleyip
  takılabilir; `PYTHON_KEYRING_BACKEND=keyring.backends.null.Keyring` ile çalıştırılırsa sormaz.
