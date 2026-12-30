# 11 — Ek Kural Önerileri (Kodda Olmayanlar)

Mevcut programda bulunmayan, doktor nöbet listelerinde sık karşılaşılan kurallar.
✅ işaretliler uygulandı (K1–K10 için bkz. `03` "Kalıcı kurallar").
Diğerleri için bölümde geçerli olup olmadığı sorulmalı. **[S]** = sert kural olmaya aday, **[Y]** = yumuşak hedef olmaya aday.

> Mevzuatla ilgili maddeler (gebelik, emzirme, nöbet ertesi izin, aylık sınır, ücret)
> burada genel hatlarıyla yazıldı. Sayısal değerler koda girmeden önce güncel
> mevzuat ve kurum yönergesiyle doğrulanmalı ve **ayarlanabilir** tutulmalı.

## A. Kişi ve kıdem

1. **[S] Unvan/kıdem karışımı:** Her gün en az bir uzman ya da kıdemli asistan bulunsun;
   iki yeni asistan aynı gün yalnız kalmasın.
2. **[S] Alan için en düşük kıdem:** Ör. YBÜ'ye ilk 6 ayındaki asistan yazılmasın;
   Kadın Doğum için obstetrik anestezi deneyimi gereksin. (Şimdiki `alanlar` sütunu
   bunu elle karşılıyor; kıdemden otomatik türetilebilir.)
3. ✅ **[S] Kişiye özel aylık üst sınır / hedef:** (K3) Bölüm başkanı, idari görevli, yarı zamanlı
   ya da dış rotasyondaki kişi için farklı nöbet sayısı.
4. ✅ **[S] Aylık genel üst sınır:** (K4) Kurumun/mevzuatın öngördüğü en fazla nöbet sayısı.
5. **[Y] Eğitim gereği en az alan sayısı:** Asistan ay içinde her alanda en az X nöbet tutsun.

## B. İzin ve müsaitlik

6. **İzin türleri ayrımı:** yıllık izin, sağlık raporu, kongre, sınav, dış rotasyon,
   mazeret. Raporlar ve kongreler adalet hesabında farklı ele alınabilir.
7. ✅ **[Y] Tercihler (yumuşak izin):** (istenen/istenmeyen günler) "Bu gün tutmak istemiyorum" / "bu gün tutmak
   istiyorum". Kesin izinden ayrı, ağırlıklı.
8. ✅ **[S] İzin öncesi/sonrası tampon:** (K7, izne çıkış alışkanlığıyla) İzinden bir gün önce nöbet yazılmasın
   (izne nöbet ertesi çıkılmasın) — bölüm tercihine bağlı.
9. ✅ **[Y] Orantılı adalet:** (K9) Hedef nöbet sayısı, kişinin o ay müsait olduğu gün
   sayısıyla orantılı olsun (şu an herkes aynı sayıya çekiliyor).
10. **[S] Gebelik ve emzirme dönemi:** Mevzuattaki gece nöbeti muafiyetleri/kısıtları
    (dönemi ve kapsamı doğrulanmalı).

## C. Dinlenme ve yük

11. **[S] Nöbet ertesi izin:** Nöbet ertesi gün mesai/ameliyat listesine yazılmama.
    Çizelge ameliyat/poliklinik planıyla entegre olacaksa gerekli.
12. **[S] Alan bazlı dinlenme süresi:** YBÜ 24 saat nöbeti ile ameliyathane nöbeti
    sonrası farklı en az aralık.
13. ✅ **[S/Y] Ardışık hafta sonu sınırı:** (K5) Üst üste iki hafta sonu nöbet yok / az olsun.
14. **[S] Aynı hafta sonunda tek nöbet:** Cumartesi ve Pazar ikisi birden olmasın
    (`min_aralik ≥ 2` ise zaten sağlanıyor; aralık düşürülürse gerekir).
