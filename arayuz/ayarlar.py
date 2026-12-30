"""Ayarlar penceresi: kişiler, alanlar, kurallar (kalıcı), genel (çözücü + Claude)."""
import copy
from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QGroupBox,
    QHBoxLayout, QInputDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox,
    QPushButton, QSpinBox, QTabWidget, QVBoxLayout, QWidget,
)

from nobet import kurallar_kalici as kk
from nobet.depo import api_anahtari_oku, api_anahtari_yaz
from nobet.girdi import personel_csv_oku

from .kural_duzenle import KuralPenceresi
from .sistem import ANAHTAR_DEPOSU

MODELLER = ["claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5"]
EFFORTLAR = ["low", "medium", "high", "xhigh", "max"]


class AyarlarPenceresi(QDialog):
    def __init__(self, depo, parent=None):
        super().__init__(parent)
        self.depo = depo
        self._yedek = copy.deepcopy(depo.ayarlar)
        self.setWindowTitle("Ayarlar")
        self.resize(760, 520)

        sekmeler = QTabWidget()
        sekmeler.addTab(self._kisiler_sekmesi(), "Kişiler")
        sekmeler.addTab(self._alanlar_sekmesi(), "Alanlar")
        sekmeler.addTab(self._kurallar_sekmesi(), "Kurallar")
        sekmeler.currentChanged.connect(lambda _i: self._kural_listesini_doldur())
        sekmeler.addTab(self._genel_sekmesi(), "Genel")

        dugmeler = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        dugmeler.button(QDialogButtonBox.Save).setText("Kaydet")
        dugmeler.button(QDialogButtonBox.Cancel).setText("Vazgeç")
        dugmeler.accepted.connect(self.accept)
        dugmeler.rejected.connect(self.reject)

        duzen = QVBoxLayout(self)
        duzen.addWidget(sekmeler)
        duzen.addWidget(dugmeler)
        self._kisi_listesini_doldur()

    # ------------------------------------------------------------------ kişiler
    def _kisiler_sekmesi(self):
        w = QWidget()
        self.kisi_listesi = QListWidget()
        self.kisi_listesi.currentRowChanged.connect(self._kisi_secildi)

        ekle = QPushButton("Kişi ekle")
        ekle.clicked.connect(self._kisi_ekle)
        sil = QPushButton("Sil")
        sil.clicked.connect(self._kisi_sil)
        csv = QPushButton("CSV'den içe aktar…")
        csv.clicked.connect(self._csv_ice_aktar)

        sol = QVBoxLayout()
        sol.addWidget(self.kisi_listesi)
        satir = QHBoxLayout()
        for d in (ekle, sil, csv):
            satir.addWidget(d)
        sol.addLayout(satir)

        self.kisi_ad = QLineEdit()
        self.kisi_ad.editingFinished.connect(self._kisi_adi_degisti)
        self.kisi_alan_kutusu = QGroupBox("Tutabildiği alanlar")
        self.kisi_alan_duzen = QVBoxLayout(self.kisi_alan_kutusu)
        self.kisi_onceki = QLineEdit()
        self.kisi_onceki.setPlaceholderText("GG.AA.YYYY (isteğe bağlı)")
        self.kisi_onceki.editingFinished.connect(self._onceki_degisti)
        bilgi = QLabel(
            "Önceki ay son nöbet: yalnızca önceki ay uygulamada arşivde yoksa kullanılır "
            "(ilk ay için). Arşiv varsa oradan otomatik hesaplanır."
        )
        bilgi.setWordWrap(True)
        bilgi.setStyleSheet("color: gray;")

        self.kisi_form = QWidget()
        form = QFormLayout(self.kisi_form)
        form.addRow("Ad", self.kisi_ad)
        form.addRow(self.kisi_alan_kutusu)
        form.addRow("Önceki ay son nöbet", self.kisi_onceki)
        form.addRow(bilgi)

        duzen = QHBoxLayout(w)
        duzen.addLayout(sol, 1)
        duzen.addWidget(self.kisi_form, 1)
        return w

    def _kisi_listesini_doldur(self, sec=None):
        self.kisi_listesi.blockSignals(True)
        self.kisi_listesi.clear()
        for k in self.depo.kisiler:
            item = QListWidgetItem(k["ad"])
            item.setData(Qt.UserRole, k["id"])
            self.kisi_listesi.addItem(item)
        self.kisi_listesi.blockSignals(False)
        if self.depo.kisiler:
            idx = 0
            if sec:
                idx = next((i for i, k in enumerate(self.depo.kisiler) if k["id"] == sec), 0)
            self.kisi_listesi.setCurrentRow(idx)
            self._kisi_secildi(idx)
        else:
            self._kisi_secildi(-1)

    def _secili_kisi(self):
        i = self.kisi_listesi.currentRow()
        return self.depo.kisiler[i] if 0 <= i < len(self.depo.kisiler) else None

    def _kisi_secildi(self, _i):
        k = self._secili_kisi()
        self.kisi_form.setEnabled(k is not None)
        while self.kisi_alan_duzen.count():
            w = self.kisi_alan_duzen.takeAt(0).widget()
            w.hide()
            w.setParent(None)
            w.deleteLater()
        if not k:
            self.kisi_ad.clear()
            self.kisi_onceki.clear()
            return
        self.kisi_ad.setText(k["ad"])
        t = k.get("onceki_nobet")
        self.kisi_onceki.setText(datetime.fromisoformat(t).strftime("%d.%m.%Y") if t else "")
        for alan in self.depo.alanlar:
            kutu = QCheckBox(alan["ad"])
            kutu.setChecked(alan["id"] in k["alanlar"])
            kutu.toggled.connect(lambda acik, aid=alan["id"]: self._alan_isaretlendi(aid, acik))
            self.kisi_alan_duzen.addWidget(kutu)

    def _alan_isaretlendi(self, alan_id, acik):
        k = self._secili_kisi()
        if not k:
            return
        if acik and alan_id not in k["alanlar"]:
            k["alanlar"].append(alan_id)
        elif not acik:
            k["alanlar"] = [a for a in k["alanlar"] if a != alan_id]

    def _kisi_adi_degisti(self):
        k = self._secili_kisi()
        yeni = self.kisi_ad.text().strip()
        if not k or yeni == k["ad"]:
            return
        if not yeni or any(x["ad"].casefold() == yeni.casefold() and x is not k for x in self.depo.kisiler):
            QMessageBox.warning(self, "Ad", "Ad boş olamaz ve başka bir kişiyle aynı olamaz.")
            self.kisi_ad.setText(k["ad"])
            return
        k["ad"] = yeni
        self.kisi_listesi.currentItem().setText(yeni)

    def _onceki_degisti(self):
        k = self._secili_kisi()
        if not k:
            return
        metin = self.kisi_onceki.text().strip()
        if not metin:
            k["onceki_nobet"] = None
            return
        try:
            k["onceki_nobet"] = datetime.strptime(metin, "%d.%m.%Y").date().isoformat()
        except ValueError:
            QMessageBox.warning(self, "Tarih", "Tarihi GG.AA.YYYY biçiminde yazın (ör. 28.11.2026).")

    def _kisi_ekle(self):
        ad, tamam = QInputDialog.getText(self, "Kişi ekle", "Ad soyad (ör. Dr. Ayşe Kara):")
        if not tamam or not ad.strip():
            return
        try:
            k = self.depo.kisi_ekle(ad)
        except ValueError as e:
            QMessageBox.warning(self, "Kişi ekle", str(e))
            return
        self._kisi_listesini_doldur(sec=k["id"])

    def _kisi_sil(self):
        k = self._secili_kisi()
        if not k:
            return
        ek = ""
        n_kural = len(self.depo.kisinin_kurallari(k["id"]))
        if n_kural:
            ek = f"\nBu kişiyi içeren {n_kural} kural da (Ayarlar > Kurallar) silinecek."
        cevap = QMessageBox.question(
            self, "Kişiyi sil",
            f"{k['ad']} listeden silinsin mi?\n(Geçmiş aylardaki nöbetleri arşivde kalır.){ek}",
        )
        if cevap == QMessageBox.Yes:
            self.depo.kisi_sil(k["id"])
            self._kisi_listesini_doldur()
            self._kural_listesini_doldur()

    def _csv_ice_aktar(self):
        yol, _ = QFileDialog.getOpenFileName(self, "Personel CSV", "", "CSV (*.csv)")
        if not yol:
            return
        try:
            satirlar = personel_csv_oku(yol)
        except Exception as e:
            QMessageBox.warning(self, "CSV", f"Dosya okunamadı: {e}")
            return
        eklenen, atlanan = 0, []
        for s in satirlar:
            alan_idleri = None
            if s["alanlar"]:
                alan_idleri = [self.depo.alanlar[n - 1]["id"] for n in sorted(s["alanlar"])
                               if 1 <= n <= len(self.depo.alanlar)]
            try:
                self.depo.kisi_ekle(s["ad"], alan_idleri, s["onceki"])
                eklenen += 1
            except ValueError:
                atlanan.append(s["ad"])
        self._kisi_listesini_doldur()
        mesaj = f"{eklenen} kişi eklendi."
        if atlanan:
            mesaj += f"\nZaten listede olduğu için atlananlar: {', '.join(atlanan)}"
        mesaj += "\n\nNot: CSV'deki izin günleri alınmaz; mazeretleri ana ekrandaki Mazeretler alanına yazın."
        QMessageBox.information(self, "CSV", mesaj)

    # ------------------------------------------------------------------ alanlar
    def _alanlar_sekmesi(self):
        w = QWidget()
        self.alan_listesi = QListWidget()
        self._alan_listesini_doldur()
        dugmeler = [
            ("Alan ekle", self._alan_ekle),
            ("Yeniden adlandır", self._alan_adlandir),
            ("Sil", self._alan_sil),
            ("Yukarı", lambda: self._alan_tasi(-1)),
            ("Aşağı", lambda: self._alan_tasi(1)),
        ]
        sag = QVBoxLayout()
        for metin, fn in dugmeler:
            d = QPushButton(metin)
            d.clicked.connect(fn)
            sag.addWidget(d)
        sag.addStretch()
        bilgi = QLabel("Sıra, Excel'deki sütun sırasıdır. Yeni alan varsayılan olarak herkese açılır.")
        bilgi.setStyleSheet("color: gray;")
        sag.addWidget(bilgi)
        bilgi.setWordWrap(True)
        duzen = QHBoxLayout(w)
        duzen.addWidget(self.alan_listesi, 2)
        duzen.addLayout(sag, 1)
        return w

    def _alan_listesini_doldur(self, sec=0):
        self.alan_listesi.clear()
        for i, a in enumerate(self.depo.alanlar, start=1):
            self.alan_listesi.addItem(f"{i}. {a['ad']}")
        if self.depo.alanlar:
            self.alan_listesi.setCurrentRow(max(0, min(sec, len(self.depo.alanlar) - 1)))

    def _alan_ekle(self):
        ad, tamam = QInputDialog.getText(self, "Alan ekle", "Alan adı:")
        if tamam and ad.strip():
            try:
                self.depo.alan_ekle(ad)
            except ValueError as e:
                QMessageBox.warning(self, "Alan", str(e))
                return
            self._alan_listesini_doldur(len(self.depo.alanlar) - 1)
            self._kisi_secildi(self.kisi_listesi.currentRow())

    def _alan_adlandir(self):
        i = self.alan_listesi.currentRow()
        if i < 0:
            return
        alan = self.depo.alanlar[i]
        ad, tamam = QInputDialog.getText(self, "Yeniden adlandır", "Yeni ad:", text=alan["ad"])
        ad = ad.strip()
        if not tamam or not ad or ad == alan["ad"]:
            return
        if any(a["ad"].casefold() == ad.casefold() for a in self.depo.alanlar if a is not alan):
            QMessageBox.warning(self, "Alan", f"{ad} adlı alan zaten var.")
            return
        alan["ad"] = ad
        self._alan_listesini_doldur(i)
        self._kisi_secildi(self.kisi_listesi.currentRow())

    def _alan_sil(self):
        i = self.alan_listesi.currentRow()
        if i < 0:
            return
        alan = self.depo.alanlar[i]
        if len(self.depo.alanlar) == 1:
            QMessageBox.warning(self, "Alan", "En az bir alan kalmalı.")
            return
        if QMessageBox.question(self, "Alanı sil", f"“{alan['ad']}” silinsin mi?") != QMessageBox.Yes:
            return
        alansiz = self.depo.alan_sil(alan["id"])
        self._alan_listesini_doldur(i)
        self._kural_listesini_doldur()
        self._kisi_secildi(self.kisi_listesi.currentRow())
        if alansiz:
            QMessageBox.warning(
                self, "Alanı kalmayan kişiler",
                "Şu kişilerin tutabileceği alan kalmadı; Kişiler sekmesinden alan seçin:\n"
                + "\n".join(alansiz),
            )

    def _alan_tasi(self, yon):
        i = self.alan_listesi.currentRow()
        j = i + yon
        alanlar = self.depo.alanlar
        if i < 0 or not 0 <= j < len(alanlar):
            return
        alanlar[i], alanlar[j] = alanlar[j], alanlar[i]
        self._alan_listesini_doldur(j)
        self._kisi_secildi(self.kisi_listesi.currentRow())

    # ------------------------------------------------------------------ kurallar
    def _kurallar_sekmesi(self):
        w = QWidget()
        self.kural_listesi = QListWidget()
        self.kural_listesi.setWordWrap(True)
        self.kural_listesi.setSpacing(2)
        self.kural_listesi.itemChanged.connect(self._kural_isaret_degisti)
        self.kural_listesi.itemDoubleClicked.connect(lambda _i: self._kural_duzenle())
        sag = QVBoxLayout()
        for metin, fn in (("Kural ekle…", self._kural_ekle), ("Düzenle…", self._kural_duzenle),
                          ("Sil", self._kural_sil)):
            d = QPushButton(metin)
            d.clicked.connect(fn)
            sag.addWidget(d)
        sag.addStretch()
        bilgi = QLabel(
            "Bu kurallar her ay kendiliğinden uygulanır. Kutucuğu kaldırarak bir kuralı geçici "
            "kapatabilirsiniz. Kesin kurallar asla çiğnenmez; 'Mümkünse' kurallar karşılanamazsa "
            "günlükte ve Excel'in Özet sayfasında listelenir.\n\nYalnız bir aya özel durumlar "
            "(mazeret, istenen gün, “bu ay A ile B aynı gün olmasın”) ana ekrandaki Mazeretler "
            "alanına yazılır."
        )
        bilgi.setWordWrap(True)
        bilgi.setStyleSheet("color: gray;")
        sag.addWidget(bilgi)
        duzen = QHBoxLayout(w)
        duzen.addWidget(self.kural_listesi, 3)
        duzen.addLayout(sag, 1)
        self._kural_listesini_doldur()
        return w

    def _kural_listesini_doldur(self, sec=None):
        if not hasattr(self, "kural_listesi"):
            return
        kisi_ad = {k["id"]: k["ad"] for k in self.depo.kisiler}
        alan_ad = {a["id"]: a["ad"] for a in self.depo.alanlar}
        self.kural_listesi.blockSignals(True)
        self.kural_listesi.clear()
        for i, kural in enumerate(self.depo.kurallar):
            item = QListWidgetItem(kk.aciklama(kural, kisi_ad, alan_ad))
            item.setToolTip(kk.TANIMLAR.get(kural["tur"], {}).get("yardim", ""))
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked if kural.get("acik", True) else Qt.Unchecked)
            item.setData(Qt.UserRole, kural["id"])
            self.kural_listesi.addItem(item)
            if kural["id"] == sec:
                self.kural_listesi.setCurrentRow(i)
        self.kural_listesi.blockSignals(False)

    def _kural_isaret_degisti(self, item):
        for kural in self.depo.kurallar:
            if kural["id"] == item.data(Qt.UserRole):
                kural["acik"] = item.checkState() == Qt.Checked

    def _secili_kural(self):
        i = self.kural_listesi.currentRow()
        return self.depo.kurallar[i] if 0 <= i < len(self.depo.kurallar) else None

    def _kural_ekle(self):
        if not self.depo.kisiler:
            QMessageBox.information(self, "Kurallar", "Önce Kişiler sekmesinden kişi ekleyin.")
            return
        pencere = KuralPenceresi(self.depo, None, self)
        if pencere.exec() and pencere.kural:
            self.depo.kurallar.append(pencere.kural)
            self._kural_listesini_doldur(pencere.kural["id"])

    def _kural_duzenle(self):
        kural = self._secili_kural()
        if not kural:
            return
        pencere = KuralPenceresi(self.depo, kural, self)
        if pencere.exec() and pencere.kural:
            i = self.depo.kurallar.index(kural)
            self.depo.kurallar[i] = pencere.kural
            self._kural_listesini_doldur(pencere.kural["id"])

    def _kural_sil(self):
        kural = self._secili_kural()
        if not kural:
            return
        metin = self.kural_listesi.currentItem().text()
        if QMessageBox.question(self, "Kuralı sil", f"“{metin}” silinsin mi?") == QMessageBox.Yes:
            self.depo.kurallar.remove(kural)
            self._kural_listesini_doldur()

    # ------------------------------------------------------------------ genel
    def _genel_sekmesi(self):
        w = QWidget()
        ay = self.depo.ayarlar

        self.min_aralik = QSpinBox()
        self.min_aralik.setRange(1, 7)
        self.min_aralik.setValue(int(ay["min_aralik"]))
        self.min_aralik.setToolTip("3 = iki nöbet arasında en az 2 boş gün")

        self.sure = QSpinBox()
        self.sure.setRange(5, 600)
        self.sure.setSuffix(" sn")
        self.sure.setValue(int(ay["sure"]))

        self.model = QComboBox()
        self.model.setEditable(True)
        self.model.addItems(MODELLER)
        self.model.setCurrentText(ay["model"])

        self.effort = QComboBox()
        self.effort.addItems(EFFORTLAR)
        self.effort.setCurrentText(ay["effort"])

        self.api_alani = QLineEdit()
        self.api_alani.setEchoMode(QLineEdit.Password)
        self.api_alani.setPlaceholderText("sk-ant-…")
        self.api_durum = QLabel()
        kaydet = QPushButton("Anahtarı kaydet")
        kaydet.clicked.connect(self._api_kaydet)
        sil = QPushButton("Anahtarı sil")
        sil.clicked.connect(self._api_sil)
        api_satir = QHBoxLayout()
        api_satir.addWidget(self.api_alani, 1)
        api_satir.addWidget(kaydet)
        api_satir.addWidget(sil)
        self._api_durum_guncelle()

        form = QFormLayout(w)
        form.addRow("İki nöbet arası en az gün farkı", self.min_aralik)
        form.addRow("Çözücü süre sınırı", self.sure)
        form.addRow(QLabel(""))
        form.addRow("Claude modeli", self.model)
        form.addRow("Effort (düşünme derinliği)", self.effort)
        form.addRow("Claude API anahtarı", api_satir)
        form.addRow("", self.api_durum)
        not_ = QLabel(
            f"Anahtar dosyaya yazılmaz; güvenli depoda ({ANAHTAR_DEPOSU}) saklanır. Mazeretler metni "
            "Claude'a gönderilmeden önce kişi adları K01, K02… kodlarına çevrilir."
        )
        not_.setWordWrap(True)
        not_.setStyleSheet("color: gray;")
        form.addRow(not_)
        return w

    def _api_durum_guncelle(self):
        var = bool(api_anahtari_oku())
        self.api_durum.setText("✓ Kayıtlı bir anahtar var." if var else "Kayıtlı anahtar yok (yerel ayrıştırıcı kullanılır).")

    def _api_kaydet(self):
        anahtar = self.api_alani.text().strip()
        if not anahtar:
            return
        try:
            api_anahtari_yaz(anahtar)
        except Exception as e:
            QMessageBox.warning(self, "Anahtar", f"Anahtar kaydedilemedi ({ANAHTAR_DEPOSU}): {e}")
            return
        self.api_alani.clear()
        self._api_durum_guncelle()

    def _api_sil(self):
        api_anahtari_yaz(None)
        self._api_durum_guncelle()

    # ------------------------------------------------------------------ kapanış
    def accept(self):
        self._kisi_adi_degisti()
        self._onceki_degisti()
        alansiz = [k["ad"] for k in self.depo.kisiler if not k["alanlar"]]
        if alansiz:
            QMessageBox.warning(self, "Eksik alan", "Şu kişilerin hiç alanı seçili değil:\n" + "\n".join(alansiz))
            return
        ay = self.depo.ayarlar
        ay["min_aralik"] = self.min_aralik.value()
        ay["sure"] = self.sure.value()
        ay["model"] = self.model.currentText().strip() or MODELLER[0]
        ay["effort"] = self.effort.currentText()
        self.depo.kaydet()
        super().accept()

    def reject(self):
        self.depo.ayarlar.clear()
        self.depo.ayarlar.update(self._yedek)
        super().reject()
