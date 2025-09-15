from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (
    QLabel,
    QCheckBox,
    QHeaderView,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QSlider,
    QStatusBar,
    QStyle,
    QSizePolicy,
    QTableView,
    QTextBrowser,
    QToolButton,
    QWidget,
)
import re


def _normalize_tr(s: str) -> str:
    if not s:
        return ""
    return (
        s.lower()
        .replace("ı", "i")
        .replace("İ", "i")
        .replace("ş", "s")
        .replace("Ş", "s")
        .replace("ğ", "g")
        .replace("Ğ", "g")
        .replace("ç", "c")
        .replace("Ç", "c")
        .replace("ö", "o")
        .replace("Ö", "o")
        .replace("ü", "u")
        .replace("Ü", "u")
    )


def _hex(qcolor) -> str:
    return qcolor.name()


class GorunumYoneticisi:
    def uygula(self, pencere: QMainWindow) -> None:
        pal = pencere.palette()
        self.renk_arka = _hex(pal.window().color())
        self.renk_yuzey = _hex(pal.button().color())
        self.renk_base = _hex(pal.base().color())
        self.renk_kenar = "#5b6780"
        self.renk_metin = _hex(pal.windowText().color())
        self.renk_vurg = "#6ea6ff"
        self._ikonlar(pencere)
        self._checkbox_chipleri(pencere)
        self._tablolar(pencere)
        self._sliderlar(pencere)
        self._arama_kutulari(pencere)
        self._ayrinti_paneli_etiketle(pencere)
        self._ayrinti_paneli_rengi(pencere)
        self._durum_cubugu(pencere)
        self._esik_kutucugu_ilk_deger(pencere)

    def _ikonlar(self, bilesen):
        for buton in bilesen.findChildren(QPushButton):
            self._buton_ikonla_akilli(buton)
        tum = bilesen.findChildren(QPushButton) + bilesen.findChildren(QToolButton)
        px = bilesen.style().pixelMetric(QStyle.PM_SmallIconSize)
        for w in tum:
            w.setMinimumHeight(30)
            w.setIconSize(QSize(px, px))

    def _buton_ikonla_akilli(self, buton: QPushButton) -> None:
        yazi = _normalize_tr(buton.text())
        sp, ipucu = None, None
        if "pdf" in yazi and "sec" in yazi:
            sp, ipucu = QStyle.SP_DirOpenIcon, "PDF seç"
        elif "jsonl" in yazi:
            sp, ipucu = QStyle.SP_DialogSaveButton, "Seçilenleri JSONL kaydet"
        elif "pdf" in yazi and "goster" in yazi:
            sp, ipucu = QStyle.SP_FileIcon, "PDF’de vurgula"
        if sp is not None:
            buton.setIcon(buton.style().standardIcon(sp))
            buton.setText("")
            buton.setToolTip(ipucu or "")

    def _checkbox_chipleri(self, bilesen):
        chip_stil = (
            f"QCheckBox{{background:{self.renk_yuzey};"
            f"border:1px solid {self.renk_kenar};"
            f"border-radius:14px; padding:2px 8px; color:{self.renk_metin};}}"
            f"QCheckBox::indicator{{width:14px;height:14px;border:1px solid {self.renk_kenar};"
            f"border-radius:4px;background:{self.renk_base};margin-right:6px;}}"
            f"QCheckBox::indicator:checked{{background:{self.renk_vurg};border-color:{self.renk_vurg};}}"
            f"QCheckBox:hover{{border-color:{self.renk_vurg};}}"
        )
        for cb in bilesen.findChildren(QCheckBox):
            y = _normalize_tr(cb.text())
            if "yalniz" in y and "secilen" in y:
                cb.setObjectName("yalniz_secilen_kutu")
            if "yalniz" in y and "aday" in y:
                cb.setObjectName("yalniz_aday_kutu")
            cb.setMinimumHeight(24)
            cb.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Fixed)
            cb.setTristate(False)
            cb.setEnabled(True)
            cb.setFocusPolicy(Qt.StrongFocus)
            cb.setStyleSheet(chip_stil)

    def _tablolar(self, bilesen):
        ss = f"""
        QTableView {{
            background: #333d4d;
            alternate-background-color: #374154;
            color: {self.renk_metin};
            gridline-color: {self.renk_kenar};
            border: 1px solid {self.renk_kenar};
            border-radius: 10px;
        }}
        QTableView::viewport {{ background: #333d4d; }}
        QHeaderView::section {{
            background: {self.renk_base};
            color: {self.renk_metin};
            border: 1px solid {self.renk_kenar};
            padding: 5px 8px; font-weight:600;
        }}
        QTableCornerButton::section {{
            background: {self.renk_base};
            border: 1px solid {self.renk_kenar};
        }}
        QScrollBar:vertical, QScrollBar:horizontal {{
            background: #3a4558; width: 12px; height: 12px; margin: 2px; border-radius: 6px;
        }}
        QScrollBar::handle:vertical, QScrollBar::handle:horizontal {{
            background: #6a7993; min-height: 24px; min-width: 24px; border-radius: 6px;
        }}
        QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover {{
            background: #8091ae;
        }}
        QScrollBar::add-line, QScrollBar::sub-line {{ background: transparent; width: 0; height: 0; }}
        """
        for tablo in bilesen.findChildren(QTableView):
            if tablo.verticalHeader():
                tablo.verticalHeader().setVisible(True)
                tablo.verticalHeader().setDefaultSectionSize(26)
            if tablo.horizontalHeader():
                hh: QHeaderView = tablo.horizontalHeader()
                hh.setVisible(True)
                hh.setMinimumSectionSize(90)
                hh.setStretchLastSection(True)
                hh.setHighlightSections(False)
            tablo.setAlternatingRowColors(True)
            tablo.setShowGrid(True)
            tablo.setStyleSheet(ss)

    def _sliderlar(self, bilesen):
        for sld in bilesen.findChildren(QSlider):
            sld.setTickPosition(QSlider.NoTicks)
            sld.setFixedHeight(18)
            if sld.minimumWidth() < 160:
                sld.setMinimumWidth(160)

    def _arama_kutulari(self, bilesen):
        for ln in bilesen.findChildren(QLineEdit):
            ph = _normalize_tr(ln.placeholderText() or "")
            ln.setClearButtonEnabled("ara" in ph)

    def _ayrinti_paneli_etiketle(self, bilesen):
        for w in bilesen.findChildren(QWidget):
            try:
                if w.metaObject().className() == "AyrintiPaneli":
                    if not w.objectName():
                        w.setObjectName("ayrinti_paneli")
                    for tb in w.findChildren(QTextBrowser):
                        tb.setObjectName("ayrinti_gorunum")
                    for lab in w.findChildren(QLabel):
                        lab.setStyleSheet(f"background: transparent; color:{self.renk_metin}; font-weight:600;")
            except Exception:
                pass

    def _ayrinti_paneli_rengi(self, bilesen):
        ss = (
            f"background:{self.renk_base}; color:{self.renk_metin}; "
            f"border:1px solid {self.renk_kenar}; border-radius:10px; padding:10px 12px;"
        )
        for tb in bilesen.findChildren(QTextBrowser):
            tb.setStyleSheet(ss)

    def _durum_cubugu(self, bilesen):
        sb_stil = f"background:{self.renk_base}; border-top:1px solid {self.renk_kenar}; color:{self.renk_metin};"
        rozet_stil = (
            f"background:{self.renk_yuzey}; border:1px solid {self.renk_kenar}; "
            f"border-radius:12px; padding:3px 10px; margin:2px 4px; color:{self.renk_metin}; font-weight:600;"
        )
        for sb in bilesen.findChildren(QStatusBar):
            sb.setObjectName("durum_cubugu")
            sb.setAutoFillBackground(True)
            sb.setStyleSheet(sb_stil)
            for lab in sb.findChildren(QLabel):
                lab.setStyleSheet(rozet_stil)

    def _esik_kutucugu_ilk_deger(self, bilesen):
        esik = self._bul_esik_degeri_metinden(bilesen) or "0,600"
        for ln in bilesen.findChildren(QLineEdit):
            ph = _normalize_tr(ln.placeholderText() or "")
            if ("esik" in ph or "eşik" in ph) and not (ln.text() or "").strip():
                ln.setText(esik)

    def _bul_esik_degeri_metinden(self, bilesen) -> str:
        for lab in bilesen.findChildren(QLabel):
            t = lab.text() or ""
            if "eşik" in _normalize_tr(t):
                m = re.search(r"(\d+[.,]\d+)", t)
                if m:
                    return m.group(1).replace(".", ",")
        return ""
