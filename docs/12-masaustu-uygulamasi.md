# 12 — Masaüstü Uygulaması (v1.0, 15.12.2026)

PySide6 arayüzü + mevcut OR-Tools çözücüsü. Paketlenmiş hali `.app` / `.dmg`.

## Çalıştırma

```bash
# Geliştirme
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python uygulama.py

# Testler
.venv/bin/python -m unittest discover tests -v

# Paketleme (dist/Nobet Planlayici.app ve dist/NobetPlanlayici.dmg)
./paketle.sh
"dist/Nobet Planlayici.app/Contents/MacOS/Nobet Planlayici" --oz-test   # paket içi öz-test
```

## Dağıtım (başka Mac'ler)

- `.dmg` açılır, uygulama Applications klasörüne sürüklenir. Python kurulumu gerekmez.
- **İşlemci:** paket, paketlendiği Mac'in mimarisinde çalışır. Şu anki paket **arm64**
  (Apple Silicon: M1/M2/M3/M4…). Intel Mac için paket bir Intel Mac'te `./paketle.sh` ile
  ayrıca üretilmeli.
- **İmza:** Apple Developer ID imzası/notarization yok (yalnızca ad-hoc imza). İlk açılışta
  macOS engeller: **Sistem Ayarları > Gizlilik ve Güvenlik > Yine de Aç** (bir kez; macOS 14 ve
  öncesinde sağ tık > Aç). Ad-hoc imza her pakette değiştiğinden Anahtar Zinciri izni de her yeni
  sürümde bir kez yeniden sorulur. Uyarısız dağıtım için
  Apple Developer Program üyeliği (yıllık ücretli) ile imzalama + notarization gerekir.
- Her Mac'in verisi kendisine aittir (kişiler, arşiv, API anahtarı paylaşılmaz).

## Windows paketi (v1.3.0, 30.12.2026)

- Mac'te üretilemez. `.github/workflows/windows.yml`, `main`/`windows` dalına kod gönderilince
  (ya da elle) GitHub'ın Windows makinesinde testleri çalıştırır, `windows/paketle.ps1` ile
  PyInstaller + Inno Setup kurulumunu (`NobetPlanlayici-Kurulum.exe`) üretir, sessizce kurar,
  kurulu uygulamada `--oz-test` çalıştırır, kaldırır. Exe ve ekran görüntüleri çalışmanın
  "artifact"ları olarak iner: `gh run download <id>`.
- Kurulum kullanıcıya özeldir (`%LOCALAPPDATA%\Programs\NobetPlanlayici`), yönetici istemez.
  Veri `%LOCALAPPDATA%\NobetPlanlayici`; kaldırınca silinmez. Yayımcı imzası yok (SmartScreen).
- Sisteme bağlı kod: `arayuz/sistem.py` (Masaüstü yolu, klasörde gösterme) ve
  `depo.veri_klasoru`. Yeni kodda doğrudan `open`, `~/Desktop` vb. kullanılmamalı.

## Ekranlar

**Ana pencere**
- Ay / yıl seçimi (varsayılan: gelecek ay).
- Kişi listesi, checkbox ile o aya dahil etme (seçim kalıcıdır).
- Özel / kırmızı gün takvimi: resmi tatiller otomatik işaretli; bayramlar elle işaretlenir.
  Seçim ay bazında saklanır.
- Mazeretler metin alanı (aya özgü, otomatik kaydedilir) + "Mazeretleri yorumla".
  (15.12.2026'ya kadar adı "Kurallar" idi; kullanıcı isteğiyle değişti. Kodda tanımlayıcılar
  `kural_*` / `nobet/kurallar.py` olarak kaldı.)
- "Çizelge oluştur": arka planda çözer, %0–100 ilerleme (süre sınırına göre; erken
  biterse %100'e atlar), İptal. "Varyasyon" numarası
  değiştirilerek aynı kurallarla farklı çizelge alınır.
- Excel `~/Desktop/nobet_YYYY_AA.xlsx` (varsa `_2`, `_3`…), Finder'da gösterilir.
- "Yıllık çizelge…": `~/Desktop/nobet_yillik_YYYY.xlsx`.
- "Eski Excel içe aktar…": daha önce üretilmiş aylık Excel'leri arşive ekler.

**Ayarlar**
- Kişiler: ekle / sil / yeniden adlandır, tutabildiği alanlar (checkbox), önceki ay son
  nöbet (yalnızca önceki ay arşivde yoksa kullanılır), CSV'den içe aktarma (eski personel
  CSV biçimi; izin sütunu alınmaz).
