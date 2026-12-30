# Nöbet Planlayıcı

Hastane bölümleri için **aylık doktor nöbet çizelgesini otomatik hazırlayan** macOS
ve Windows masaüstü uygulaması. Çizelge, kesin kurallara (izin/mazeret, dinlenme aralığı, alan
yetkinliği, istenen günler) uyarak ve nöbet yükünü kişiler arasında olabildiğince eşit
dağıtarak Excel'e yazılır.

![Ana pencere](docs/gorseller/ana-pencere.png)

## Özellikler

- Ay ve yıl seçimi; nöbete dahil olacak kişileri checkbox ile seçme
- Kişi ve nöbet alanı yönetimi (varsayılan 4 alan; ekle / sil / yeniden adlandır)
- **Mazeretler metin alanı:** "Ayşe 3-5 arası mazeretli, 12'de nöbet istiyor; Burak hafta
  sonları istemiyor" gibi serbest Türkçe cümleler. Claude (Anthropic API) bunları kişi
  bazında mazeret / nöbet istenen / nöbet istenmeyen günlere çevirir; kullanıcı onaylar.
  Kişi adları gönderilmeden önce `K01, K02…` kodlarına çevrilir.
- **Kalıcı kurallar** (Ayarlar > Kurallar): iki kişi aynı gün nöbet tutmasın, belirli
  günlerde birlikte, kişiye özel / genel aylık sınır, üst üste hafta sonu, haftalık sınır,
  izne çıkış, alan kapalı günler, orantılı adalet, geçmiş ayları dengeleyen birikimli
  adalet. Her biri "Kesin" ya da "Mümkünse".
- Çizelgeyi **Google OR-Tools** (CP-SAT) yerelde hesaplar: kesin kurallar asla çiğnenmez,
  ardından bağımsız bir doğrulamadan geçer.
- Excel çıktısı Masaüstü'ne: günlük çizelge (hafta sonu yeşil, bayram kırmızı) + Özet
- **Yıllık döküm:** her kişinin ay ay hafta içi / hafta sonu / bayram nöbet sayıları
- Daha önce hazırlanmış aylık Excel'leri içe aktarma
- İnternetsiz çalışma: API anahtarı yoksa basit yerel ayrıştırıcı

📖 **[Kullanım Kılavuzu](KULLANIM-KILAVUZU.md)**

## Kurulum (kullanıcılar için)

**Mac:** [Releases](../../releases) sayfasından `NobetPlanlayici.dmg` dosyasını indirin, açın ve
uygulamayı Applications klasörüne sürükleyin. İlk açılışta macOS engellerse **Sistem Ayarları →
Gizlilik ve Güvenlik → Yine de Aç** (macOS 14 ve öncesinde simgeye sağ tık → Aç)
(uygulama Apple Developer ID ile imzalı değildir).

Hazır paket **Apple Silicon** (M1 ve sonrası) Mac'ler içindir. Intel Mac için aşağıdaki
"Paketleme" adımını bir Intel Mac'te çalıştırın.

**Windows** (10/11, 64 bit): [Releases](../../releases) sayfasından
`NobetPlanlayici-Kurulum.exe` dosyasını indirip çalıştırın. SmartScreen uyarırsa **Ek bilgi →
Yine de çalıştır** (yayımcı imzası yoktur). Yönetici parolası gerekmez.

Mazeretleri Claude ile yorumlatmak için bir [Anthropic API anahtarı](https://console.anthropic.com/)
gerekir (Ayarlar > Genel). Bir yorumlama yaklaşık 0,03 dolar tutar. Anahtar olmadan da
uygulama çalışır.

## Geliştirme

```bash
git clone https://github.com/savasgul/nobet-planlayici.git
cd nobet-planlayici
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

.venv/bin/python uygulama.py                     # uygulamayı başlat
.venv/bin/python -m unittest discover tests -v   # testler
./paketle.sh                                     # dist/ altında .app ve .dmg üretir (Mac)
powershell -File windows\paketle.ps1             # kurulum .exe'si üretir (Windows + Inno Setup 6)
```

> Proje klasörü iCloud ile eşitlenen bir yerdeyse (Masaüstü/Belgeler) sanal ortamı
> `.venv.nosync` adıyla kurup `.venv` adında kısayol verin; aksi halde iCloud kütüphane
> dosyalarını buluta taşıyıp Qt'nin açılmasını bozabilir:
> `python3 -m venv .venv.nosync && ln -s .venv.nosync .venv`

Komut satırı sürümü de korunur:

```bash
.venv/bin/python nobet_planlayici.py --yil 2026 --ay 12 \
  --personel ornek_veri/personel_ornek.csv --sabit ornek_veri/sabit_ornek.csv --ozel 31
```

### Proje yapısı

| Yol | İçerik |
|---|---|
| `uygulama.py` | Masaüstü uygulamasının girişi |
| `arayuz/` | PySide6 pencereleri (ana pencere, ayarlar, kural önizleme) |
| `nobet/` | Çekirdek: çözücü (`cozucu`), doğrulama, Excel, mazeret yorumlama (`kurallar`: Claude + yerel), kalıcı kurallar (`kurallar_kalici`), veri saklama |
| `nobet_planlayici.py` | Komut satırı arayüzü |
| `windows/` | Windows paketleme betiği ve kurulum tanımı (Inno Setup) |
| `.github/workflows/windows.yml` | GitHub'da Windows testi ve kurulum .exe'si üretimi |
| `tests/` | Birim testleri |
| `docs/` | Kurallar, adalet hedefleri, veri modeli, karar geçmişi |
| `ornek_veri/` | Hayali isimlerle örnek personel verisi |
| `CLAUDE.md` | Claude Code ile çalışırken proje hafızası |

Kuralların ve tasarım kararlarının ayrıntısı `docs/` altındadır
(`03-sert-kurallar.md`, `04-adalet-hedefleri.md`, `12-masaustu-uygulamasi.md`).

## Gizlilik

Gerçek personel verisi (isimler, mazeret günleri) yalnızca kullanıcının bilgisayarında,
`~/Library/Application Support/NobetPlanlayici` (Windows: `%LOCALAPPDATA%\NobetPlanlayici`)
klasöründe tutulur ve bu depoya girmez.
Örnek verilerdeki isimler hayalidir.