15. **[Y] Ay içine yayılım:** Nöbetler ayın başına ya da sonuna yığılmasın.
16. ✅ **[Y] Haftalık üst sınır:** (K6) Bir takvim haftasında en fazla N nöbet.

## D. Gün türleri ve ağırlıklar

17. **[Y] Gün ağırlıkları:** Bayram > resmi tatil > Pazar > Cumartesi > Cuma > hafta içi.
    Adalet "sayı" yerine "puan" üzerinden.
18. **[Y] Haftanın günü dağılımı:** Herkese benzer sayıda Cuma, Pazartesi vb.
19. **Arife ve yarım günler:** 28 Ekim ve dini bayram arifeleri.
20. **Yıllık tatil takvimi:** Dini bayram tarihleri her yıl için bir kez girilip
    saklansın; `--ozel` ile her ay elle verilmesin.
21. **[Y] Özel gün rotasyonu:** Yılbaşı ve bayramlar yıllar içinde dönüşümlü dağıtılsın
    (geçen bayram tutan bu bayram tutmasın).

## E. Aylar arası süreklilik

22. ✅ **[Y] Birikimli adalet:** (K10, 30.12.2026) Önceki ayların toplam/hafta sonu/bayram açığı bu aya
    aktarılsın (yıllık denge).
23. ✅ **Otomatik ay geçişi:** (arşivden) Önceki ayın son nöbetleri bir sonraki ay için kendiliğinden
    `onceki_nobet` olsun.

## F. Kişiler arası ilişkiler

24. ✅ **[S] Aynı gün olmasın:** (K1; ayrıca Mazeretler'den bu aya özel) Ör. evli çiftler (çocuk bakımı) ya da aynı küçük ekipteki
    iki kişi aynı gün nöbette olmasın.
25. ✅ **[Y] Birlikte olsun:** (K2, belirli günlerde) Eğitim için yeni asistan ile belirli bir kıdemli eşleşsin.

## G. Vardiya yapısı

26. **Gündüz/gece ya da 08–16 / 16–08 ayrımı:** Bazı alanlarda hafta içi yalnızca gece
    nöbeti, hafta sonu 24 saat.
27. **Alanın günlük kişi sayısı:** Bazı alanlar/günler için 2 kişi (ör. yoğun gün).
28. **İcap nöbeti:** Evden çağrıya hazır bekleme; ayrı sütun, ayrı adalet hesabı.
29. ✅ **Alan kapanması:** (K8) Bazı günlerde bir alan kapalı (ör. Kadın Doğum ameliyathanesi
    belirli günlerde nöbetsiz).

## H. Süreç ve yönetim

30. **Nöbet değişimi (takas):** İki kişi arası değişim talebi, kurallara uygunluğun
    anında kontrolü, onay ve kayıt.
31. **En az bozulmayla yeniden planlama:** Yayınlanmış çizelgede biri rapor alırsa
    yalnızca gereken kısım değişsin.
32. **Onay ve yayın:** taslak → sorumlu onayı → yayın → kilit; sürüm geçmişi.
33. **Nöbet ücreti/puan raporu:** Hafta içi ve hafta sonu/bayram nöbetlerinin ayrı
    sayılması (ödeme ve döner sermaye hesaplarında farklı ele alınır).
34. **Kişiye özel çıktı:** Her doktorun kendi nöbet günleri (PDF, takvim dosyası).
35. **Gizlilik (KVKK):** İzin nedeni, rapor, gebelik gibi bilgiler hassas veri;
    yerelde ve mümkünse şifreli saklanmalı, çizelge çıktısına yansımamalı.

## Uygulamaya geçerken

Her yeni kural için:

1. `cozucu` modeline sert kısıt ya da ağırlıklı hedef olarak eklenir.
2. `dogrula` fonksiyonuna bağımsız kontrolü eklenir.
3. Ayarlanabilir değerler `Ayarlar` tablosuna (bkz. `09`) taşınır.
4. Kural `03` ya da `04` belgesine taşınır, bu listeden "uygulandı" diye işaretlenir.
