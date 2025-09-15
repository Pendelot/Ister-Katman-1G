import os
import sys
import json
from typing import Any, Dict, List

from PySide6.QtCore import Qt, Slot, QThreadPool
from PySide6.QtGui import QFont, QPixmap, QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QSplitter,
    QStatusBar,
    QTableView,
    QTabWidget,
    QVBoxLayout,
    QWidget,
    QHeaderView,
    QPushButton,
)

PROJE_KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJE_KOK not in sys.path:
    sys.path.insert(0, PROJE_KOK)

from arayuz.bilesenler.olasilik_kontrolu import OlasilikKontrolu
from arayuz.modeller.aday_filtre import AdayFiltre
from arayuz.delegeler.word_wrap import WordWrapDelegate
from arayuz.isci.tara_isci import Isaretci, TaraIsci
from arayuz.yardimcilar.dosya_okuma import jsonl_oku, meta_esik_oku
from arayuz.bilesenler.ayrinti_paneli import AyrintiPaneli
from arayuz.pdf_goruntuleyici import PdfGoruntuleyici

try:
    from uygulama.ayarlar import ESIK_K1 as _ESIK_K1
except Exception:
    _ESIK_K1 = 0.60


class AnaPencere(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Ister Katman-1")
        self.resize(1280, 780)

        self._pdf_yolu = ""
        self._jsonl_skor_yolu = ""
        self._kayitlar: List[Dict[str, Any]] = []
        self._kullanilan_esik = meta_esik_oku(_ESIK_K1)

        self.btn_pdf = QPushButton("PDF Seç")
        self.btn_tara = QPushButton("Tara")
        self.btn_kaydet_esik = QPushButton("Seçilen → JSONL")
        self.btn_kaydet_secilen_txt = QPushButton("Seçilen → TXT")
        self.btn_pdfde_goster = QPushButton("PDF'de Göster")
        self.edt_ara = QLineEdit()
        self.edt_ara.setPlaceholderText("Cümle içinde ara…")

        ust = QHBoxLayout()
        ust.addWidget(self.btn_pdf)
        ust.addWidget(self.btn_tara)
        ust.addWidget(self.btn_kaydet_esik)
        ust.addWidget(self.btn_kaydet_secilen_txt)
        ust.addWidget(self.btn_pdfde_goster)
        ust.addSpacing(8)

        cizgi = QFrame()
        cizgi.setFrameShape(QFrame.VLine)
        cizgi.setFrameShadow(QFrame.Sunken)
        cizgi.setStyleSheet("color: #5b6780;")
        ust.addWidget(cizgi)
        ust.addSpacing(8)

        logo_yolu = os.path.join(os.path.dirname(__file__), "ikonlar", "logo.png")
        self.lbl_logo = QLabel()
        self.lbl_logo.setObjectName("kurum_logosu")
        self.lbl_logo.setContentsMargins(0, 0, 0, 0)
        self.lbl_logo.setSizePolicy(self.btn_pdfde_goster.sizePolicy())
        hedef_yukseklik = max(self.btn_pdfde_goster.sizeHint().height() - 4, 24)
        pm = QPixmap(logo_yolu)
        if not pm.isNull():
            pm = pm.scaledToHeight(hedef_yukseklik, Qt.SmoothTransformation)
            self.lbl_logo.setPixmap(pm)
        self.lbl_logo.setAlignment(Qt.AlignVCenter | Qt.AlignLeft)
        self.lbl_logo.setStyleSheet("background: transparent;")
        ust.addWidget(self.lbl_logo)

        ust.addStretch(1)
        ust.addWidget(QLabel("Ara:"))
        ust.addWidget(self.edt_ara)

        self.kontrol = OlasilikKontrolu(self._kullanilan_esik, self)
        self.chk_yalniz_k1 = QCheckBox("Yalnız Seçilen")
        self.chk_yalniz_aday = QCheckBox("Yalnız Aday")
        alt = QHBoxLayout()
        alt.addWidget(self.kontrol, 1)
        alt.addSpacing(16)
        alt.addWidget(self.chk_yalniz_k1)
        alt.addWidget(self.chk_yalniz_aday)

        self.tablo = QTableView()
        self.model = QStandardItemModel(self)
        self.proxy = AdayFiltre(self)
        self.proxy.setSourceModel(self.model)
        self.tablo.setModel(self.proxy)
        self.tablo.setSortingEnabled(True)
        self.tablo.setAlternatingRowColors(True)
        self.tablo.setSelectionBehavior(QTableView.SelectRows)
        self.tablo.setWordWrap(True)
        self.tablo.setTextElideMode(Qt.ElideNone)
        self.tablo.verticalHeader().setDefaultSectionSize(28)
        self.tablo.verticalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.tablo.horizontalHeader().setStretchLastSection(True)
        self.tablo.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self._wrap_delegate = WordWrapDelegate(self.tablo)
        self.tablo.setItemDelegateForColumn(1, self._wrap_delegate)

        self.ayrinti_paneli = AyrintiPaneli(self)

        self.sekmeler = QTabWidget()
        self._sekme_ayrinti_olustur()

        splitter = QSplitter()
        splitter.addWidget(self.tablo_wrap())
        splitter.addWidget(self.sekmeler)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)

        self.lbl_log = QLabel("")
        self.lbl_log.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.lbl_log.setWordWrap(True)
        self.lbl_log.setStyleSheet("QLabel {font-family: Consolas, Monospace;}")
        self.prog = QProgressBar()
        self.prog.setRange(0, 1)
        self.prog.setValue(1)
        self.prog.setTextVisible(False)
        self.prog.setMaximumHeight(6)

        merkez = QWidget()
        ana = QVBoxLayout(merkez)
        ana.addLayout(ust)
        ana.addLayout(alt)
        ana.addWidget(splitter, 1)
        ana.addWidget(QLabel("İlerleme Günlüğü:"))
        ana.addWidget(self.lbl_log)
        ana.addWidget(self.prog)
        self.setCentralWidget(merkez)

        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.lbl_esik = QLabel(f"Eşik (K1): {meta_esik_oku(_ESIK_K1):.3f}")
        self.lbl_sayac = QLabel("Cümle: 0 • Aday: 0 • Seçilen: 0")
        self.status.addPermanentWidget(self.lbl_esik)
        self.status.addPermanentWidget(self.lbl_sayac)
        self._kull_esik_guncelle()

        self.havuz = QThreadPool.globalInstance()

        self.btn_pdf.clicked.connect(self.pdf_sec)
        self.btn_tara.clicked.connect(self.tara)
        self.btn_kaydet_esik.clicked.connect(self._kaydet_esik_ustu)
        self.btn_kaydet_secilen_txt.clicked.connect(self._kaydet_secilen_txt)
        self.btn_pdfde_goster.clicked.connect(self._pdfde_goster)
        self.edt_ara.textChanged.connect(self.proxy.set_arama)
        self.kontrol.degisti.connect(self.proxy.set_min_p)
        self.chk_yalniz_k1.toggled.connect(self.proxy.set_yalniz_k1)
        self.chk_yalniz_aday.toggled.connect(self.proxy.set_yalniz_aday)
        self.tablo.selectionModel().selectionChanged.connect(self._secim_degisti)

        self._kolonlar = ["sayfa", "cumle", "aday_mi", "k1_olasilik", "k1_secilen", "k1_secilen_ve_aday", "normatif_kelime"]
        self._modeli_hazirla(self._kolonlar)

        self.setStyleSheet(
            """
            QTableView { gridline-color:#E6E6EB; }
            QHeaderView::section { background:#f5f5f7; padding:6px; border:1px solid #E6E6EB; font-weight:600; }
            QStatusBar { background:#fafafa; }
            QPushButton { padding:6px 12px; }
            """
        )

    def tablo_wrap(self) -> QWidget:
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(0, 0, 0, 0)
        l.addWidget(self.tablo)
        return w

    def _sekme_ayrinti_olustur(self):
        ayrinti_w = QWidget()
        ayrinti_l = QVBoxLayout(ayrinti_w)
        ayrinti_l.setContentsMargins(0, 0, 0, 0)
        ayrinti_l.addWidget(self.ayrinti_paneli)
        self.sekmeler.addTab(ayrinti_w, "Ayrıntı")

    def _modeli_hazirla(self, kolonlar: List[str]):
        self.model.clear()
        self.model.setHorizontalHeaderLabels(kolonlar)
        harita = {k: self._kolonlar.index(k) for k in self._kolonlar}
        self.proxy.kolonlari_ayarla(harita)
        self.tablo.setColumnWidth(0, 70)
        self.tablo.setColumnWidth(1, 900)
        self.tablo.setTextElideMode(Qt.ElideNone)

    def _log_yaz(self, metin: str):
        onceki = self.lbl_log.text()
        self.lbl_log.setText((onceki + ("\n" if onceki else "") + metin).strip())

    def _sayac_guncelle(self, sayaclar: Dict[str, int]):
        secilen = sayaclar.get("secilen_k1", 0)
        cumle = sayaclar.get("cumle", 0)
        aday = sayaclar.get("aday", 0)
        self.lbl_sayac.setText(f"Cümle: {cumle} • Aday: {aday} • Seçilen: {secilen}")

    def _kull_esik_guncelle(self):
        esik = meta_esik_oku(_ESIK_K1)
        self.lbl_esik.setText(f"Eşik (K1): {esik:.3f}")
        self.kontrol.set_deger(esik, preset=None)
        self.btn_kaydet_esik.setText("Seçilen → JSONL")

    def _tablo_doldur(self, kayitlar: List[Dict[str, Any]]):
        self._modeli_hazirla(self._kolonlar)
        font_cumle = QFont()
        font_cumle.setPointSize(10)
        for k in kayitlar:
            satir: List[QStandardItem] = []
            sayfa = k.get("sayfa", "")
            cumle = k.get("cumle", "")
            aday_mi = bool(k.get("aday_mi", False))
            k1_p = float(k.get("k1_olasilik", 0.0) or 0.0)
            k1_sel = bool(k.get("k1_secilen", False))
            k1_sel_aday = bool(k.get("k1_secilen_ve_aday", False))
            normatif = k.get("normatif_kelime", "")

            degerler = [sayfa, cumle, aday_mi, f"{k1_p:.4f}", k1_sel, k1_sel_aday, normatif]
            for col, d in enumerate(degerler):
                it = QStandardItem(str(d))
                if col == 1:
                    it.setFont(font_cumle)
                it.setEditable(False)
                if col in (0, 3):
                    it.setTextAlignment(Qt.AlignVCenter | Qt.AlignRight)
                else:
                    it.setTextAlignment(Qt.AlignVCenter | Qt.AlignLeft)
                satir.append(it)
            self.model.appendRow(satir)
        self.tablo.resizeRowsToContents()

    def _kaydet_esik_ustu(self):
        if not self._kayitlar:
            QMessageBox.information(self, "Bilgi", "Önce bir PDF tarayın.")
            return
        secilenler = [k for k in self._kayitlar if bool(k.get("k1_secilen", False))]
        if not secilenler:
            QMessageBox.information(self, "Bilgi", "Seçilen kayıt bulunamadı.")
            return
        pdf_ad = os.path.splitext(os.path.basename(self._pdf_yolu or "cikti"))[0]
        klasor = os.path.join("ciktilar", "json")
        os.makedirs(klasor, exist_ok=True)
        yol = os.path.join(klasor, f"secilen_{pdf_ad}.jsonl")
        with open(yol, "w", encoding="utf-8") as f:
            for i, k in enumerate(secilenler, start=1):
                cumle = " ".join((k.get("cumle") or "").split())
                kayit = {"kayit_id": f"REQ-{i:04d}", "cumle": cumle}
                f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
        self._log_yaz(f"{len(secilenler)} kayıt kaydedildi → {yol}")
        QMessageBox.information(self, "Tamam", f"{len(secilenler)} kayıt kaydedildi:\n{yol}")

    @Slot()
    def _kaydet_secilen_txt(self):
        if not self._kayitlar:
            QMessageBox.information(self, "Bilgi", "Önce bir PDF tarayın.")
            return
        secilenler = []
        for k in self._kayitlar:
            if bool(k.get("k1_secilen", False)):
                try:
                    p = float(k.get("k1_olasilik", 0.0) or 0.0)
                except Exception:
                    p = 0.0
                sayfa = k.get("sayfa", "")
                sar = k.get("satir_araligi") or []
                bas = sar[0] if isinstance(sar, list) and len(sar) > 0 else ""
                bit = sar[1] if isinstance(sar, list) and len(sar) > 1 else bas
                cumle = " ".join((k.get("cumle") or "").split())
                secilenler.append((cumle, p, sayfa, bas, bit))
        if not secilenler:
            QMessageBox.information(self, "Bilgi", "Seçilen kayıt bulunamadı.")
            return
        pdf_ad = os.path.splitext(os.path.basename(self._pdf_yolu or "cikti"))[0]
        klasor = os.path.join("ciktilar", "txt")
        os.makedirs(klasor, exist_ok=True)
        yol = os.path.join(klasor, f"secilen_{pdf_ad}.txt")
        with open(yol, "w", encoding="utf-8") as f:
            for cumle, p, sayfa, bas, bit in secilenler:
                f.write(f"- {cumle} (k1={p:.4f}, sayfa={sayfa}, satır={bas}-{bit})\n\n")
        self._log_yaz(f"{len(secilenler)} seçilen kayıt TXT olarak kaydedildi → {yol}")
        QMessageBox.information(self, "Tamam", f"{len(secilenler)} seçilen kayıt kaydedildi:\n{yol}")

    @Slot()
    def _pdfde_goster(self):
        if not self._pdf_yolu:
            QMessageBox.information(self, "Bilgi", "Önce bir PDF seçiniz ve taratınız.")
            return
        if not self._kayitlar:
            QMessageBox.information(self, "Bilgi", "Önce bir PDF tarayın.")
            return
        secilen_cumleler: List[str] = []
        for k in self._kayitlar:
            if bool(k.get("k1_secilen", False)):
                secilen_cumleler.append(k.get("cumle") or "")
        if not secilen_cumleler:
            QMessageBox.information(self, "Bilgi", "Seçilen (k1_secilen=True) kayıt bulunamadı.")
            return
        try:
            dlg = PdfGoruntuleyici(self._pdf_yolu, secili_cumleler=secilen_cumleler, ebeveyn=self)
            dlg.exec()
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"PDF gösteriminde hata: {e}")

    @Slot()
    def pdf_sec(self):
        yol, _ = QFileDialog.getOpenFileName(self, "PDF Seç", "", "PDF Dosyaları (*.pdf)")
        if yol:
            self._pdf_yolu = yol
            self._log_yaz(f"PDF seçildi: {yol}")

    @Slot()
    def tara(self):
        if not self._pdf_yolu:
            QMessageBox.warning(self, "Uyarı", "Önce bir PDF seçiniz.")
            return
        self._log_yaz("Tarama başlatıldı.")
        self.btn_tara.setEnabled(False)
        self.btn_pdf.setEnabled(False)
        self.prog.setRange(0, 0)

        bildir = Isaretci()
        bildir.ilerleme.connect(self._log_yaz)
        bildir.bitti.connect(self._tara_bitti)
        bildir.hata.connect(self._tara_hata)

        isci = TaraIsci(self._pdf_yolu, bildir)
        self.havuz.start(isci)

    @Slot(str, dict)
    def _tara_bitti(self, jsonl_yolu: str, sayaclar: Dict[str, int]):
        self.btn_tara.setEnabled(True)
        self.btn_pdf.setEnabled(True)
        self.prog.setRange(0, 1)
        self.prog.setValue(1)
        self._jsonl_skor_yolu = jsonl_yolu
        self._log_yaz(f"Tamamlandı • Çıktı: {jsonl_yolu}")
        self._kull_esik_guncelle()
        try:
            self._kayitlar = jsonl_oku(jsonl_yolu)
            self._tablo_doldur(self._kayitlar)
            self._sayac_guncelle(sayaclar)
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"JSONL okunamadı:\n{e}")

    @Slot(str)
    def _tara_hata(self, hata: str):
        self.btn_tara.setEnabled(True)
        self.btn_pdf.setEnabled(True)
        self.prog.setRange(0, 1)
        self.prog.setValue(1)
        QMessageBox.critical(self, "Hata", f"Tarama sırasında hata oluştu:\n{hata}")

    def _secim_degisti(self, *_):
        idx = self.tablo.currentIndex()
        if not idx.isValid():
            self.ayrinti_paneli.gorunum.setHtml("<i>Sağda ayrıntı görmek için bir satır seçin…</i>")
            return
        src_idx = self.proxy.mapToSource(idx)
        satir = src_idx.row()
        try:
            k = self._kayitlar[satir]
        except Exception:
            self.ayrinti_paneli.gorunum.setHtml("<i>Satır verisi okunamadı.</i>")
            return
        self.ayrinti_paneli.set_kayit(k)


def main():
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    app = QApplication.instance() or QApplication(sys.argv)
    w = AnaPencere()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
