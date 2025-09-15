from PySide6.QtCore import Qt, Signal, Slot
from PySide6.QtWidgets import QButtonGroup, QDoubleSpinBox, QHBoxLayout, QLabel, QRadioButton, QSlider, QWidget


class OlasilikKontrolu(QWidget):
    degisti = Signal(float)

    def __init__(self, baslangic: float, parent=None):
        super().__init__(parent)
        self.setObjectName("OlasilikKontrolu")
        self._kilitli = False

        self.grp = QButtonGroup(self)
        self.rad_kesin = QRadioButton("Kesinlik")
        self.rad_dengeli = QRadioButton("Dengeli")
        self.rad_kapsama = QRadioButton("Kapsama")
        for i, btn in enumerate([self.rad_kesin, self.rad_dengeli, self.rad_kapsama]):
            self.grp.addButton(btn, i)

        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, 100)
        self.slider.setSingleStep(1)

        self.spin = QDoubleSpinBox()
        self.spin.setRange(0.0, 1.0)
        self.spin.setDecimals(3)
        self.spin.setSingleStep(0.01)

        self.set_deger(baslangic, preset=None)

        ust = QHBoxLayout(self)
        for b in (self.rad_kesin, self.rad_dengeli, self.rad_kapsama):
            ust.addWidget(b)
        ust.addSpacing(12)
        ust.addWidget(QLabel("Eşik:"))
        ust.addWidget(self.slider, 1)
        ust.addWidget(self.spin)

        self.grp.idToggled.connect(self._preset_degisti)
        self.slider.valueChanged.connect(self._slider_degisti)
        self.spin.valueChanged.connect(self._spin_degisti)

        self.setStyleSheet(
            """
            #OlasilikKontrolu QRadioButton { padding:2px 6px; }
            #OlasilikKontrolu QRadioButton::indicator { width:12px; height:12px; }
            """
        )

    def set_deger(self, p: float, preset: str | None):
        self._kilitli = True
        p = max(0.0, min(1.0, float(p)))
        self.slider.setValue(int(round(p * 100)))
        self.spin.setValue(p)
        if preset is not None:
            if preset == "kesin":
                self.rad_kesin.setChecked(True)
            elif preset == "dengeli":
                self.rad_dengeli.setChecked(True)
            elif preset == "kapsama":
                self.rad_kapsama.setChecked(True)
        self._kilitli = False
        self.degisti.emit(p)

    @Slot(int, bool)
    def _preset_degisti(self, _id: int, aktif: bool):
        if not aktif or self._kilitli:
            return
        if _id == 0:
            self.set_deger(0.90, preset="kesin")
        elif _id == 1:
            self.set_deger(0.75, preset="dengeli")
        elif _id == 2:
            self.set_deger(0.50, preset="kapsama")

    @Slot(int)
    def _slider_degisti(self, v: int):
        if self._kilitli:
            return
        p = v / 100.0
        self._kilitli = True
        self.spin.setValue(p)
        self._kilitli = False
        self.degisti.emit(p)

    @Slot(float)
    def _spin_degisti(self, p: float):
        if self._kilitli:
            return
        p = max(0.0, min(1.0, float(p)))
        self._kilitli = True
        self.slider.setValue(int(round(p * 100)))
        self._kilitli = False
        self.degisti.emit(p)
