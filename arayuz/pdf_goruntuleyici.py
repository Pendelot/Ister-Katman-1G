from __future__ import annotations

import hashlib
import re
from typing import Iterable, List, Dict, Tuple, Optional

import fitz
from PySide6.QtCore import Qt, QRectF, QPoint, Signal
from PySide6.QtGui import (
    QAction,
    QColor,
    QClipboard,
    QContextMenuEvent,
    QGuiApplication,
    QImage,
    QKeySequence,
    QMouseEvent,
    QPainter,
    QPixmap,
)
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QScrollArea,
    QSlider,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)


def _bosluk_sadelestir(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip())


def _cumle_hash(cumleler: List[str]) -> str:
    h = hashlib.sha1()
    for s in cumleler:
        h.update(s.encode("utf-8", "ignore"))
        h.update(b"|")
    return h.hexdigest()


_NORM_TOKEN = re.compile(r"[^0-9A-Za-z\.]+")


def _norm_token(s: str) -> str:
    return _NORM_TOKEN.sub("", (s or "").casefold())


def _cumleyi_tokenize_et(cumle: str) -> List[str]:
    toks = [t for t in _bosluk_sadelestir(cumle).split(" ") if t]
    toks = [_norm_token(t) for t in toks]
    return [t for t in toks if t]


class SecilebilirLabel(QLabel):
    secim_degisti = Signal(QRectF)

    def __init__(self, ebeveyn=None):
        super().__init__(ebeveyn)
        self.setAlignment(Qt.AlignCenter)
        self._secim: Optional[QRectF] = None
        self._surukleme = False
        self._bas_nok: Optional[QPoint] = None
        self.setMouseTracking(True)
        self.setContextMenuPolicy(Qt.DefaultContextMenu)

    def secimi_al(self) -> Optional[QRectF]:
        return self._secim

    def secimi_temizle(self):
        self._secim = None
        self.update()
        self.secim_degisti.emit(QRectF())

    def mousePressEvent(self, ev: QMouseEvent):
        if ev.button() == Qt.LeftButton:
            self._surukleme = True
            self._bas_nok = ev.position().toPoint()
            self._secim = QRectF(self._bas_nok, self._bas_nok)
            self.update()
            self.secim_degisti.emit(self._secim or QRectF())
        super().mousePressEvent(ev)

    def mouseMoveEvent(self, ev: QMouseEvent):
        if self._surukleme and self._bas_nok is not None:
            p = ev.position().toPoint()
            r = QRectF(self._bas_nok, p)
            self._secim = r.normalized()
            self.update()
            self.secim_degisti.emit(self._secim or QRectF())
        super().mouseMoveEvent(ev)

    def mouseReleaseEvent(self, ev: QMouseEvent):
        if ev.button() == Qt.LeftButton and self._surukleme:
            self._surukleme = False
            if self._secim and (self._secim.width() < 4 or self._secim.height() < 4):
                self._secim = None
                self.update()
                self.secim_degisti.emit(QRectF())
        super().mouseReleaseEvent(ev)

    def contextMenuEvent(self, ev: QContextMenuEvent):
        m = QMenu(self)
        a_copy = m.addAction("Seçimi Kopyala")
        a_clear = m.addAction("Seçimi Temizle")
        act = m.exec(ev.globalPos())
        if act == a_copy:
            wnd = self.window()
            if hasattr(wnd, "_kopyala_tetikle"):
                wnd._kopyala_tetikle()
        elif act == a_clear:
            self.secimi_temizle()

    def paintEvent(self, e):
        super().paintEvent(e)
        if self._secim:
            p = QPainter(self)
            p.setRenderHint(QPainter.Antialiasing, False)
            p.setPen(QColor(255, 193, 7, 200))
            p.setBrush(QColor(255, 235, 59, 60))
            p.drawRect(self._secim)
            p.end()


