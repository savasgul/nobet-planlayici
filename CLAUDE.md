# Nöbet Planlayıcı — Proje Hafızası

Bu klasör, doktor nöbet çizelgesi hazırlayan Python betiğinin ve ileride yapılacak
**masaüstü uygulamasının** temelidir. Claude bu klasörde açıldığında önce bu dosyayı,
sonra ihtiyaca göre `docs/` altındaki dosyaları okumalı.

## Şu anki durum (31.12.2026)

- **Masaüstü uygulaması v1.0 hazır** (`uygulama.py`, `arayuz/`, `nobet/`): ay/yıl seçimi,
  kişi checkbox'ları, Ayarlar'da kişi/alan yönetimi, Claude ile yorumlanan Kurallar alanı
  (mazeret / nöbet istenen [sert] / istenmeyen [yumuşak]), Excel Masaüstü'ne, yıllık döküm.
  Ayrıntı: `docs/12-masaustu-uygulamasi.md`. Paket: `./paketle.sh` → `dist/*.app`, `.dmg`.
- **Kalıcı kurallar** (15.12.2026): Ayarlar > Kurallar sekmesi, 10 tür (K1–K10), Kesin/Mümkünse.
  Ana ekrandaki eski "Kurallar" alanının adı artık **Mazeretler** (yalnız o aya ait günler +
  bu aya özel "aynı gün olmasın"). Ayrıntı: `docs/03` sonu, `docs/04` Hedef 5–6.
- **Dini bayramlar** (arife dahil) 2026–2030 Diyanet listesinden otomatik kırmızı
  (`takvim.DINI_BAYRAM_BASLANGIC`, `docs/05`); 2030 sonrası için tablo genişletilmeli.
- **Birikimli adalet (K10)** ve üç düzeltme kodda (**v1.2.0**, 30.12.2026): `nobet/birikim.py`,
  `docs/04` Hedef 7. 31.12.2026: mümkünse herkese en az bir hafta sonu/tatil (v1.3.2). Sürüm numarası tek yerde: `nobet.SURUM` (paket ve pencere başlığı okur).
- **Windows desteği** (v1.3.0, 30.12.2026): kurulum exe'si GitHub Actions'ta üretilir
  (`docs/12` "Windows paketi"). Sisteme bağlı kod yalnız `arayuz/sistem.py` ve `depo.veri_klasoru`.
- GitHub'da son sürüm **v1.3.2** (31.12.2026): Mac dmg'si ve Windows exe'si aynı sürüm sayfasında; kod `main` dalında.
  Windows'ta gerçek kullanıcı denemesi iyi geçti (kullanıcı bildirdi).
- `nobet_planlayici.py` CLI olarak çalışmaya devam eder (aynı çekirdeği kullanır).
- Claude yorumlama gerçek API ile denendi: bir yorumlama ≈ $0,03 (Opus 5.5, high). Ayrıntı `docs/10`.

## Hızlı çalıştırma

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python uygulama.py                         # masaüstü uygulaması
.venv/bin/python -m unittest discover tests -v       # testler
./paketle.sh                                         # .app + .dmg

# Komut satırı (eski kullanım)
.venv/bin/python nobet_planlayici.py --yil 2026 --ay 12 \
  --personel ornek_veri/personel_ornek.csv \
  --sabit ornek_veri/sabit_ornek.csv \
  --ozel 31 --cikti nobet_2026_12.xlsx
