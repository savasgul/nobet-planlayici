"""Claude'un (ya da yerel ayrıştırıcının) çıkardığı kuralları gösterir; kullanıcı düzeltip onaylar."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QDialog, QDialogButtonBox, QHBoxLayout, QHeaderView, QLabel,
    QListWidget, QMessageBox, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout,
)

from nobet.kurallar import TURLER, TUR_ETIKET, KuralSonucu, gunleri_oku, gunleri_yaz
from nobet.takvim import AY_ADLARI, gun_sayisi


class KuralOnizleme(QDialog):
    def __init__(self, sonuc, tum_adlar, secili_adlar, yil, ay, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Kuralları onayla — {AY_ADLARI[ay - 1]} {yil}")
        self.resize(900, 560)
        self.sonuc_girdi = sonuc
        self.tum_adlar = tum_adlar
        self.secili_adlar = set(secili_adlar)
        self.n_gun = gun_sayisi(yil, ay)
        self.onaylanan = None

        bilgi = f"Kaynak: {sonuc.kaynak}"
        if sonuc.kullanim:
            u = sonuc.kullanim
            bilgi += f"  ·  {u['girdi']:,} girdi + {u['cikti']:,} çıktı token"
            if u.get("dolar") is not None:
                bilgi += f"  ·  yaklaşık ${u['dolar']:.3f}"
        ust = QLabel(bilgi)
        ust.setStyleSheet("color: gray;")

        aciklama = QLabel(
            "Günleri '3-5 12' biçiminde düzeltebilirsiniz. Mazeret ve nöbet istenen günler kesin "
            "kuraldır; nöbet istenmeyen günler mümkün olduğunca karşılanır."
        )
        aciklama.setWordWrap(True)

        self.tablo = QTableWidget(0, 1 + len(TURLER))
        self.tablo.setHorizontalHeaderLabels(["Kişi"] + [TUR_ETIKET[t] for t in TURLER])
        self.tablo.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        for i in range(1, 1 + len(TURLER)):
            self.tablo.horizontalHeader().setSectionResizeMode(i, QHeaderView.Stretch)
        self.tablo.setSelectionBehavior(QAbstractItemView.SelectRows)
        for ad, kural in sorted(sonuc.kurallar.items(), key=lambda x: tum_adlar.index(x[0])
                                if x[0] in tum_adlar else 999):
            self._satir_ekle(ad, kural)

        ekle = QPushButton("Satır ekle")
        ekle.clicked.connect(lambda: self._satir_ekle(None, {}))
        sil = QPushButton("Seçili satırı sil")
        sil.clicked.connect(self._satir_sil)
        satir = QHBoxLayout()
        satir.addWidget(ekle)
        satir.addWidget(sil)
        satir.addStretch()

        self.uyari_listesi = QListWidget()
        uyarilar = list(sonuc.uyarilar)
        for ad in sonuc.kurallar:
            if ad not in self.secili_adlar:
                uyarilar.append(f"{ad} bu ay nöbete dahil edilmemiş; kuralı yok sayılacak.")
        for u in uyarilar:
            self.uyari_listesi.addItem("⚠ " + u)
        self.uyari_listesi.setMaximumHeight(130)
        self.uyari_listesi.setVisible(bool(uyarilar))
        uyari_baslik = QLabel(f"Dikkat edilmesi gerekenler ({len(uyarilar)}):")
        uyari_baslik.setVisible(bool(uyarilar))

        dugmeler = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        dugmeler.button(QDialogButtonBox.Ok).setText("Onayla")
        dugmeler.button(QDialogButtonBox.Cancel).setText("Vazgeç")
        dugmeler.accepted.connect(self.accept)
        dugmeler.rejected.connect(self.reject)

        duzen = QVBoxLayout(self)
        duzen.addWidget(ust)
        duzen.addWidget(aciklama)
        duzen.addWidget(uyari_baslik)
        duzen.addWidget(self.uyari_listesi)
        duzen.addWidget(self.tablo, 1)
        duzen.addLayout(satir)
        duzen.addWidget(dugmeler)

    def _satir_ekle(self, ad, kural):
        r = self.tablo.rowCount()
        self.tablo.insertRow(r)
        secim = QComboBox()
        secim.addItems(self.tum_adlar)
        if ad:
            secim.setCurrentText(ad)
        self.tablo.setCellWidget(r, 0, secim)
        for j, tur in enumerate(TURLER, start=1):
            self.tablo.setItem(r, j, QTableWidgetItem(gunleri_yaz(kural.get(tur, ()))))

    def _satir_sil(self):
        r = self.tablo.currentRow()
        if r >= 0:
            self.tablo.removeRow(r)

    def accept(self):
        sonuc = KuralSonucu(kaynak=self.sonuc_girdi.kaynak, kullanim=self.sonuc_girdi.kullanim)
        hatalar = []
        for r in range(self.tablo.rowCount()):
            ad = self.tablo.cellWidget(r, 0).currentText()
            for j, tur in enumerate(TURLER, start=1):
                hucre = self.tablo.item(r, j)
                try:
                    sonuc.kisi(ad)[tur] |= gunleri_oku(hucre.text() if hucre else "", self.n_gun)
                except ValueError as e:
                    hatalar.append(f"{ad} / {TUR_ETIKET[tur]}: {e}")
        for ad, k in sonuc.kurallar.items():
            for g in k["mazeret"] & k["istenen"]:
                hatalar.append(f"{ad}: {g}. gün hem mazeret hem nöbet istenen gün.")
            for g in k["istenen"] & k["istenmeyen"]:
                hatalar.append(f"{ad}: {g}. gün hem isteniyor hem istenmiyor.")
        if hatalar:
            QMessageBox.warning(self, "Düzeltilmesi gerekenler", "\n".join(hatalar))
            return
        sonuc.kurallar = {a: v for a, v in sonuc.kurallar.items() if any(v.values())}
        self.onaylanan = sonuc
        super().accept()
