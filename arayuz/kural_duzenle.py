"""Kalıcı kural ekleme / düzenleme penceresi (Ayarlar > Kurallar)."""
import copy

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QButtonGroup, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout,
    QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox, QPushButton, QRadioButton,
    QSpinBox, QVBoxLayout, QWidget,
)

from nobet import birikim
from nobet import kurallar_kalici as kk
from nobet.takvim import AY_ADLARI, GUN_ADLARI

KISA_GUNLER = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"]


def _sayi_kutusu(en_az, yok_metni=None):
    s = QSpinBox()
    s.setRange(0 if yok_metni else en_az, 31)
    if yok_metni:
        s.setSpecialValueText(yok_metni)
    return s


class KuralPenceresi(QDialog):
    """kural=None ise yeni kural. Sonuç: self.kural (kaydedilecek sözlük)."""

    def __init__(self, depo, kural=None, parent=None):
        super().__init__(parent)
        self.depo = depo
        self.kural = copy.deepcopy(kural) if kural else None
        self.setWindowTitle("Kuralı düzenle" if kural else "Kural ekle")
        self.resize(560, 0)

        self.tur = QComboBox()
        for t in kk.SIRA:
            self.tur.addItem(kk.TANIMLAR[t]["ad"], t)
        self.yardim = QLabel()
        self.yardim.setWordWrap(True)
        self.yardim.setStyleSheet("color: gray;")

        kisiler = [(k["id"], k["ad"]) for k in depo.kisiler]
        self.kisi_a, self.kisi_b = QComboBox(), QComboBox()
        for kutu in (self.kisi_a, self.kisi_b):
            kutu.addItem("— kişi seçin —", None)
            for kid, ad in kisiler:
                kutu.addItem(ad, kid)
        self.en_az = _sayi_kutusu(0, "yok")
        self.en_cok = _sayi_kutusu(0, "yok")
        self.sayi = _sayi_kutusu(1)
        self.alan = QComboBox()
        self.alan.addItem("— alan seçin —", None)
        for a in depo.alanlar:
            self.alan.addItem(a["ad"], a["id"])

        self.hafta_gunleri = [QCheckBox(kisa) for kisa in KISA_GUNLER]
        for c, ad in zip(self.hafta_gunleri, GUN_ADLARI):
            c.setToolTip(ad)
        hg = QWidget()
        hg_duzen = QHBoxLayout(hg)
        hg_duzen.setContentsMargins(0, 0, 0, 0)
        for c in self.hafta_gunleri:
            hg_duzen.addWidget(c)
        hg_duzen.addStretch()
        self.tarihler = QLineEdit()
        self.tarihler.setPlaceholderText("GG.AA.YYYY, GG.AA.YYYY (isteğe bağlı)")

        self._birikimli_alanlari(kisiler)

        self.kesin = QRadioButton("Kesin (asla çiğnenmez)")
        self.mumkunse = QRadioButton("Mümkünse (çiğnenirse raporlanır)")
        grup = QButtonGroup(self)
        grup.addButton(self.kesin)
        grup.addButton(self.mumkunse)
        kesinlik = QWidget()
        kd = QHBoxLayout(kesinlik)
        kd.setContentsMargins(0, 0, 0, 0)
        kd.addWidget(self.kesin)
        kd.addWidget(self.mumkunse)
        kd.addStretch()
        self.acik = QCheckBox("Kural açık (kapalıyken uygulanmaz)")

        self.form = QFormLayout()
        self.form.addRow("Kural türü", self.tur)
        self.form.addRow(self.yardim)
        self.form.addRow("Kişi", self.kisi_a)
        self.form.addRow("İkinci kişi", self.kisi_b)
        self.form.addRow("Aylık en az", self.en_az)
        self.form.addRow("Aylık en çok", self.en_cok)
        self.form.addRow("En çok nöbet", self.sayi)
        self.form.addRow("Alan", self.alan)
        self.form.addRow("Haftanın günleri", hg)
        self.form.addRow("Tarihler", self.tarihler)
        self.form.addRow("Geriye bakış", self.pencere)
        self.form.addRow("Dengelenecekler", self.olcut_kutusu)
        self.form.addRow("Bir ayda en çok fark", self.telafi)
        self.form.addRow("Hesaba katılmasın", self.haric_kutusu)
        self.form.addRow("Uygulama", kesinlik)
        self.form.addRow("", self.acik)

        dugmeler = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        dugmeler.button(QDialogButtonBox.Ok).setText("Tamam")
        dugmeler.button(QDialogButtonBox.Cancel).setText("Vazgeç")
        dugmeler.accepted.connect(self.accept)
        dugmeler.rejected.connect(self.reject)
        duzen = QVBoxLayout(self)
        duzen.addLayout(self.form)
        duzen.addWidget(dugmeler)

        self.tur.currentIndexChanged.connect(self._tur_degisti)
        if self.kural:
            self.tur.setCurrentIndex(kk.SIRA.index(self.kural["tur"]))
            self._doldur(self.kural)
        else:
            self._tur_degisti()

    # ------------------------------------------------------------------ birikimli adalet
    def _birikimli_alanlari(self, kisiler):
        self.pencere = QComboBox()
        for anahtar, (etiket, _n) in birikim.PENCERELER.items():
            self.pencere.addItem(etiket, anahtar)
        self.olcut_kutusu = QWidget()
        od = QHBoxLayout(self.olcut_kutusu)
        od.setContentsMargins(0, 0, 0, 0)
        self.olcutler = {}
        for o in birikim.OLCUTLER:
            ad = birikim.OLCUT_ADLARI[o]
            self.olcutler[o] = QCheckBox(ad[0].upper() + ad[1:])
            od.addWidget(self.olcutler[o])
        od.addStretch()
        self.telafi = QSpinBox()
        self.telafi.setRange(1, 5)
        self.telafi.setSuffix(" nöbet")
        self.telafi.setToolTip("Geçmiş farkı kapatmak için bir ayda en çok bu kadar fazla ya da eksik nöbet")

        self.haric_kisi, self.haric_ay = QComboBox(), QComboBox()
        for kid, ad in kisiler:
            self.haric_kisi.addItem(ad, kid)
        for etiket in self.depo.arsiv_aylari():
            self.haric_ay.addItem(self._ay_adi(etiket), etiket)
        ekle, cikar = QPushButton("Ekle"), QPushButton("Çıkar")
        ekle.clicked.connect(self._haric_ekle_tiklandi)
        cikar.clicked.connect(lambda: self.haric_listesi.takeItem(self.haric_listesi.currentRow()))
        ekle.setEnabled(bool(kisiler) and self.haric_ay.count() > 0)
        self.haric_listesi = QListWidget()
        self.haric_listesi.setMaximumHeight(90)
        self.haric_kutusu = QWidget()
        self.haric_kutusu.setToolTip("Doğum izni, uzun rapor gibi nedenlerle o ayı sayılmayacak kişiler")
        hd = QVBoxLayout(self.haric_kutusu)
        hd.setContentsMargins(0, 0, 0, 0)
        satir = QHBoxLayout()
        satir.addWidget(self.haric_kisi, 2)
        satir.addWidget(self.haric_ay, 1)
        satir.addWidget(ekle)
        satir.addWidget(cikar)
        hd.addLayout(satir)
        hd.addWidget(self.haric_listesi)

    @staticmethod
    def _ay_adi(etiket):
        yil, ay = etiket.split("-")
        return f"{AY_ADLARI[int(ay) - 1]} {yil}"

    def _haric_kayitlari(self):
        return [list(self.haric_listesi.item(i).data(Qt.UserRole)) for i in range(self.haric_listesi.count())]

    def _haric_ekle(self, kid, etiket):
        ad = next((k["ad"] for k in self.depo.kisiler if k["id"] == kid), None)
        if ad is None or [kid, etiket] in self._haric_kayitlari():
            return
        item = QListWidgetItem(f"{ad} — {self._ay_adi(etiket)}")
        item.setData(Qt.UserRole, [kid, etiket])
        self.haric_listesi.addItem(item)

    def _haric_ekle_tiklandi(self):
        self._haric_ekle(self.haric_kisi.currentData(), self.haric_ay.currentData())

    def _birikimli_doldur(self, k):
        self.pencere.setCurrentIndex(max(0, self.pencere.findData(str(k.get("pencere")))))
        for o, kutu in self.olcutler.items():
            kutu.setChecked(o in (k.get("olcutler") or ()))
        self.telafi.setValue(k.get("telafi") or 1)
        self.haric_listesi.clear()
        for kid, etiket in k.get("haric") or ():
            self._haric_ekle(kid, etiket)

    # ------------------------------------------------------------------
    def _secili_tur(self):
        return self.tur.currentData()

    def _tur_degisti(self):
        t = self._secili_tur()
        self.yardim.setText(kk.TANIMLAR[t]["yardim"])
        goster = {
            self.kisi_a: t in kk.CIFT_TURLERI or t == "kisi_sinir",
            self.kisi_b: t in kk.CIFT_TURLERI,
            self.en_az: t == "kisi_sinir",
            self.en_cok: t == "kisi_sinir",
            self.sayi: t in ("genel_en_cok", "haftalik_en_cok"),
            self.alan: t == "alan_kapali",
            self.hafta_gunleri[0].parentWidget(): t in kk.GUNLU_TURLER,
            self.tarihler: t in kk.GUNLU_TURLER,
            self.pencere: t == "birikimli",
            self.olcut_kutusu: t == "birikimli",
            self.telafi: t == "birikimli",
            self.haric_kutusu: t == "birikimli",
            self.kesin.parentWidget(): kk.kesinlik_secilir(t),
        }
        for w, gorunur in goster.items():
            self.form.setRowVisible(w, gorunur)
        self.form.labelForField(self.kisi_a).setText("Kişi" if t == "kisi_sinir" else "Birinci kişi")
        if not self.kural or self.kural["tur"] != t:
            varsayilan = kk.yeni_kural(t)
            self.kesin.setChecked(varsayilan["kesin"])
            self.mumkunse.setChecked(not varsayilan["kesin"])
            if "en_cok" in varsayilan and t != "kisi_sinir":
                self.sayi.setValue(varsayilan["en_cok"])
            if t == "birikimli":
                self._birikimli_doldur(varsayilan)
            self.acik.setChecked(True)
        self.adjustSize()

    def _doldur(self, k):
        if k["tur"] in kk.CIFT_TURLERI:
            a, b = (k.get("kisiler") or [None, None])[:2]
            self.kisi_a.setCurrentIndex(max(0, self.kisi_a.findData(a)))
            self.kisi_b.setCurrentIndex(max(0, self.kisi_b.findData(b)))
        if k["tur"] == "kisi_sinir":
            self.kisi_a.setCurrentIndex(max(0, self.kisi_a.findData(k.get("kisi"))))
            self.en_az.setValue(k.get("en_az") or 0)
            self.en_cok.setValue(k.get("en_cok") or 0)
        if k["tur"] in ("genel_en_cok", "haftalik_en_cok"):
            self.sayi.setValue(k.get("en_cok") or 1)
        if k["tur"] == "alan_kapali":
            self.alan.setCurrentIndex(max(0, self.alan.findData(k.get("alan"))))
        if k["tur"] == "birikimli":
            self._birikimli_doldur(k)
        for i, c in enumerate(self.hafta_gunleri):
            c.setChecked(i in (k.get("hafta_gunleri") or ()))
        self.tarihler.setText(kk.tarihleri_yaz(k.get("tarihler") or []))
        self.kesin.setChecked(bool(k.get("kesin")))
        self.mumkunse.setChecked(not k.get("kesin"))
        self.acik.setChecked(k.get("acik", True))

    def accept(self):
        t = self._secili_tur()
        yeni = kk.yeni_kural(t)
        if self.kural and self.kural.get("id"):
            yeni["id"] = self.kural["id"]
        yeni["acik"] = self.acik.isChecked()
        yeni["kesin"] = self.kesin.isChecked() if kk.kesinlik_secilir(t) else kk.TANIMLAR[t]["kesin"]
        if t in kk.CIFT_TURLERI:
            yeni["kisiler"] = [self.kisi_a.currentData(), self.kisi_b.currentData()]
        if t == "kisi_sinir":
            yeni.update(kisi=self.kisi_a.currentData(), en_az=self.en_az.value() or None,
                        en_cok=self.en_cok.value() or None)
        if t in ("genel_en_cok", "haftalik_en_cok"):
            yeni["en_cok"] = self.sayi.value()
        if t == "alan_kapali":
            yeni["alan"] = self.alan.currentData()
        if t == "birikimli":
            yeni.update(pencere=self.pencere.currentData(),
                        olcutler=[o for o, kutu in self.olcutler.items() if kutu.isChecked()],
                        telafi=self.telafi.value(), haric=self._haric_kayitlari())
        if t in kk.GUNLU_TURLER:
            yeni["hafta_gunleri"] = [i for i, c in enumerate(self.hafta_gunleri) if c.isChecked()]
            try:
                yeni["tarihler"] = kk.tarihleri_oku(self.tarihler.text())
            except ValueError as e:
                QMessageBox.warning(self, "Tarih", str(e))
                return
        hatalar = kk.tanim_hatalari(yeni, {k["id"] for k in self.depo.kisiler},
                                    {a["id"] for a in self.depo.alanlar})
        if hatalar:
            QMessageBox.warning(self, "Eksik bilgi", "\n".join(hatalar))
            return
        self.kural = yeni
        super().accept()
