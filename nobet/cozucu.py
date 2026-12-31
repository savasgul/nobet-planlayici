"""CP-SAT modeli (coz) ve çözümden önce anlaşılır ön kontroller (on_kontrol).

Kişi sözlüğü alanları:
    ad          : str
    izin        : set[int]   mazeret/izin günleri (sert: o gün nöbet yok)
    alanlar     : set[int]   tutabildiği alan indeksleri (0'dan)
    onceki      : date|None  önceki ayın son nöbet tarihi
    istenen     : set[int]   nöbet istediği günler (sert: o gün mutlaka nöbet)
    istenmeyen  : set[int]   nöbet istemediği günler (yumuşak: mümkünse nöbet yok)
    onceki_gunler: list[date] önceki ayın nöbet tarihleri (hafta/hafta sonu kuralları için)

Kalıcı kurallar (Ayarlar > Kurallar) kurallar_kalici.derle() ile derlenip `kurallar`
parametresiyle gelir.
"""
from datetime import date, timedelta

from ortools.sat.python import cp_model

from . import birikim
from . import kurallar_kalici as kk
from .takvim import gun_sayisi

# Hedef ağırlıkları (bkz. docs/04-adalet-hedefleri.md)
AGIRLIK_TOPLAM = 100
AGIRLIK_AGIR_GUN = 40
AGIRLIK_ALAN_ROTASYON = 1
AGIRLIK_ISTENMEYEN = 200  # istenmeyen günde nöbet başına ceza
AGIRLIK_KURAL = 200       # "mümkünse" kuralın her ihlali için ceza
AGIRLIK_ORANTILI = 20     # orantılı hedeften sapma (onda bir nöbet başına)
# Birikimli adalet: hedeften (en büyük sapma, toplam sapma) ağırlığı, onda bir nöbet başına.
# Bir nöbetin yer değiştirmesi en çok 180 puan kazandırır; istenmeyen gün cezasının altında kalır.
AGIRLIK_BIRIKIM_TOPLAM = (10, 1)
AGIRLIK_BIRIKIM_AGIR = (2, 2)
# Hafta sonu ile bayram ayrı dengelenirken: ikisinin toplamı da hedefe yakın olsun (en çok 40 puan)
# ve kimse ikisinden de boş kalmasın (kişi başına ceza).
AGIRLIK_BIRIKIM_AGIR_BIRLIKTE = (2, 1)
AGIRLIK_AGIR_TABAN = 100
# Bu iki hedef açıkken istenmeyen gün ve "mümkünse" kural cezası aynı miktarda (40 + 100) artar;
# böylece kişilerin istekleri geçmiş dengesinden önce gelmeye devam eder.
AGIRLIK_ONCELIK_EKI = 40 + AGIRLIK_AGIR_TABAN


def _yasak_gunler(p, yil, ay, min_aralik):
    """Kişinin hiçbir alanda nöbet tutamayacağı günler (izin + ay geçişi dinlenmesi)."""
    n_gun = gun_sayisi(yil, ay)
    ay_basi = date(yil, ay, 1)
    yasak = set(p["izin"])
    if p.get("onceki") and p["onceki"] < ay_basi:
        for g in range(1, n_gun + 1):
            if (date(yil, ay, g) - p["onceki"]).days < min_aralik:
                yasak.add(g)
    return yasak


def tum_yasaklar(kisiler, yil, ay, min_aralik, kurallar=None):
    """Kişi başına nöbet tutamayacağı tüm günler (izin + dinlenme + kesin izne çıkış)."""
    ek = kk.ek_yasaklar(kurallar)
    return [_yasak_gunler(p, yil, ay, min_aralik) | ek.get(k, set()) for k, p in enumerate(kisiler)]


