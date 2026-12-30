"""Ana pencere: ay/yıl, kişi seçimi, özel günler, mazeretler, çizelge oluşturma."""
import os
import time
from datetime import date

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QGridLayout, QGroupBox, QHBoxLayout, QInputDialog, QLabel,
    QListWidget, QListWidgetItem, QMainWindow, QMessageBox, QPlainTextEdit, QProgressBar,
    QPushButton, QSpinBox, QToolButton, QVBoxLayout, QWidget,
)

from nobet import SURUM
from nobet.cikti import bos_yol, yillik_excel_yaz
from nobet.depo import Depo, api_anahtari_oku
from nobet.girdi import aylik_excel_oku
from nobet.kurallar import ClaudeHatasi, claude_yorumla, yerel_yorumla
from nobet.planlama import cozucu_girdisi, plan_olustur
from nobet.takvim import (
    AY_ADLARI, dini_bayram_bilinir_mi, gun_sayisi, resmi_tatiller, tatil_adi,
)

from .ayarlar import AyarlarPenceresi
from .isci import Isci
from .kural_onizleme import KuralOnizleme
from .sistem import MASAUSTU, dosyayi_goster

KURAL_ORNEGI = """Örnek:
Dr. Ayşe Kara 3-5 arası mazeretli, 12'de nöbet istiyor.
Burak Öztürk hafta sonları nöbet istemiyor.
Cemre Aydın 24-26 izinli; 31'inde tutmak istemiyor.
İlker Şen ayın 20'sinde nöbet istiyor, cumaları istemiyor.

Mazeret nedeni (rapor, gebelik vb.) yazmayın; yalnızca günler gerekir."""