- Alanlar: varsayılan 4 alan; ekle / sil / yeniden adlandır / sırala. Sıra = Excel sütun
  sırası. Yeni alan herkese açılır; silinen alan kişilerden düşer, alanı kalmayan uyarılır.
- Kurallar (15.12.2026): kalıcı kurallar listesi (K1–K10, bkz. `03`); ekle / düzenle
  (`arayuz/kural_duzenle.py`, türe göre alanlar görünür) / sil / kutucukla geçici kapat.
  Ana pencerenin sağ üstünde "Etkin kurallar: N".
- Genel: en az aralık, çözücü süresi, Claude modeli (varsayılan `claude-opus-5-5`),
  effort (varsayılan `high`), API anahtarı (macOS Anahtar Zinciri).

## Mazeretler akışı

1. Kullanıcı serbest Türkçe yazar ("Ayşe Kara 3-5 arası mazeretli, 12'de nöbet istiyor").
2. Kişi adları yerelde `K01, K02…` kodlarına çevrilir (`kurallar.maskele`); Claude'a
   isim gitmez. İki kişide ortak olan belirsiz yazılışlar (ör. yalnız "Kara") çevrilmez,
   Claude bunu "anlaşılamadı" olarak döndürür.
3. Claude yapılandırılmış çıktı (JSON şeması) ile kişi başı üç gün listesi döndürür:
   `mazeret_gunleri`, `istenen_gunler`, `istenmeyen_gunler` + `anlasilamayanlar`.
   İstek `server-side-fallback-2026-07-01` + `fallbacks: "default"` ile gönderilir.
4. Önizleme penceresi: kullanıcı tabloyu düzeltir, uyarıları görür, **onaylar**.
   Onaylanmamış/değişmiş metinle çizelge oluşturulamaz.
5. API anahtarı yoksa ya da Claude hata verirse yerel ayrıştırıcı önerilir
   (`kurallar.yerel_yorumla`; "mazeret/izin/rapor/yok", "ister/istiyor",
   "istemez/istemiyor" sözcükleri + gün sayıları, aralıklar, "hafta sonu", gün adları).

Maliyet (liste fiyatı, Opus 5.5 $4/$20 per MTok): 15.12.2026 gerçek denemede 8 satırlık
kural metni 2.295 girdi + 920 çıktı token = **$0,028**, 12,6 sn. Uzun metinlerde artar.
Gerçek değer her yorumlamada önizleme penceresinde ve günlükte gösterilir.
Çizelgenin kendisi (OR-Tools) yereldir ve ücretsizdir.

## Veri saklama

`~/Library/Application Support/NobetPlanlayici/` (testlerde `NOBET_VERI_KLASORU`):

- `ayarlar.json` — alanlar (id + ad), kişiler (id, ad, alan id'leri, onceki_nobet, secili),
  min_aralik, sure, model, effort, ozel_gunler {"YYYY-AA": [gün]}
- `arsiv/YYYY-AA.json` — `{yil, ay, alanlar[ad], kirmizi[gün], atamalar[{gun, alan, kisi}], kaynak,
  mazeret_sayilari{ad: {hafta_ici, hafta_sonu, bayram}}}` (son alan v1.2.0'dan beri; yalnız sayı)
  Kişi ve alan **adıyla** saklanır: kişi silinse/alan yeniden adlandırılsa da geçmiş bozulmaz.
- `kurallar/YYYY-AA.txt` — o ayın kurallar metni (hassas olabilir; yalnız yerelde).

Önceki ay son nöbeti (ay geçişi dinlenme kuralı) arşivden otomatik hesaplanır.

## Yıllık çizelge

Arşivdeki aylardan üretilir. Gün türü önceliği: bayram/tatil (kırmızı gün) > hafta sonu >
hafta içi. Sayfalar: "Yıllık YYYY" (kişi × ay, her ay Hafta içi / Hafta sonu / Bayram /
Toplam; arşivde olmayan ay "veri yok"), "Ayrıntı" (filtrelenebilir liste + alan sayıları),
"Yıl Toplamı", "Bilgi" (hangi ay nereden geldi).
