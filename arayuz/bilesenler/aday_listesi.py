from __future__ import annotations

import json
from typing import Dict, List, Optional

from PySide6.QtCore import QModelIndex, QSortFilterProxyModel, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableView,
    QVBoxLayout,
    QWidget,
)

KOLONLAR = ["Sayfa", "Satır", "Aday?", "Normatif", "K1 Olasılık", "Cümle", "Önceki", "Sonraki"]


class AdayFiltreModel(QSortFilterProxyModel):
    sayac_guncellendi = Signal()

    def __init__(self, ebeveyn=None):
        super().__init__(ebeveyn)
        self._arama_metin = ""
        self._sadece_aday = False
        self._normatif = "hepsi"
        self._esik = 0.60

    def set_arama_metin(self, metin: str):
        self._arama_metin = (metin or "").strip().lower()
        self.invalidateFilter()
        self.sayac_guncellendi.emit()

    def set_sadece_aday(self, v: bool):
        self._sadece_aday = bool(v)
        self.invalidateFilter()
        self.sayac_guncellendi.emit()

    def set_normatif(self, secim: str):
        self._normatif = secim or "hepsi"
        self.invalidateFilter()
        self.sayac_guncellendi.emit()

    def set_esik(self, deger: float):
        self._esik = float(deger)
        self.invalidateFilter()
        self.sayac_guncellendi.emit()

    def filterAcceptsRow(self, source_row: int, source_parent: QModelIndex) -> bool:
        m = self.sourceModel()
        if m is None:
            return True

        ix_aday = m.index(source_row, 2, source_parent)
        ix_norm = m.index(source_row, 3, source_parent)
        ix_k1 = m.index(source_row, 4, source_parent)
        ix_cumle = m.index(source_row, 5, source_parent)
        ix_onc = m.index(source_row, 6, source_parent)
        ix_son = m.index(source_row, 7, source_parent)

        aday_bool = bool(ix_aday.data(Qt.UserRole))
        normatif = (ix_norm.data() or "").lower()
        k1_deger = ix_k1.data(Qt.UserRole)
        cumle = (ix_cumle.data() or "").lower()
        onceki = (ix_onc.data() or "").lower()
        sonraki = (ix_son.data() or "").lower()

        if self._sadece_aday and not aday_bool:
            return False
        if self._normatif != "hepsi" and normatif != self._normatif:
            return False
        if k1_deger is not None and k1_deger < self._esik:
            return False
        if self._arama_metin:
            metin = " ".join([cumle, onceki, sonraki])
            if self._arama_metin not in metin:
                return False
        return True