```

Test edilen ortam: macOS (arm64), Python 3.14, ortools 9.15, openpyxl 3.1.5, PySide6 6.12, anthropic 2.25.

## Dosya haritası

| Dosya | İçerik |
|---|---|
| `uygulama.py` | Masaüstü uygulamasının girişi (`--oz-test` paket içi sınama) |
| `arayuz/` | PySide6 pencereleri: ana pencere, ayarlar, kural önizleme (Mazeretler onayı), kural düzenle (kalıcı kural) |
| `nobet/` | Çekirdek: `cozucu` (coz, on_kontrol), `dogrulama`, `cikti` (aylık + yıllık Excel), `girdi`, `depo` (JSON), `kurallar` (Mazeretler metni: Claude + yerel), `kurallar_kalici` (Ayarlar > Kurallar), `birikim` (geçmiş ayların farkı), `planlama` |
| `nobet_planlayici.py` | Komut satırı (CLI), çekirdeği kullanır |
| `tests/` | `unittest` testleri |
| `paketle.sh` | PyInstaller + hdiutil ile `.app` / `.dmg` |
| `windows/`, `.github/workflows/windows.yml` | Windows kurulum exe'si (Inno Setup) ve GitHub derlemesi |
| `ornek_veri/` | Dummy personel ve sabit nöbet CSV'leri |
| `docs/01-genel-bakis.md` | Amaç, mimari, veri akışı |
| `docs/02-girdi-formatlari.md` | CSV formatları ve ayrıştırma ayrıntıları |
| `docs/03-sert-kurallar.md` | Kesin uyulan kurallar (kısıtlar) |
| `docs/04-adalet-hedefleri.md` | Yumuşak hedefler ve ağırlıkları |
| `docs/05-tatil-ve-ozel-gunler.md` | Hafta sonu, resmi tatil, kırmızı gün mantığı |
| `docs/06-cikti-formati.md` | Excel çıktısının yapısı |
| `docs/07-cli-parametreleri.md` | Komut satırı seçenekleri |
| `docs/08-bilinen-sinirlamalar.md` | Koddaki eksikler, açıklar, riskler |
| `docs/09-masaustu-uygulama-yol-haritasi.md` | Masaüstü uygulaması için mimari ve veri modeli |
| `docs/10-oturum-gecmisi.md` | Bu projede şimdiye kadar yapılanlar |
| `docs/11-ek-kural-onerileri.md` | Kodda olmayan, eklenmesi düşünülebilecek nöbet kuralları |
| `docs/12-masaustu-uygulamasi.md` | Uygulamanın ekranları, kurallar akışı, veri saklama, dağıtım |

## Çalışma kuralları

- Kullanıcıyla Türkçe konuşulur. Koddaki tanımlayıcılar Türkçe (`kisiler`, `alanlar`,
  `izin`, `coz`, `dogrula`); yeni kodda da bu stil korunmalı.
- Alan numaraları **1'den** başlar (kullanıcıya görünen), kod içinde **0'dan** (indeks).
- Yeni bir kural eklendiğinde üç yer birlikte güncellenmeli: model (`coz`),
  bağımsız doğrulama (`dogrula`) ve ilgili `docs/` dosyası; mümkünse `on_kontrol` da.
  Kalıcı kural türü için: `kurallar_kalici` (TANIMLAR, aciklama, derle, ihlaller,
  on_kontrol_kurallar), `cozucu._kurallari_ekle`, `arayuz/kural_duzenle.py`, test, `docs/03`.
- Gerçek personel listesi `personel.csv` (proje kökünde) `.gitignore`'dadır; depoya girmez.
- Claude'a giden kural metninde kişi adları `kurallar.maskele` ile kodlanır; bu korunmalı.
- Python ortamı: düz `.venv`. Proje 19.12.2026'da iCloud ile eşitlenmeyen bir klasöre
  taşındı ve sanal ortam orada yeniden kuruldu. Proje yeniden iCloud'lu bir klasöre
  konursa README'deki `.venv.nosync` yöntemi gerekir (iCloud `.venv`'i buluta taşıyıp Qt'yi bozar).
- GitHub: https://github.com/savasgul/nobet-planlayici (public). Commit e-postası GitHub
  noreply adresi (depo yerel ayarı). Kişisel veri, yol, anahtar konumu depoya yazılmaz.
- Gerçek personel verisi (izin nedenleri, sağlık raporu, gebelik vb.) kişisel ve hassas
  veridir (KVKK). Repoya, örnek dosyalara veya dış servislere konmaz; örneklerde
  hayali isimler kullanılır.
- Çıktı formatı kullanıcının elindeki mevcut bir Excel ekran görüntüsünü taklit eder
  (yeşil başlık/hafta sonu, kırmızı özel gün). Bu görüntü bu klasörde yok; format
  değiştirilecekse kullanıcıya sorulmalı.