class AnaPencere(QMainWindow):
    def __init__(self, depo=None):
        super().__init__()
        self.depo = depo or Depo()
        self.kural_sonucu = None
        self.onaylanan_metin = None
        self._isci = None
        self._cozucu = None
        self._baslangic = 0.0

        self.setWindowTitle(f"Nöbet Planlayıcı {SURUM}")
        self.resize(1180, 760)

        bugun = date.today()
        sonraki = date(bugun.year + (bugun.month == 12), bugun.month % 12 + 1, 1)

        # --- üst: ay / yıl -----------------------------------------------
        self.ay_secim = QComboBox()
        self.ay_secim.addItems(AY_ADLARI)
        self.ay_secim.setCurrentIndex(sonraki.month - 1)
        self.yil_secim = QSpinBox()
        self.yil_secim.setRange(2020, 2100)
        self.yil_secim.setValue(sonraki.year)
        self.ay_secim.currentIndexChanged.connect(self._ay_degisti)
        self.yil_secim.valueChanged.connect(self._ay_degisti)

        ayarlar = QPushButton("Ayarlar…")
        ayarlar.clicked.connect(self._ayarlari_ac)
        self.kural_etiket = QLabel()
        self.kural_etiket.setStyleSheet("color: gray;")
        ust = QHBoxLayout()
        ust.addWidget(QLabel("Ay:"))
        ust.addWidget(self.ay_secim)
        ust.addWidget(QLabel("Yıl:"))
        ust.addWidget(self.yil_secim)
        ust.addStretch()
        ust.addWidget(self.kural_etiket)
        ust.addWidget(ayarlar)

        # --- sol: kişiler ------------------------------------------------
        self.kisi_listesi = QListWidget()
        self.kisi_listesi.itemChanged.connect(self._kisi_isaret_degisti)
        tumu = QPushButton("Tümünü seç")
        tumu.clicked.connect(lambda: self._hepsini_isaretle(True))
        hicbiri = QPushButton("Hiçbiri")
        hicbiri.clicked.connect(lambda: self._hepsini_isaretle(False))
        self.secili_etiket = QLabel()
        kisi_kutu = QGroupBox("Nöbete dahil olanlar")
        kd = QVBoxLayout(kisi_kutu)
        kd.addWidget(self.kisi_listesi)
        satir = QHBoxLayout()
        satir.addWidget(tumu)
        satir.addWidget(hicbiri)
        kd.addLayout(satir)
        kd.addWidget(self.secili_etiket)

        # --- orta: özel günler -------------------------------------------
        self.gun_kutu = QGroupBox("Özel / kırmızı günler (bayram, tatil)")
        self.gun_izgara = QGridLayout(self.gun_kutu)
        self.gun_dugmeleri = {}
        gun_aciklama = QLabel("Kırmızı günler Excel'de kırmızı görünür, adalette ve yıllık "
                              "dökümde 'bayram/tatil' sayılır. Resmi tatiller ve dini bayramlar "
                              "(arife dahil) otomatik seçilir; tıklayarak değiştirebilirsiniz.")
        gun_aciklama.setWordWrap(True)
        gun_aciklama.setStyleSheet("color: gray;")
        orta = QVBoxLayout()
        orta.addWidget(self.gun_kutu)
        orta.addWidget(gun_aciklama)
        orta.addStretch()

        # --- sağ: kurallar -----------------------------------------------
        self.kural_alani = QPlainTextEdit()
        self.kural_alani.setPlaceholderText(KURAL_ORNEGI)
        self.kural_alani.textChanged.connect(self._kural_metni_degisti)
        self.yorumla_dugme = QPushButton("Mazeretleri yorumla")
        self.yorumla_dugme.clicked.connect(self._kurallari_yorumla)
        self.goster_dugme = QPushButton("Onaylanan mazeretleri göster")
        self.goster_dugme.clicked.connect(self._onaylananlari_goster)
        self.kural_durum = QLabel()
        self.kural_durum.setWordWrap(True)
        kural_kutu = QGroupBox("Mazeretler (mazeret, nöbet istenen / istenmeyen günler)")
        krd = QVBoxLayout(kural_kutu)
        krd.addWidget(self.kural_alani)
        satir = QHBoxLayout()
        satir.addWidget(self.yorumla_dugme)
        satir.addWidget(self.goster_dugme)
        satir.addStretch()
        krd.addLayout(satir)
        krd.addWidget(self.kural_durum)

        govde = QHBoxLayout()
        govde.addWidget(kisi_kutu, 3)
        govde.addLayout(orta, 3)
        govde.addWidget(kural_kutu, 5)

        # --- alt: işlemler -------------------------------------------------
        self.olustur_dugme = QPushButton("Çizelge oluştur")
        self.olustur_dugme.setDefault(True)
        self.olustur_dugme.setMinimumHeight(36)
        self.olustur_dugme.clicked.connect(self._cizelge_olustur)
        self.iptal_dugme = QPushButton("İptal")
        self.iptal_dugme.setEnabled(False)
        self.iptal_dugme.clicked.connect(self._iptal)
        self.varyasyon = QSpinBox()
        self.varyasyon.setRange(1, 999)
        self.varyasyon.setToolTip("Aynı mazeretlerle farklı bir çizelge için numarayı değiştirin")
        yillik = QPushButton("Yıllık çizelge…")
        yillik.clicked.connect(self._yillik_cizelge)
        ice_aktar = QPushButton("Eski Excel içe aktar…")
        ice_aktar.clicked.connect(self._excel_ice_aktar)
        self.ilerleme = QProgressBar()
        self.ilerleme.setRange(0, 100)
        self.ilerleme.setValue(0)
        self.ilerleme.setTextVisible(False)  # macOS çubuğun içine yazı çizmez; yazı yandaki etikette
        self.ilerleme_etiket = QLabel()
        self.ilerleme_etiket.setMinimumWidth(190)
        self._sure_siniri = None
        self.zamanlayici = QTimer(self)
        self.zamanlayici.timeout.connect(self._sure_guncelle)

        alt = QHBoxLayout()
        alt.addWidget(self.olustur_dugme)
        alt.addWidget(self.iptal_dugme)
        alt.addWidget(QLabel("Varyasyon:"))
        alt.addWidget(self.varyasyon)
        alt.addWidget(self.ilerleme, 1)
        alt.addWidget(self.ilerleme_etiket)
        alt.addWidget(yillik)
        alt.addWidget(ice_aktar)

        self.gunluk = QPlainTextEdit()
        self.gunluk.setReadOnly(True)
        self.gunluk.setMaximumHeight(170)

        kok = QWidget()
        duzen = QVBoxLayout(kok)
        duzen.addLayout(ust)
        duzen.addLayout(govde, 1)
        duzen.addLayout(alt)
        duzen.addWidget(self.gunluk)
        self.setCentralWidget(kok)

        self._kisileri_doldur()
        self._kural_etiketi_guncelle()
        self._ay_degisti()
        if not self.depo.kisiler:
            self._yaz("Henüz kişi yok. Ayarlar > Kişiler'den ekleyin ya da CSV'den içe aktarın.")

    # ------------------------------------------------------------------ yardımcılar
    @property
    def yil(self):
        return self.yil_secim.value()

    @property
    def ay(self):
        return self.ay_secim.currentIndex() + 1

    def _yaz(self, metin):
        self.gunluk.appendPlainText(metin)

    def _mesgul(self, mesgul, etiket="", sure=None, tamamlandi=False):
        """sure: işin en çok süreceği saniye; verilirse çubuk %0'dan dolar, yoksa süre belirsizdir."""
        for w in (self.olustur_dugme, self.yorumla_dugme, self.ay_secim, self.yil_secim):
            w.setEnabled(not mesgul)
        self._etiket, self._sure_siniri = etiket, sure
        self.ilerleme.setRange(0, 0 if mesgul and not sure else 100)
        self.ilerleme.setValue(100 if tamamlandi else 0)
        if mesgul:
            self._baslangic = time.monotonic()
            self.zamanlayici.start(200)
            self._sure_guncelle()
        else:
            self.zamanlayici.stop()
            self.ilerleme_etiket.setText("%100 tamamlandı" if tamamlandi else "")

    def _sure_guncelle(self):
        gecen = time.monotonic() - self._baslangic
        if self._sure_siniri:
            # Çözücü kalan işi bildirmez; yüzde, süre sınırına göredir. %100 yalnız iş bitince.
            yuzde = min(99, int(100 * gecen / self._sure_siniri))
            self.ilerleme.setValue(yuzde)
            self.ilerleme_etiket.setText(f"{self._etiket} %{yuzde}")
        else:
            self.ilerleme_etiket.setText(f"{self._etiket} {gecen:.0f} sn")

    def _secili_idler(self):
        return {k["id"] for k in self.depo.kisiler if k.get("secili", True)}

    def _secili_adlar(self):
        return [k["ad"] for k in self.depo.kisiler if k.get("secili", True)]

    # ------------------------------------------------------------------ kişiler
    def _kisileri_doldur(self):
        self.kisi_listesi.blockSignals(True)
        self.kisi_listesi.clear()
        for k in self.depo.kisiler:
            item = QListWidgetItem(k["ad"])
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked if k.get("secili", True) else Qt.Unchecked)
            item.setData(Qt.UserRole, k["id"])
            self.kisi_listesi.addItem(item)
        self.kisi_listesi.blockSignals(False)
        self._secili_sayisi()

    def _secili_sayisi(self):
        self.secili_etiket.setText(f"{len(self._secili_idler())} / {len(self.depo.kisiler)} kişi seçili")

    def _kisi_isaret_degisti(self, item):
        kid = item.data(Qt.UserRole)
        for k in self.depo.kisiler:
            if k["id"] == kid:
                k["secili"] = item.checkState() == Qt.Checked
        self.depo.kaydet()
        self._secili_sayisi()

    def _hepsini_isaretle(self, acik):
        for k in self.depo.kisiler:
            k["secili"] = acik
        self.depo.kaydet()
        self._kisileri_doldur()

    # ------------------------------------------------------------------ ay ve özel günler
    def _ozel_anahtar(self):
        return f"{self.yil}-{self.ay:02d}"

    def _ay_degisti(self):
        # Kural metni aya özgüdür
        self.kural_alani.blockSignals(True)
        self.kural_alani.setPlainText(self.depo.kural_metni_oku(self.yil, self.ay))
        self.kural_alani.blockSignals(False)
        self.kural_sonucu = None
        self.onaylanan_metin = None
        self._kural_durumu_guncelle()
        self._gunleri_ciz()
        self.gun_kutu.setTitle(f"Özel / kırmızı günler — {AY_ADLARI[self.ay - 1]} {self.yil}")
        if not dini_bayram_bilinir_mi(self.yil):
            self._yaz(f"Not: {self.yil} yılının dini bayram tarihleri uygulamada yok; bayram ve "
                      "arife günlerini takvimden elle işaretleyin.")
        if self.depo.arsiv_var_mi(self.yil, self.ay):
            self._yaz(f"Not: {AY_ADLARI[self.ay - 1]} {self.yil} arşivde var; yeniden oluşturursanız "
                      "arşivdeki kayıt yenisiyle değişir.")

    def _gunleri_ciz(self):
        while self.gun_izgara.count():
            w = self.gun_izgara.takeAt(0).widget()
            w.hide()
            w.setParent(None)
            w.deleteLater()
        self.gun_dugmeleri = {}
        for j, ad in enumerate(["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"]):
            etiket = QLabel(ad)
            etiket.setAlignment(Qt.AlignCenter)
            self.gun_izgara.addWidget(etiket, 0, j)
        kayitli = self.depo.ayarlar.setdefault("ozel_gunler", {}).get(self._ozel_anahtar())
        resmi = resmi_tatiller(self.yil, self.ay)
        secili = set(kayitli) if kayitli is not None else resmi
        ilk = date(self.yil, self.ay, 1).weekday()
        for g in range(1, gun_sayisi(self.yil, self.ay) + 1):
            d = QToolButton()
            d.setText(str(g))
            d.setCheckable(True)
            d.setChecked(g in secili)
            d.setMinimumSize(34, 28)
            hafta_sonu = date(self.yil, self.ay, g).weekday() >= 5
            d.setStyleSheet(
                "QToolButton { %s border: 1px solid #aaa; border-radius: 4px; }"
                "QToolButton:checked { background: #FF4040; color: white; font-weight: bold; }"
                % ("background: #C6E8A0;" if hafta_sonu else "")
            )
            if g in resmi:
                d.setToolTip(tatil_adi(self.yil, self.ay, g))
            d.toggled.connect(self._ozel_gun_degisti)
            konum = ilk + g - 1
            self.gun_izgara.addWidget(d, 1 + konum // 7, konum % 7)
            self.gun_dugmeleri[g] = d

    def _kirmizi_gunler(self):
        return {g for g, d in self.gun_dugmeleri.items() if d.isChecked()}

    def _ozel_gun_degisti(self):
        self.depo.ayarlar.setdefault("ozel_gunler", {})[self._ozel_anahtar()] = sorted(self._kirmizi_gunler())
        self.depo.kaydet()

    # ------------------------------------------------------------------ kurallar
    def _kural_metni_degisti(self):
        self.depo.kural_metni_yaz(self.yil, self.ay, self.kural_alani.toPlainText())
        self._kural_durumu_guncelle()

    def _kural_durumu_guncelle(self):
        metin = self.kural_alani.toPlainText().strip()
        if not metin:
            self.kural_durum.setText("Mazeret yazılmadı: yalnızca temel kurallar ve adalet hedefleri uygulanır.")
            self.kural_durum.setStyleSheet("color: gray;")
        elif self.kural_sonucu is not None and metin == self.onaylanan_metin:
            n = len(self.kural_sonucu.kurallar)
            ek = ""
            if self.kural_sonucu.ciftler:
                ek += f", {len(self.kural_sonucu.ciftler)} “aynı gün olmasın” çifti"
            if self.kural_sonucu.kullanim and self.kural_sonucu.kullanim.get("dolar") is not None:
                ek += f", yaklaşık ${self.kural_sonucu.kullanim['dolar']:.3f}"
            self.kural_durum.setText(f"✓ Onaylandı: {n} kişi için mazeret/istek ({self.kural_sonucu.kaynak}{ek}).")
            self.kural_durum.setStyleSheet("color: green;")
        else:
            self.kural_durum.setText("Mazeretler henüz yorumlanmadı ya da metin değişti — "
                                     "'Mazeretleri yorumla' ile onaylayın.")
            self.kural_durum.setStyleSheet("color: #B35C00;")
        self.goster_dugme.setEnabled(self.kural_sonucu is not None)

    def _kurallari_yorumla(self):
        metin = self.kural_alani.toPlainText().strip()
        if not metin:
            QMessageBox.information(self, "Mazeretler", "Mazeretler alanı boş.")
            return
        if not self.depo.kisiler:
            QMessageBox.information(self, "Mazeretler", "Önce Ayarlar'dan kişi ekleyin.")
            return
        adlar = [k["ad"] for k in self.depo.kisiler]
        yil, ay = self.yil, self.ay
        anahtar = api_anahtari_oku()
        if not anahtar:
            cevap = QMessageBox.question(
                self, "API anahtarı yok",
                "Claude API anahtarı kayıtlı değil. Basit yerel ayrıştırıcıyla devam edilsin mi?\n"
                "(Anahtarı Ayarlar > Genel bölümünden ekleyebilirsiniz.)",
            )
            if cevap == QMessageBox.Yes:
                self._onizlemeyi_ac(yerel_yorumla(metin, adlar, yil, ay), metin)
            return
        model = self.depo.ayarlar["model"]
        effort = self.depo.ayarlar["effort"]
        kirmizi = self._kirmizi_gunler()
        self._yaz(f"Mazeretler Claude ile yorumlanıyor ({model}, effort {effort})…")
        self._mesgul(True, "Claude yorumluyor…")
        self._isci = Isci(lambda: claude_yorumla(metin, adlar, yil, ay, anahtar, model, effort, kirmizi))
        self._isci.bitti.connect(lambda s: (self._mesgul(False), self._onizlemeyi_ac(s, metin)))
        self._isci.hata.connect(lambda e: self._claude_hatasi(e, metin, adlar, yil, ay))
        self._isci.start()

    def _claude_hatasi(self, hata, metin, adlar, yil, ay):
        self._mesgul(False)
        ileti = str(hata) if isinstance(hata, ClaudeHatasi) else f"Beklenmeyen hata: {hata}"
        self._yaz("Claude hatası: " + ileti)
        cevap = QMessageBox.question(
            self, "Claude ile yorumlanamadı",
            f"{ileti}\n\nBasit yerel ayrıştırıcıyla denensin mi?",
        )
        if cevap == QMessageBox.Yes:
            self._onizlemeyi_ac(yerel_yorumla(metin, adlar, yil, ay), metin)

    def _onizlemeyi_ac(self, sonuc, metin):
        if sonuc.kullanim:
            u = sonuc.kullanim
            dolar = f", yaklaşık ${u['dolar']:.3f}" if u.get("dolar") is not None else ""
            self._yaz(f"Yorumlandı: {u['girdi']:,} girdi + {u['cikti']:,} çıktı token{dolar}.")
        pencere = KuralOnizleme(sonuc, [k["ad"] for k in self.depo.kisiler], self._secili_adlar(),
                                self.yil, self.ay, self)
        if pencere.exec() and pencere.onaylanan is not None:
            self.kural_sonucu = pencere.onaylanan
            self.onaylanan_metin = metin
            cift = len(self.kural_sonucu.ciftler)
            self._yaz(f"Mazeretler onaylandı ({len(self.kural_sonucu.kurallar)} kişi"
                      + (f", {cift} “aynı gün olmasın” çifti" if cift else "") + ").")
        self._kural_durumu_guncelle()

    def _onaylananlari_goster(self):
        if self.kural_sonucu is None:
            return
        self._onizlemeyi_ac(self.kural_sonucu, self.onaylanan_metin or self.kural_alani.toPlainText().strip())

    # ------------------------------------------------------------------ çizelge
    def _cizelge_olustur(self):
        metin = self.kural_alani.toPlainText().strip()
        if metin and (self.kural_sonucu is None or metin != self.onaylanan_metin):
            QMessageBox.information(
                self, "Mazeretler onaylanmadı",
                "Mazeretler alanında yorumlanmamış/değişmiş metin var. Önce 'Mazeretleri yorumla' "
                "ile onaylayın (ya da alanı boşaltın).",
            )
            return
        if self.depo.arsiv_var_mi(self.yil, self.ay):
            cevap = QMessageBox.question(
                self, "Ay arşivde var",
                f"{AY_ADLARI[self.ay - 1]} {self.yil} daha önce oluşturulmuş. Yeni çizelge "
                "arşivdeki kaydın yerine geçecek (yıllık dökümde yenisi sayılır). Devam edilsin mi?",
            )
            if cevap != QMessageBox.Yes:
                return
        kural = self.kural_sonucu if metin else None
        kisiler, alanlar, uyarilar = cozucu_girdisi(self.depo, self.yil, self.ay,
                                                    self._secili_idler(), kural)
        for u in uyarilar:
            self._yaz("⚠ " + u)
        yil, ay, kirmizi, seed = self.yil, self.ay, self._kirmizi_gunler(), self.varyasyon.value()
        self._yaz(f"— {AY_ADLARI[ay - 1]} {yil}: {len(kisiler)} kişi, çözücü çalışıyor "
                  f"(en çok {self.depo.ayarlar['sure']} sn)…")
        self._mesgul(True, "Çizelge hesaplanıyor…", sure=int(self.depo.ayarlar["sure"]))
        self.iptal_dugme.setEnabled(True)

        def kaydet(s):
            self._cozucu = s

        self._isci = Isci(lambda: plan_olustur(self.depo, yil, ay, kisiler, alanlar, kirmizi,
                                               MASAUSTU, seed=seed, cozucu_kaydet=kaydet,
                                               kural_sonucu=kural))
        self._isci.bitti.connect(self._cizelge_bitti)
        self._isci.hata.connect(self._cizelge_hatasi)
        self._isci.start()

    def _iptal(self):
        if self._cozucu is not None:
            self._cozucu.stop_search()
            self._yaz("İptal istendi; o ana kadar bulunan en iyi çözüm kullanılacak (varsa).")

    def _cizelge_bitti(self, sonuc):
        self._mesgul(False, tamamlandi=sonuc.basarili)
        self.iptal_dugme.setEnabled(False)
        self._cozucu = None
        for m in sonuc.mesajlar:
            self._yaz(m)
        if sonuc.basarili:
            self._yaz(f"Kaydedildi: {sonuc.yol}")
            dosyayi_goster(sonuc.yol)
        else:
            QMessageBox.warning(self, "Çizelge oluşturulamadı", "\n".join(sonuc.mesajlar[:25]))

    def _cizelge_hatasi(self, hata):
        self._mesgul(False)
        self.iptal_dugme.setEnabled(False)
        self._cozucu = None
        if isinstance(hata, PermissionError):
            ileti = "Excel dosyası yazılamadı: aynı adlı dosya açık olabilir ya da Masaüstü'ne yazma izni yok."
        else:
            ileti = f"Beklenmeyen hata: {hata}"
            self._yaz(self._isci.ayrinti if self._isci else "")
        self._yaz(ileti)
        QMessageBox.critical(self, "Hata", ileti)

    # ------------------------------------------------------------------ yıllık ve içe aktarma
    def _yillik_cizelge(self):
        yil, tamam = QInputDialog.getInt(self, "Yıllık çizelge", "Yıl:", self.yil, 2000, 2100)
        if not tamam:
            return
        kayitlar = self.depo.yil_arsivi(yil)
        if not kayitlar:
            QMessageBox.information(
                self, "Yıllık çizelge",
                f"{yil} için arşivde hiç ay yok. Çizelge oluşturdukça aylar arşive eklenir; "
                "eski aylık Excel'leri 'Eski Excel içe aktar' ile ekleyebilirsiniz.",
            )
            return
        yol = bos_yol(MASAUSTU, f"nobet_yillik_{yil}.xlsx")
        try:
            n = yillik_excel_yaz(yil, kayitlar, yol)
        except PermissionError:
            QMessageBox.critical(self, "Hata", "Dosya yazılamadı (Masaüstü izni ya da açık dosya).")
            return
        aylar = ", ".join(AY_ADLARI[a - 1] for a in sorted(kayitlar))
        self._yaz(f"Yıllık çizelge ({yil}): {n} kişi, arşivdeki aylar: {aylar}")
        self._yaz(f"Kaydedildi: {yol}")
        dosyayi_goster(yol)

    def _excel_ice_aktar(self):
        yollar, _ = QFileDialog.getOpenFileNames(self, "Aylık çizelge Excel'leri", MASAUSTU, "Excel (*.xlsx)")
        if not yollar:
            return
        for yol in yollar:
            ad = os.path.basename(yol)
            try:
                kayit = aylik_excel_oku(yol)
            except Exception as e:
                self._yaz(f"✗ {ad}: {e}")
                continue
            etiket = f"{AY_ADLARI[kayit['ay'] - 1]} {kayit['yil']}"
            if self.depo.arsiv_var_mi(kayit["yil"], kayit["ay"]):
                cevap = QMessageBox.question(
                    self, "Ay arşivde var", f"{etiket} arşivde zaten var. {ad} ile değiştirilsin mi?"
                )
                if cevap != QMessageBox.Yes:
                    self._yaz(f"– {ad}: {etiket} atlandı (arşivdeki korundu).")
                    continue
            kayit["kaynak"] = f"içe aktarıldı: {ad}"
            self.depo.arsiv_kaydet(kayit)
            kisi_sayisi = len({a["kisi"] for a in kayit["atamalar"]})
            self._yaz(f"✓ {ad}: {etiket} arşive eklendi ({len(kayit['atamalar'])} nöbet, "
                      f"{kisi_sayisi} kişi, kırmızı günler: {kayit['kirmizi'] or 'yok'}).")

    # ------------------------------------------------------------------ ayarlar
    def _ayarlari_ac(self):
        pencere = AyarlarPenceresi(self.depo, self)
        pencere.exec()
        self._kisileri_doldur()
        self._kural_etiketi_guncelle()

    def _kural_etiketi_guncelle(self):
        n = sum(1 for k in self.depo.kurallar if k.get("acik", True))
        self.kural_etiket.setText(f"Etkin kurallar: {n} (Ayarlar > Kurallar)")

    def closeEvent(self, olay):
        if self._isci is not None and self._isci.isRunning():
            if self._cozucu is not None:
                self._cozucu.stop_search()
            self._isci.wait(5000)
        self.depo.kaydet()
        super().closeEvent(olay)