class PdfGoruntuleyici(QDialog):
    def __init__(self, pdf_yolu: str, secili_cumleler: Iterable[str] | None = None, ebeveyn: QWidget | None = None):
        super().__init__(ebeveyn)
        self.setWindowTitle("PDF Görüntüleyici")
        self.resize(1000, 800)

        self.pdf_yolu = pdf_yolu
        self.cumleler: List[str] = [str(c).strip() for c in (secili_cumleler or []) if (c or "").strip()]
        self.cumle_tokenleri: List[List[str]] = [_cumleyi_tokenize_et(c) for c in self.cumleler]
        self.cumle_hash = _cumle_hash([" ".join(toks) for toks in self.cumle_tokenleri])

        self.doc = fitz.open(self.pdf_yolu)
        self.n_pages = self.doc.page_count
        self.page_ix = 0

        self._rect_cache: Dict[Tuple[int, str], List[fitz.Rect]] = {}
        self._render_cache: Dict[Tuple[int, int, str], QImage] = {}
        self._word_cache: Dict[int, List[Tuple[str, fitz.Rect]]] = {}

        self.lbl = SecilebilirLabel()
        self.lbl.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.lbl.secim_degisti.connect(lambda *_: None)

        self.scroll = QScrollArea()
        self.scroll.setWidget(self.lbl)
        self.scroll.setWidgetResizable(False)
        self.scroll.setAlignment(Qt.AlignCenter)

        self.lbl_info = QLabel("")
        self.btn_prev = QPushButton("◀ Önceki")
        self.btn_next = QPushButton("Sonraki ▶")
        self.btn_fitw = QPushButton("Genişliğe Sığdır")
        self.btn_zoom_out = QPushButton("−")
        self.btn_zoom_in = QPushButton("+")
        self.sld_zoom = QSlider(Qt.Horizontal)
        self.sld_zoom.setRange(50, 400)
        self.sld_zoom.setValue(160)
        self.zoom_percent = self.sld_zoom.value()

        nav = QHBoxLayout()
        nav.addWidget(self.btn_prev)
        nav.addWidget(self.btn_next)
        nav.addSpacing(12)
        nav.addWidget(self.btn_fitw)
        nav.addSpacing(12)
        nav.addWidget(QLabel("Yakınlaştır:"))
        nav.addWidget(self.btn_zoom_out)
        nav.addWidget(self.sld_zoom, 1)
        nav.addWidget(self.btn_zoom_in)
        nav.addSpacing(12)
        nav.addWidget(self.lbl_info)

        ana = QVBoxLayout(self)
        ana.addWidget(self.scroll, 1)
        ana.addLayout(nav)

        self._act_prev = QAction(self)
        self._act_prev.setShortcut(QKeySequence.MoveToPreviousPage)
        self._act_prev.triggered.connect(lambda: self._goto_page(self.page_ix - 1))
        self.addAction(self._act_prev)

        self._act_next = QAction(self)
        self._act_next.setShortcut(QKeySequence.MoveToNextPage)
        self._act_next.triggered.connect(lambda: self._goto_page(self.page_ix + 1))
        self.addAction(self._act_next)

        self._act_copy = QAction(self)
        self._act_copy.setShortcut(QKeySequence.Copy)
        self._act_copy.triggered.connect(self._kopyala_tetikle)
        self.addAction(self._act_copy)

        self.btn_prev.clicked.connect(lambda: self._goto_page(self.page_ix - 1))
        self.btn_next.clicked.connect(lambda: self._goto_page(self.page_ix + 1))
        self.btn_zoom_in.clicked.connect(lambda: self._set_zoom(self.zoom_percent + 10))
        self.btn_zoom_out.clicked.connect(lambda: self._set_zoom(self.zoom_percent - 10))
        self.sld_zoom.valueChanged.connect(self._set_zoom)
        self.btn_fitw.clicked.connect(self._fit_width)

        self._render_current()

    def wheelEvent(self, ev):
        if ev.modifiers() & Qt.ControlModifier:
            delta = ev.angleDelta().y()
            if delta > 0:
                self._set_zoom(self.zoom_percent + 10)
            elif delta < 0:
                self._set_zoom(self.zoom_percent - 10)
        else:
            super().wheelEvent(ev)

    def keyPressEvent(self, ev):
        if ev.key() in (Qt.Key_PageUp, Qt.Key_Up):
            self._goto_page(self.page_ix - 1)
            return
        if ev.key() in (Qt.Key_PageDown, Qt.Key_Down, Qt.Key_Space):
            self._goto_page(self.page_ix + 1)
            return
        super().keyPressEvent(ev)

    def _set_zoom(self, val: int):
        v = max(50, min(400, int(val)))
        if v == self.zoom_percent:
            return
        self.zoom_percent = v
        self.sld_zoom.blockSignals(True)
        self.sld_zoom.setValue(v)
        self.sld_zoom.blockSignals(False)
        self._render_current()

    def _fit_width(self):
        view_w = max(200, self.scroll.viewport().width())
        page = self.doc.load_page(self.page_ix)
        page_w = float(page.rect.width)
        hedef = int(max(50, min(400, (view_w / page_w) * 100)))
        self._set_zoom(hedef)

    def _goto_page(self, ix: int):
        if self.n_pages <= 0:
            return
        ix = max(0, min(self.n_pages - 1, ix))
        if ix == self.page_ix:
            return
        self.page_ix = ix
        self.lbl.secimi_temizle()
        self.scroll.verticalScrollBar().setValue(0)
        self._render_current()

    def _render_current(self):
        key = (self.page_ix, self.zoom_percent, self.cumle_hash)
        img = self._render_cache.get(key)

        page = self.doc.load_page(self.page_ix)
        z = self.zoom_percent / 100.0
        if img is None:
            rects = self._sayfa_vurgularini_hesapla(page)
            mat = fitz.Matrix(z, z)
            pix = page.get_pixmap(matrix=mat, alpha=False)
            img = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format_RGB888).copy()
            if rects:
                painter = QPainter(img)
                color = QColor(255, 235, 59, 90)
                painter.setPen(Qt.NoPen)
                painter.setBrush(color)
                for r in rects:
                    painter.drawRect(QRectF(r.x0 * z, r.y0 * z, (r.x1 - r.x0) * z, (r.y1 - r.y0) * z))
                painter.end()
            self._render_cache[key] = img

        self.lbl.setPixmap(QPixmap.fromImage(img))
        self.lbl.setFixedSize(img.width(), img.height())
        self._update_info()

    def _update_info(self):
        self.lbl_info.setText(
            f"Sayfa {self.page_ix + 1} / {self.n_pages}  •  Yakınlaştırma {self.zoom_percent}%  •  İpucu: Seç → Ctrl+C"
        )
        self.btn_prev.setEnabled(self.page_ix > 0)
        self.btn_next.setEnabled(self.page_ix < self.n_pages - 1)

    def _sayfa_kelimeleri(self, page: fitz.Page) -> List[Tuple[str, fitz.Rect]]:
        if page.number in self._word_cache:
            return self._word_cache[page.number]
        words = page.get_text("words")
        sonuc: List[Tuple[str, fitz.Rect]] = []
        for w in words:
            try:
                x0, y0, x1, y1, t = w[0], w[1], w[2], w[3], w[4]
            except Exception:
                x0, y0, x1, y1, t = w[0], w[1], w[2], w[3], str(w[4])
            norm = _norm_token(t)
            if not norm:
                continue
            sonuc.append((norm, fitz.Rect(x0, y0, x1, y1)))
        self._word_cache[page.number] = sonuc
        return sonuc

    def _match_cumle_tokens(self, page_tokens: List[Tuple[str, fitz.Rect]], hedef: List[str]) -> List[List[fitz.Rect]]:
        if not hedef or not page_tokens:
            return []
        pw = [t for t, _ in page_tokens]
        rects = [r for _, r in page_tokens]
        N, M = len(pw), len(hedef)
        eslesmeler: List[List[fitz.Rect]] = []
        i = 0
        while i < N:
            if pw[i] != hedef[0] and not (i + 1 < N and (pw[i] + pw[i + 1]) == hedef[0]):
                i += 1
                continue
            k = i
            j = 0
            parca_rectler: List[fitz.Rect] = []
            basarili = True
            while j < M:
                if k >= N:
                    basarili = False
                    break
                if pw[k] == hedef[j]:
                    parca_rectler.append(rects[k])
                    k += 1
                    j += 1
                elif (k + 1 < N) and ((pw[k] + pw[k + 1]) == hedef[j]):
                    parca_rectler.append(rects[k] | rects[k + 1])
                    k += 2
                    j += 1
                else:
                    basarili = False
                    break
            if basarili and parca_rectler:
                eslesmeler.append(parca_rectler)
                i = k
            else:
                i += 1
        return eslesmeler

    def _sayfa_vurgularini_hesapla(self, page: fitz.Page) -> List[fitz.Rect]:
        cache_key = (page.number, self.cumle_hash)
        if cache_key in self._rect_cache:
            return self._rect_cache[cache_key]
        tum_rectler: List[fitz.Rect] = []
        page_tokens = self._sayfa_kelimeleri(page)
        for hedef_tokens in self.cumle_tokenleri:
            if not hedef_tokens:
                continue
            eslesmeler = self._match_cumle_tokens(page_tokens, hedef_tokens)
            for rect_list in eslesmeler:
                tum_rectler.extend(rect_list)
        self._rect_cache[cache_key] = tum_rectler
        return tum_rectler

    def _kopyala_tetikle(self):
        sel = self.lbl.secimi_al()
        if not sel or sel.isNull():
            return
        z = self.zoom_percent / 100.0
        pdf_rect = fitz.Rect(sel.left() / z, sel.top() / z, sel.right() / z, sel.bottom() / z)
        page = self.doc.load_page(self.page_ix)
        blocks = page.get_text("blocks")
        satirlar: List[Tuple[float, float, str]] = []
        for b in blocks:
            bx0, by0, bx1, by1 = b[0], b[1], b[2], b[3]
            brect = fitz.Rect(bx0, by0, bx1, by1)
            if brect.intersects(pdf_rect) and isinstance(b[4], str):
                for line in b[4].splitlines():
                    lt = line.strip()
                    if lt:
                        satirlar.append((by0, bx0, lt))
        if not satirlar:
            return
        satirlar.sort(key=lambda x: (round(x[0], 1), round(x[1], 1)))
        metin = "\n".join(s for _, __, s in satirlar)
        QGuiApplication.clipboard().setText(metin, QClipboard.Clipboard)