def on_kontrol(kisiler, alan_sayisi, yil, ay, min_aralik, sabit=None, kurallar=None):
    """Çözücüyü çalıştırmadan yakalanabilen çelişkileri insan diliyle döndürür."""
    hatalar = []
    n_gun = gun_sayisi(yil, ay)
    ek = kk.ek_yasaklar(kurallar)
    kapali = kk.kapali_slotlar(kurallar)
    acik = {g: [a for a in range(alan_sayisi) if (g, a) not in kapali] for g in range(1, n_gun + 1)}
    yasaklar = tum_yasaklar(kisiler, yil, ay, min_aralik, kurallar)

    for k, p in enumerate(kisiler):
        ad = p["ad"]
        if not p["alanlar"]:
            hatalar.append(f"{ad}: tutabileceği hiç alan seçili değil.")
        istenen = sorted(p.get("istenen", ()))
        for g in istenen:
            if g in p["izin"]:
                hatalar.append(f"{ad}: {g}. gün hem mazeretli hem nöbet istenen gün.")
            elif g in ek.get(k, ()):
                hatalar.append(f"{ad}: {g}. gün nöbet istenen gün ama izne çıkış kuralına göre "
                               "nöbetsiz kalmalı (izin öncesi).")
            elif g in yasaklar[k]:
                hatalar.append(
                    f"{ad}: {g}. gün istenen nöbet, önceki ayın son nöbetine "
                    f"({p['onceki']:%d.%m.%Y}) çok yakın."
                )
            if g in p.get("istenmeyen", ()):
                hatalar.append(f"{ad}: {g}. gün hem isteniyor hem istenmiyor.")
        for a, b in zip(istenen, istenen[1:]):
            if b - a < min_aralik:
                hatalar.append(
                    f"{ad}: istenen {a}. ve {b}. günler arasında en az {min_aralik} gün olmalı."
                )

    # Bir günde istenen kişi sayısı (açık) alan sayısını geçemez
    for g in range(1, n_gun + 1):
        isteyen = [p["ad"] for p in kisiler if g in p.get("istenen", ())]
        if len(isteyen) > len(acik[g]):
            hatalar.append(
                f"{g}. gün {len(isteyen)} kişi nöbet istiyor ama {len(acik[g])} açık alan var: "
                + ", ".join(isteyen)
            )

    # Kapasite: her gün her açık alan için uygun en az bir kişi olmalı
    for g in range(1, n_gun + 1):
        musait = [k for k in range(len(kisiler)) if g not in yasaklar[k]]
        if len(musait) < len(acik[g]):
            hatalar.append(
                f"{g}. gün yalnızca {len(musait)} kişi müsait, {len(acik[g])} alan doldurulamaz."
            )
            continue
        for a in acik[g]:
            if not any(a in kisiler[k]["alanlar"] for k in musait):
                hatalar.append(f"{g}. gün {a + 1}. alan için uygun (müsait ve yetkin) kimse yok.")

    # Toplam kapasite: kişi başı en çok ceil(müsait gün / aralık) nöbet
    toplam_kapasite = 0
    for k in range(len(kisiler)):
        musait_gun = n_gun - len(yasaklar[k])
        toplam_kapasite += -(-musait_gun // min_aralik) if musait_gun > 0 else 0
    vardiya = sum(len(v) for v in acik.values())
    if toplam_kapasite < vardiya:
        hatalar.append(
            f"Kişi sayısı yetersiz: {vardiya} vardiya var, dinlenme kuralıyla "
            f"seçili kişiler en fazla yaklaşık {toplam_kapasite} vardiya tutabilir."
        )

    for (g, a), k in (sabit or {}).items():
        p = kisiler[k]
        if not 0 <= a < alan_sayisi:
            hatalar.append(f"Sabit nöbet: {g}. gün için alan numarası ({a + 1}) geçersiz.")
        elif (g, a) in kapali:
            hatalar.append(f"Sabit nöbet: {g}. gün {a + 1}. alan kapalı.")
        elif g in yasaklar[k]:
            hatalar.append(f"Sabit nöbet: {p['ad']} {g}. gün mazeretli/dinlenmede.")
        elif a not in p["alanlar"]:
            hatalar.append(f"Sabit nöbet: {p['ad']} {a + 1}. alanda nöbet tutamıyor.")

    hatalar += kk.on_kontrol_kurallar(kisiler, kurallar, yasaklar,
                                      {g: len(v) for g, v in acik.items()}, yil, ay, min_aralik)
    return hatalar


def coz(kisiler, alan_sayisi, yil, ay, agir_gunler, min_aralik, sure, seed,
        sabit=None, cozucu_kaydet=None, isci_sayisi=8, kurallar=None):
    """Çizelgeyi çözer. Dönüş: ({(gün, alan_idx): kişi_idx} | None, durum adı).

    Kapalı alan-gün hücreleri çizelgede yer almaz.
    cozucu_kaydet: CpSolver nesnesini alan bir fonksiyon (arayüzden iptal için).
    kurallar: kurallar_kalici.derle() çıktısı.
    """
    n_gun = gun_sayisi(yil, ay)
    gunler = range(1, n_gun + 1)
    N, A = len(kisiler), alan_sayisi

    m = cp_model.CpModel()
    x = {
        (k, g, a): m.NewBoolVar(f"x_{k}_{g}_{a}")
        for k in range(N)
        for g in gunler
        for a in range(A)
    }

    # --- Sert kurallar ------------------------------------------------------
    # 1) Mazeret/izin günlerinde, ay geçişi dinlenmesinde ve yetkin olmadığı
    #    alanlarda nöbet yok
    yasaklar = tum_yasaklar(kisiler, yil, ay, min_aralik, kurallar)
    for k, p in enumerate(kisiler):
        yasak = yasaklar[k]
        for g in gunler:
            for a in range(A):
                if g in yasak or a not in p["alanlar"]:
                    m.Add(x[k, g, a] == 0)

    # 2) Her gün her (açık) alanda tam 1 kişi; kapalı alan-günlerde kimse yok
    kapali = kk.kapali_slotlar(kurallar)
    for g in gunler:
        for a in range(A):
            if (g, a) in kapali:
                m.Add(sum(x[k, g, a] for k in range(N)) == 0)
            else:
                m.AddExactlyOne(x[k, g, a] for k in range(N))

    # 2b) Önceden belirlenmiş (sabit) nöbetler
    for (g, a), k in (sabit or {}).items():
        m.Add(x[k, g, a] == 1)

    # 2c) Nöbet istenen günler: kişi o gün bir alanda mutlaka nöbetçi
    for k, p in enumerate(kisiler):
        for g in p.get("istenen", ()):
            if 1 <= g <= n_gun:
                m.Add(sum(x[k, g, a] for a in range(A)) == 1)

    # 3) Bir kişi, min_aralik günlük herhangi bir pencerede en fazla 1 nöbet
    #    (aynı güne iki alan da dahil; nöbet sonrası dinlenme kuralı)
    for k in range(N):
        for bas in gunler:
            pencere = [
                x[k, g, a]
                for g in range(bas, min(bas + min_aralik, n_gun + 1))
                for a in range(A)
            ]
            m.Add(sum(pencere) <= 1)

    # --- Adalet ve tercihler (yumuşak hedefler) ----------------------------
    def yayilim(ifadeler, ad):
        """En çok ile en az arasındaki farkı döndürür (küçük olsun istenir)."""
        mx = m.NewIntVar(0, n_gun * A, f"mx_{ad}")
        mn = m.NewIntVar(0, n_gun * A, f"mn_{ad}")
        for e in ifadeler:
            m.Add(e <= mx)
            m.Add(e >= mn)
        d = m.NewIntVar(0, n_gun * A, f"d_{ad}")
        m.Add(d == mx - mn)
        return d

    toplam = [sum(x[k, g, a] for g in gunler for a in range(A)) for k in range(N)]
    agir = [sum(x[k, g, a] for g in agir_gunler for a in range(A)) for k in range(N)]

    def sapma(ifadeler, hedefler, ad, agirlik_max, agirlik_toplam):
        """Kişi başı hedeften sapma cezası (onda bir nöbet biriminde)."""
        sapmalar = []
        for k in range(N):
            s_k = m.NewIntVar(0, 10 * n_gun * A, f"sapma_{ad}_{k}")
            m.AddAbsEquality(s_k, 10 * ifadeler[k] - round(10 * hedefler[k]))
            sapmalar.append(s_k)
        en_buyuk = m.NewIntVar(0, 10 * n_gun * A, f"sapma_{ad}_max")
        m.AddMaxEquality(en_buyuk, sapmalar)
        return agirlik_max * en_buyuk + agirlik_toplam * sum(sapmalar)

    vardiya = n_gun * A - len(kapali)
    musait = [n_gun - len(yasaklar[k]) for k in range(N)]
    orantili, bk = kk.orantili_mi(kurallar), kk.birikimli(kurallar)
    olcutler = bk["olcutler"] if bk else ()
    if bk:
        bayram = {g for g in agir_gunler if g in bk["kirmizi"]}
        gun_kumesi = {birikim.HAFTA_SONU: set(agir_gunler) - bayram, birikim.BAYRAM: bayram}
        acik = {birikim.TOPLAM: vardiya,
                **{o: sum(1 for g in gk for a in range(A) if (g, a) not in kapali)
                   for o, gk in gun_kumesi.items()}}
        hedefler = birikim.hedefler(acik, musait if orantili else [1] * N,
                                    kk.aylik_sinirlar(kurallar, N, n_gun), bk["telafi"])

    # Ağır günler: birikimli adalet hafta sonu ya da bayramı dengeliyorsa ikisi ayrı hedeflenir
    oncelik_eki = 0
    if kk.agir_dengelenir(kurallar):
        hedef = 0
        oncelik_eki = AGIRLIK_ONCELIK_EKI
        for o, gk in gun_kumesi.items():
            if gk:
                say = [sum(x[k, g, a] for g in gk for a in range(A)) for k in range(N)]
                hedef += sapma(say, hedefler[o], o, *AGIRLIK_BIRIKIM_AGIR)
        if all(gun_kumesi.values()):
            birlikte = [h + b for h, b in zip(hedefler[birikim.HAFTA_SONU], hedefler[birikim.BAYRAM])]
            hedef += sapma(agir, birlikte, "agir", *AGIRLIK_BIRIKIM_AGIR_BIRLIKTE)
        # Hedefi yarım nöbete inen kişide 0 ile 1 neredeyse eşit puandır; taban 1'i seçtirir
        for k in sorted(kk.agir_taban_kisileri(kisiler, kurallar, yil, ay)):
            bos = m.NewBoolVar(f"agir_bos_{k}")
            m.Add(agir[k] + bos >= 1)
            hedef += AGIRLIK_AGIR_TABAN * bos
    else:
        hedef = AGIRLIK_AGIR_GUN * yayilim(agir, "agir")

    if birikim.TOPLAM in olcutler:
        hedef += sapma(toplam, hedefler[birikim.TOPLAM], "toplam", *AGIRLIK_BIRIKIM_TOPLAM)
    elif orantili:
        # Hedef nöbet sayısı müsait gün sayısıyla orantılı; en büyük sapma küçük olsun
        M = sum(musait) or 1
        hedef += sapma(toplam, [vardiya * mg / M for mg in musait], "toplam", AGIRLIK_ORANTILI, 1)
    else:
        hedef += AGIRLIK_TOPLAM * yayilim(toplam, "toplam")

    # Herkes alanlar arasında dönsün: kişi başına alanlar arası fark küçük olsun
    for k in range(N):
        alan_say = [sum(x[k, g, a] for g in gunler) for a in range(A) if a in kisiler[k]["alanlar"]]
        if len(alan_say) > 1:
            hedef += AGIRLIK_ALAN_ROTASYON * yayilim(alan_say, f"alan_{k}")

    # İstenmeyen günde nöbet cezası
    for k, p in enumerate(kisiler):
        for g in p.get("istenmeyen", ()):
            if 1 <= g <= n_gun:
                hedef += (AGIRLIK_ISTENMEYEN + oncelik_eki) * sum(x[k, g, a] for a in range(A))

    hedef += (AGIRLIK_KURAL + oncelik_eki) * sum(_kurallari_ekle(m, x, kurallar or [], kisiler, A, yil, ay, toplam))

    m.Minimize(hedef)

    s = cp_model.CpSolver()
    s.parameters.max_time_in_seconds = sure
    s.parameters.num_workers = isci_sayisi
    s.parameters.random_seed = seed
    if cozucu_kaydet:
        cozucu_kaydet(s)
    durum = s.Solve(m)
    if durum not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None, s.StatusName(durum)

    cizelge = {}
    for g in gunler:
        for a in range(A):
            for k in range(N):
                if s.Value(x[k, g, a]):
                    cizelge[(g, a)] = k
    return cizelge, s.StatusName(durum)


def _kurallari_ekle(m, x, kurallar, kisiler, A, yil, ay, toplam):
    """Derlenmiş kalıcı kuralları modele ekler. Dönüş: 'mümkünse' kuralların ceza terimleri."""
    n_gun = gun_sayisi(yil, ay)
    gunler = range(1, n_gun + 1)
    N = len(kisiler)
    # o gün nöbetçi mi (dinlenme kuralı sayesinde 0/1)
    d = {(k, g): sum(x[k, g, a] for a in range(A)) for k in range(N) for g in gunler}
    cezalar = []
    sayac = [0]

    def bool_var():
        sayac[0] += 1
        return m.NewBoolVar(f"kural_{sayac[0]}")

    def fazla(ifade, sinir):
        """max(0, ifade - sinir) için ceza değişkeni."""
        sayac[0] += 1
        v = m.NewIntVar(0, n_gun * A, f"fazla_{sayac[0]}")
        m.Add(v >= ifade - sinir)
        return v

    hs_haftalari = kk.hafta_sonu_haftalari(yil, ay)
    hs_var = {}

    def hafta_sonu_nobeti(k, h):
        if (k, h) not in hs_var:
            v = bool_var()
            for g in hs_haftalari[h]:
                m.Add(v >= d[k, g])
            m.Add(v <= sum(d[k, g] for g in hs_haftalari[h]))
            hs_var[k, h] = v
        return hs_var[k, h]

    for kural in kurallar:
        t, kesin = kural["tur"], kural["kesin"]
        if t == "ayni_gun_olmasin":
            i, j = kural["k"]
            for g in gunler:
                if kesin:
                    m.Add(d[i, g] + d[j, g] <= 1)
                else:
                    v = bool_var()
                    m.Add(v >= d[i, g] + d[j, g] - 1)
                    cezalar.append(v)
        elif t == "birlikte":
            i, j = kural["k"]
            for g in kural["gunler"]:
                if kesin:
                    m.Add(d[i, g] == 1)
                    m.Add(d[j, g] == 1)
                else:
                    v = bool_var()
                    m.Add(v >= 1 - d[i, g])
                    m.Add(v >= 1 - d[j, g])
                    cezalar.append(v)
        elif t == "kisi_sinir":
            k = kural["k"]
            if kesin:
                if kural["en_az"]:
                    m.Add(toplam[k] >= kural["en_az"])
                if kural["en_cok"] is not None:
                    m.Add(toplam[k] <= kural["en_cok"])
            else:
                if kural["en_az"]:
                    cezalar.append(fazla(kural["en_az"], toplam[k]))
                if kural["en_cok"] is not None:
                    cezalar.append(fazla(toplam[k], kural["en_cok"]))
        elif t == "genel_en_cok":
            for k in range(N):
                if kesin:
                    m.Add(toplam[k] <= kural["en_cok"])
                else:
                    cezalar.append(fazla(toplam[k], kural["en_cok"]))
        elif t == "haftalik_en_cok":
            for k, p in enumerate(kisiler):
                onceki = kk._onceki_hafta_sayilari(p)
                for h, hg in kk.haftalar(yil, ay).items():
                    ifade = sum(d[k, g] for g in hg) + onceki.get(h, 0)
                    if kesin:
                        m.Add(ifade <= kural["en_cok"])
                    else:
                        cezalar.append(fazla(ifade, kural["en_cok"]))
        elif t == "ardisik_hafta_sonu":
            haftalar = sorted(hs_haftalari)
            for k, p in enumerate(kisiler):
                onceki = kk._onceki_hafta_sonlari(p)
                for h in haftalar:
                    simdi = hafta_sonu_nobeti(k, h)
                    gecen = h - timedelta(days=7)
                    if gecen in hs_haftalari:
                        once = hafta_sonu_nobeti(k, gecen)
                    elif gecen in onceki:
                        once = 1
                    else:
                        continue
                    if kesin:
                        m.Add(simdi + once <= 1)
                    else:
                        v = bool_var()
                        m.Add(v >= simdi + once - 1)
                        cezalar.append(v)
        elif t == "izne_cikis" and not kesin:  # kesin olanı yasak günlere eklendi
            for k, yasak in kural["yasak"].items():
                cezalar.extend(d[k, g] for g in yasak)
        # alan_kapali, orantili ve birikimli coz() içinde ele alınır
    return cezalar


def istenmeyen_ihlalleri(cizelge, kisiler):
    """{kişi_idx: [istenmeyen olduğu halde nöbet yazılan günler]}"""
    sonuc = {}
    for (g, _a), k in cizelge.items():
        if g in kisiler[k].get("istenmeyen", ()):
            sonuc.setdefault(k, []).append(g)
    return {k: sorted(v) for k, v in sonuc.items()}
