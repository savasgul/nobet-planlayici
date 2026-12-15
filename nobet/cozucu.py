"""CP-SAT modeli (coz) ve çözümden önce anlaşılır ön kontroller (on_kontrol).

Kişi sözlüğü alanları:
    ad          : str
    izin        : set[int]   mazeret/izin günleri (sert: o gün nöbet yok)
    alanlar     : set[int]   tutabildiği alan indeksleri (0'dan)
    onceki      : date|None  önceki ayın son nöbet tarihi
    istenen     : set[int]   nöbet istediği günler (sert: o gün mutlaka nöbet)
    istenmeyen  : set[int]   nöbet istemediği günler (yumuşak: mümkünse nöbet yok)
"""
from datetime import date

from ortools.sat.python import cp_model

from .takvim import gun_sayisi

# Hedef ağırlıkları (bkz. docs/04-adalet-hedefleri.md)
AGIRLIK_TOPLAM = 100
AGIRLIK_AGIR_GUN = 40
AGIRLIK_ALAN_ROTASYON = 1
AGIRLIK_ISTENMEYEN = 200  # istenmeyen günde nöbet başına ceza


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


def on_kontrol(kisiler, alan_sayisi, yil, ay, min_aralik, sabit=None):
    """Çözücüyü çalıştırmadan yakalanabilen çelişkileri insan diliyle döndürür."""
    hatalar = []
    n_gun = gun_sayisi(yil, ay)
    yasaklar = [_yasak_gunler(p, yil, ay, min_aralik) for p in kisiler]

    for k, p in enumerate(kisiler):
        ad = p["ad"]
        if not p["alanlar"]:
            hatalar.append(f"{ad}: tutabileceği hiç alan seçili değil.")
        istenen = sorted(p.get("istenen", ()))
        for g in istenen:
            if g in p["izin"]:
                hatalar.append(f"{ad}: {g}. gün hem mazeretli hem nöbet istenen gün.")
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

    # Bir günde istenen kişi sayısı alan sayısını geçemez
    for g in range(1, n_gun + 1):
        isteyen = [p["ad"] for p in kisiler if g in p.get("istenen", ())]
        if len(isteyen) > alan_sayisi:
            hatalar.append(
                f"{g}. gün {len(isteyen)} kişi nöbet istiyor ama {alan_sayisi} alan var: "
                + ", ".join(isteyen)
            )

    # Kapasite: her gün her alan için uygun en az bir kişi olmalı
    for g in range(1, n_gun + 1):
        musait = [k for k in range(len(kisiler)) if g not in yasaklar[k]]
        if len(musait) < alan_sayisi:
            hatalar.append(
                f"{g}. gün yalnızca {len(musait)} kişi müsait, {alan_sayisi} alan doldurulamaz."
            )
            continue
        for a in range(alan_sayisi):
            if not any(a in kisiler[k]["alanlar"] for k in musait):
                hatalar.append(f"{g}. gün {a + 1}. alan için uygun (müsait ve yetkin) kimse yok.")

    # Toplam kapasite: kişi başı en çok ceil(müsait gün / aralık) nöbet
    toplam_kapasite = 0
    for k in range(len(kisiler)):
        musait_gun = n_gun - len(yasaklar[k])
        toplam_kapasite += -(-musait_gun // min_aralik) if musait_gun > 0 else 0
    if toplam_kapasite < n_gun * alan_sayisi:
        hatalar.append(
            f"Kişi sayısı yetersiz: {n_gun * alan_sayisi} vardiya var, dinlenme kuralıyla "
            f"seçili kişiler en fazla yaklaşık {toplam_kapasite} vardiya tutabilir."
        )

    for (g, a), k in (sabit or {}).items():
        p = kisiler[k]
        if not 0 <= a < alan_sayisi:
            hatalar.append(f"Sabit nöbet: {g}. gün için alan numarası ({a + 1}) geçersiz.")
        elif g in yasaklar[k]:
            hatalar.append(f"Sabit nöbet: {p['ad']} {g}. gün mazeretli/dinlenmede.")
        elif a not in p["alanlar"]:
            hatalar.append(f"Sabit nöbet: {p['ad']} {a + 1}. alanda nöbet tutamıyor.")
    return hatalar


def coz(kisiler, alan_sayisi, yil, ay, agir_gunler, min_aralik, sure, seed,
        sabit=None, cozucu_kaydet=None, isci_sayisi=8):
    """Çizelgeyi çözer. Dönüş: ({(gün, alan_idx): kişi_idx} | None, durum adı).

    cozucu_kaydet: CpSolver nesnesini alan bir fonksiyon (arayüzden iptal için).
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
    for k, p in enumerate(kisiler):
        yasak = _yasak_gunler(p, yil, ay, min_aralik)
        for g in gunler:
            for a in range(A):
                if g in yasak or a not in p["alanlar"]:
                    m.Add(x[k, g, a] == 0)

    # 2) Her gün her alanda tam 1 kişi
    for g in gunler:
        for a in range(A):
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

    hedef = AGIRLIK_TOPLAM * yayilim(toplam, "toplam") + AGIRLIK_AGIR_GUN * yayilim(agir, "agir")

    # Herkes alanlar arasında dönsün: kişi başına alanlar arası fark küçük olsun
    for k in range(N):
        alan_say = [sum(x[k, g, a] for g in gunler) for a in range(A) if a in kisiler[k]["alanlar"]]
        if len(alan_say) > 1:
            hedef += AGIRLIK_ALAN_ROTASYON * yayilim(alan_say, f"alan_{k}")

    # İstenmeyen günde nöbet cezası
    for k, p in enumerate(kisiler):
        for g in p.get("istenmeyen", ()):
            if 1 <= g <= n_gun:
                hedef += AGIRLIK_ISTENMEYEN * sum(x[k, g, a] for a in range(A))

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


def istenmeyen_ihlalleri(cizelge, kisiler):
    """{kişi_idx: [istenmeyen olduğu halde nöbet yazılan günler]}"""
    sonuc = {}
    for (g, _a), k in cizelge.items():
        if g in kisiler[k].get("istenmeyen", ()):
            sonuc.setdefault(k, []).append(g)
    return {k: sorted(v) for k, v in sonuc.items()}
