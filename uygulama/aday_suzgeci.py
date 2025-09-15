import json
import os
import re
from typing import Dict, Iterable, List

try:
    from .ayarlar import NORMATIF_JSON_YOLU as _NORM_PATH
except Exception:
    _NORM_PATH = os.path.join("veri", "normatif_anahtarlar.json")


def normatif_listesi_oku(yol: str = _NORM_PATH) -> List[str]:
    try:
        with open(yol, "r", encoding="utf-8") as f:
            j = json.load(f)
            if isinstance(j, dict):
                j = j.get("anahtarlar") or j.get("keywords") or []
            if isinstance(j, list):
                return [str(x).strip() for x in j if str(x).strip()]
    except Exception:
        pass
    return ["shall", "must", "should", "may", "can"]


def normatif_listesi_yaz(liste: Iterable[str], yol: str = _NORM_PATH) -> None:
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    temiz = sorted({str(s).strip().lower() for s in liste if str(s).strip()})
    with open(yol, "w", encoding="utf-8") as f:
        json.dump(temiz, f, ensure_ascii=False, indent=2)


def _listeyi_desene_cevir(terimler: List[str]) -> re.Pattern:
    parcalar = []
    for t in terimler:
        t = t.strip().lower()
        if not t:
            continue
        if " " in t:
            p = r"\b" + r"\s+".join(map(re.escape, t.split())) + r"\b"
        else:
            p = r"\b" + re.escape(t) + r"\b"
        parcalar.append(p)
    if not parcalar:
        parcalar = [r"\b(?:shall|must|should|may|can)\b"]
    return re.compile("|".join(parcalar), re.I)


_NORM_RGX = _listeyi_desene_cevir(normatif_listesi_oku())


def adaylari_isaretle(kayitlar: List[Dict], normatif_liste: List[str] | None = None) -> List[Dict]:
    global _NORM_RGX
    if normatif_liste is not None:
        _NORM_RGX = _listeyi_desene_cevir(normatif_liste)
    for k in kayitlar:
        m = _NORM_RGX.search(k.get("cumle", ""))
        k["aday_mi"] = bool(m)
        k["normatif_kelime"] = m.group(0).lower() if m else None
    return kayitlar
