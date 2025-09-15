import re
from typing import Dict

from PySide6.QtCore import QModelIndex, QSortFilterProxyModel


def _normalize(metin: str) -> str:
    s = (metin or "").casefold()
    s = s.replace("\u00a0", " ")
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"(\w)-\s+(\w)", r"\1\2", s)
    return s.strip()


class AdayFiltre(QSortFilterProxyModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._yalniz_k1 = False
        self._yalniz_aday = False
        self._min_p = 0.0
        self._arama = ""
        self._kolon = {
            "sayfa": 0,
            "cumle": 1,
            "aday_mi": 2,
            "k1_olasilik": 3,
            "k1_secilen": 4,
            "k1_secilen_ve_aday": 5,
            "normatif_kelime": 6,
        }

    def kolonlari_ayarla(self, harita: Dict[str, int]):
        self._kolon.update(harita)

    def set_yalniz_k1(self, v: bool):
        self._yalniz_k1 = bool(v)
        self.invalidateFilter()

    def set_yalniz_aday(self, v: bool):
        self._yalniz_aday = bool(v)
        self.invalidateFilter()

    def set_min_p(self, p: float):
        self._min_p = float(p)
        self.invalidateFilter()

    def set_arama(self, s: str):
        self._arama = _normalize(s)
        self.invalidateFilter()

    def _as_bool(self, val) -> bool:
        if isinstance(val, bool):
            return val
        s = str(val).strip().casefold()
        return s in ("true", "1", "evet", "yes")

    def filterAcceptsRow(self, row: int, parent: QModelIndex) -> bool:
        src = self.sourceModel()
        if not src:
            return True
        idx = src.index
        try:
            p = float(src.data(idx(row, self._kolon["k1_olasilik"], parent)) or 0.0)
        except Exception:
            p = 0.0
        aday = self._as_bool(src.data(idx(row, self._kolon["aday_mi"], parent)))
        secilen = self._as_bool(src.data(idx(row, self._kolon["k1_secilen"], parent)))
        cumle_raw = src.data(idx(row, self._kolon["cumle"], parent)) or ""
        norm_raw = src.data(idx(row, self._kolon["normatif_kelime"], parent)) or ""
        cumle = _normalize(str(cumle_raw))
        norm = _normalize(str(norm_raw))
        if self._arama:
            if (self._arama not in cumle) and (self._arama not in norm):
                return False
            if self._yalniz_k1 and not secilen:
                return False
            if self._yalniz_aday and not aday:
                return False
            return True
        if self._yalniz_k1 and not secilen:
            return False
        if self._yalniz_aday and not aday:
            return False
        if p < self._min_p:
            return False
        return True
