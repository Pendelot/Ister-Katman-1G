import html
from typing import Any, Dict, Optional

from PySide6.QtCore import Qt, Slot
from PySide6.QtGui import QGuiApplication, QClipboard
from PySide6.QtWidgets import QLabel, QPushButton, QTextBrowser, QVBoxLayout, QWidget

from arayuz.yardimcilar.html_bicim import baglam_html


class AyrintiPaneli(QWidget):
    def __init__(self, ebeveyn=None):
        super().__init__(ebeveyn)
        self._son_kayit: Optional[Dict[str, Any]] = None

        self.lbl_baslik = QLabel("Ayrıntı")
        self.gorunum = QTextBrowser()
        self.btn_kopyala = QPushButton("Metni Kopyala")

        self.setObjectName("ayrinti_paneli")
        self.lbl_baslik.setObjectName("ayrinti_baslik")
        self.gorunum.setObjectName("ayrinti_gorunum")
        self.btn_kopyala.setObjectName("btn_kopyala")

        self.gorunum.setOpenExternalLinks(False)

        renk_yuzey = "#404a5a"
        renk_base = "#3a4454"
        renk_kenar = "#5b6780"
        renk_metin = "#f5f7fa"
        renk_vurg = "#6ea6ff"

        self.setStyleSheet(
            f"""
            QWidget#ayrinti_paneli {{
                background: {renk_yuzey};
                border: 1px solid {renk_kenar};
                border-radius: 14px;
            }}
            QLabel#ayrinti_baslik {{
                background: transparent;
                color: {renk_metin};
                font-weight: 600;
                padding: 4px 6px;
            }}
            QTextBrowser#ayrinti_gorunum {{
                background: {renk_base};
                color: {renk_metin};
                border: 1px solid {renk_kenar};
                border-radius: 10px;
                padding: 10px 12px;
            }}
            QPushButton#btn_kopyala {{
                background: {renk_base};
                color: {renk_metin};
                border: 1px solid {renk_kenar};
                border-radius: 10px;
                padding: 6px 10px;
            }}
            QPushButton#btn_kopyala:hover {{
                border-color: {renk_vurg};
            }}
            """
        )

        ana = QVBoxLayout(self)
        ana.setContentsMargins(10, 10, 10, 10)
        ana.setSpacing(8)
        ana.addWidget(self.lbl_baslik, 0)
        ana.addWidget(self.gorunum, 1)
        ana.addWidget(self.btn_kopyala, 0, alignment=Qt.AlignRight)

        self.btn_kopyala.clicked.connect(self._secili_metni_kopyala)

    def _rozet(self, yazi: str) -> str:
        return (
            '<span style="display:inline-block;'
            'background:#3b4250;color:#f4f7fb;'
            'border:1px solid #525c6d;'
            'border-radius:10px;padding:2px 8px;'
            'margin-right:6px;font-weight:600;">'
            f'{html.escape(yazi)}</span>'
        )

    def set_kayit(self, k: Dict[str, Any]):
        self._son_kayit = k

        sayfa = k.get("sayfa", "")
        try:
            p = float(k.get("k1_olasilik", 0.0) or 0.0)
        except Exception:
            p = 0.0
        aday = bool(k.get("aday_mi", False))
        secilen = bool(k.get("k1_secilen", False))
        norm = k.get("normatif_kelime", "") or ""

        baslik = (
            "<div style='font-size:13px;line-height:1.4;margin-bottom:8px;'>"
            f"{self._rozet('Sayfa')} {html.escape(str(sayfa))} "
            f"{self._rozet('Olasılık(K1)')} {p:.4f} "
            f"{self._rozet('Aday')} {'Evet' if aday else 'Hayır'} "
            f"{self._rozet('Seçilen')} {'Evet' if secilen else 'Hayır'} "
            f"{self._rozet('Normatif')} {html.escape(norm)}"
            "</div>"
        )

        self.gorunum.setHtml(baslik + baglam_html(k))

    @Slot()
    def _secili_metni_kopyala(self):
        k = self._son_kayit
        if not k:
            return
        cumle = (k.get("cumle") or "").strip()
        try:
            p = float(k.get("k1_olasilik", 0.0) or 0.0)
        except Exception:
            p = 0.0
        sayfa = k.get("sayfa", "")
        sar = k.get("satir_araligi") or ["", ""]
        bas, bit = (sar + ["", ""])[:2]
        pano_metin = f"- {cumle}  (k1={p:.4f}, sayfa={sayfa}, satır={bas}-{bit})"
        QGuiApplication.clipboard().setText(pano_metin, QClipboard.Clipboard)
