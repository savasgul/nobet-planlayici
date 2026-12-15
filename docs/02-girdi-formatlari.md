# 02 — Girdi Formatları

İki CSV dosyası kullanılır. İkisi için ortak kurallar:

- Kodlama: UTF-8 (BOM'lu da olabilir, `utf-8-sig` ile okunur). Excel'den
  "CSV UTF-8" ya da "CSV (noktalı virgülle ayrılmış)" olarak kaydedilebilir.
- Ayraç otomatik bulunur: ilk satırdaki `;` sayısı `,` sayısından az değilse `;`,
  aksi halde `,`. Eşitlikte `;` seçilir.
- Başlık satırı zorunludur ve sütun adları **küçük harfle, birebir** yazılmalıdır
  (`ad`, `Ad` değil). Sütun sırası önemli değildir; fazla sütunlar yok sayılır.

---

## 1. Personel dosyası (`--personel`, zorunlu)

```
ad;izin_gunleri;alanlar;onceki_nobet
Dr. Ayşe Kara;3 4 10-12;;28.11.2026
Dr. Burak Öztürk;;1 2;30.11.2026
Dr. Cemre Aydın;24-26;;
```

| Sütun | Zorunlu | Anlamı | Örnek |
|---|---|---|---|
| `ad` | Evet | Kişinin adı. Boşsa satır atlanır. | `Dr. Ayşe Kara` |
| `izin_gunleri` | Hayır | O ay nöbet tutamayacağı gün numaraları | `3 4 10-12` |
| `alanlar` | Hayır | Tutabileceği alan numaraları (1–4). Boşsa tüm alanlar. | `1 2` |
| `onceki_nobet` | Hayır | Önceki ayın son nöbet tarihi | `28.11.2026` |

### Sayı listesi yazımı (`izin_gunleri`, `alanlar`)

`sayilari_ayikla` fonksiyonu:

- Ayraç olarak boşluk, `/` ve `,` kabul eder → `3 4`, `3/4`, `3,4` aynıdır.
  (Dosya ayracı `,` ise hücre içinde `,` kullanılmamalı, sütun kayar.)
- Aralık tire ile: `10-12` → 10, 11, 12.
- Ters aralık (`12-10`) sessizce **boş** küme verir.
- Sayı olmayan bir değer (`10.12`, `a`) programı `ValueError` ile durdurur.

### Doğrulamalar

- `izin_gunleri` içinde ayın gün sayısı dışındaki değerler (ör. Şubat'ta 30)
  **sessizce atılır**.
- `alanlar` 1..4 dışında bir değer içerirse hata verir.
- Dosyada hiç geçerli kişi yoksa hata verir.

### Tarih biçimleri (`onceki_nobet`)

Sırayla denenir: `GG.AA.YYYY`, `YYYY-AA-GG`, `GG/AA/YYYY`. Hiçbiri uymazsa hata.

`onceki_nobet` yalnızca planlanan ayın 1'inden **önceki** bir tarihse dikkate alınır
(bkz. `03-sert-kurallar.md`, kural 4).

---

## 2. Sabit nöbet dosyası (`--sabit`, isteğe bağlı)

Önceden belirlenmiş, çözücünün değiştiremeyeceği nöbetler.

```
tarih;alan;ad
01.12.2026;1;Dr. Cemre Aydın
24.12.2026;2;Dr. Jale Tunç
```

| Sütun | Anlamı |
|---|---|
| `tarih` | Nöbet tarihi (yukarıdaki biçimlerden biri). Boşsa satır atlanır. |
| `alan` | Alan numarası (1–4) |
| `ad` | Personel dosyasındakiyle **birebir aynı** ad |

### Doğrulamalar

- Tarih planlanan aya ait değilse hata.
- Ad personel listesinde yoksa hata.
- Alan numarası aralık dışıysa **anlaşılır bir mesaj yok** (çözücüde `KeyError`);
  bkz. `08-bilinen-sinirlamalar.md`.

---

## Örnek dosyalar

`ornek_veri/personel_ornek.csv` (16 hayali doktor) ve `ornek_veri/sabit_ornek.csv`
(3 sabit nöbet). Bunlar izin, alan kısıtı ve önceki ay nöbeti durumlarının hepsini
içerecek şekilde hazırlandı.