class AdayListesiGorunumu(QWidget):
    def __init__(self, ebeveyn=None):
        super().__init__(ebeveyn)

        self.model = QStandardItemModel(0, len(KOLONLAR), self)
        self.model.setHorizontalHeaderLabels(KOLONLAR)

        self.filtre = AdayFiltreModel(self)
        self.filtre.setSourceModel(self.model)
        self.filtre.sayac_guncellendi.connect(self._sayaci_guncelle)

        self.tablo = QTableView(self)
        self.tablo.setModel(self.filtre)
        self.tablo.setSortingEnabled(True)
        self.tablo.setAlternatingRowColors(True)
        self.tablo.setSelectionBehavior(QTableView.SelectRows)
        self.tablo.setWordWrap(True)
        self.tablo.horizontalHeader().setStretchLastSection(True)
        self.tablo.verticalHeader().setVisible(False)

        self.girdi_arama = QLineEdit()
        self.girdi_arama.setPlaceholderText("Cümle/bağlam içinde ara...")
        self.kutu_sadece_aday = QCheckBox("Sadece adaylar")
        self.secim_normatif = QComboBox()
        self.secim_normatif.addItems(["hepsi", "shall", "must", "should", "may", "can"])

        self.spin_esik = QDoubleSpinBox()
        self.spin_esik.setRange(0.0, 1.0)
        self.spin_esik.setSingleStep(0.05)
        self.spin_esik.setDecimals(2)
        self.spin_esik.setValue(0.60)

        self.duk = QPushButton("Tabloyu Yenile")
        self.etiket_sayac = JLabelSayac()

        ust = QHBoxLayout()
        ust.addWidget(QLabel("Ara:"))
        ust.addWidget(self.girdi_arama, 1)
        ust.addWidget(self.kutu_sadece_aday)
        ust.addWidget(QLabel("Normatif:"))
        ust.addWidget(self.secim_normatif)
        ust.addWidget(QLabel("K1 Eşik:"))
        ust.addWidget(self.spin_esik)
        ust.addStretch()
        ust.addWidget(self.etiket_sayac)
        ust.addWidget(self.duk)

        ana = QVBoxLayout()
        ana.addLayout(ust)
        ana.addWidget(self.tablo, 1)
        self.setLayout(ana)

        self.girdi_arama.textChanged.connect(self.filtre.set_arama_metin)
        self.kutu_sadece_aday.toggled.connect(self.filtre.set_sadece_aday)
        self.secim_normatif.currentTextChanged.connect(self.filtre.set_normatif)
        self.spin_esik.valueChanged.connect(self.filtre.set_esik)
        self.duk.clicked.connect(self._sayaci_guncelle)

        self._jsonl_yolu: Optional[str] = None
        self._sayaci_guncelle()

    def verileri_yukle(self, jsonl_yolu: str):
        self._jsonl_yolu = jsonl_yolu
        self.model.removeRows(0, self.model.rowCount())

        kayitlar: List[Dict] = []
        with open(jsonl_yolu, "r", encoding="utf-8") as f:
            for sat in f:
                sat = sat.strip()
                if not sat:
                    continue
                try:
                    kayitlar.append(json.loads(sat))
                except Exception:
                    continue

        yesil = QBrush(QColor(220, 255, 220))

        for k in kayitlar:
            sayfa = k.get("sayfa", "")
            satir_araligi = k.get("satir_araligi", ["", ""])
            satir_str = f"{satir_araligi[0]}-{satir_araligi[1]}" if isinstance(satir_araligi, list) and len(satir_araligi) == 2 else ""
            aday_mi = bool(k.get("aday_mi", False))
            normatif = (k.get("normatif_kelime") or "")
            k1 = k.get("k1_olasilik", None)
            k1_goster = f"{k1:.2f}" if isinstance(k1, float) else ""
            cumle = k.get("cumle", "")
            baglam = k.get("baglam")
            onceki = baglam[0] if isinstance(baglam, list) and len(baglam) > 0 else ""
            sonraki = baglam[1] if isinstance(baglam, list) and len(baglam) > 1 else ""

            satir = [
                QStandardItem(str(sayfa)),
                QStandardItem(satir_str),
                QStandardItem("✓" if aday_mi else "—"),
                QStandardItem(normatif),
                QStandardItem(k1_goster),
                QStandardItem(cumle),
                QStandardItem(onceki),
                QStandardItem(sonraki),
            ]
            for it in satir:
                it.setEditable(False)

            satir[2].setData(aday_mi, Qt.UserRole)
            satir[4].setData(k1 if isinstance(k1, float) else None, Qt.UserRole)

            if isinstance(k1, float) and k1 >= self.spin_esik.value():
                for it in satir:
                    it.setBackground(yesil)

            self.model.appendRow(satir)

        self.tablo.resizeColumnsToContents()
        self._sayaci_guncelle()

    def _sayaci_guncelle(self):
        toplam = self.model.rowCount()
        gorunen = self.filtre.rowCount()
        self.etiket_sayac.setText(f"Toplam: {toplam} • Görünen: {gorunen}")


class JLabelSayac(QLabel):
    def __init__(self, metin: str = "Toplam: 0 • Görünen: 0", ebeveyn=None):
        super().__init__(metin, ebeveyn)
        self.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
