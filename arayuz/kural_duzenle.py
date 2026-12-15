"""Kalıcı kural ekleme / düzenleme penceresi (Ayarlar > Kurallar)."""
import copy

from PySide6.QtWidgets import (
    QButtonGroup, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout,
    QLabel, QLineEdit, QMessageBox, QRadioButton, QSpinBox, QVBoxLayout, QWidget,
)

from nobet import kurallar_kalici as kk
from nobet.takvim import GUN_ADLARI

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
