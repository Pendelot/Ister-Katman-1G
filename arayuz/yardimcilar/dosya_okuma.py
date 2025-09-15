import json
import os
from typing import Any, Dict, List

_META_YOLU = os.path.join("modeller", "kucuk_siniflandirici", "meta.json")

try:
    from uygulama.ayarlar import ESIK_K1_OTOMATIK as _AUTO
except Exception:
    _AUTO = True


def jsonl_oku(yol: str) -> List[Dict[str, Any]]:
    kayitlar = []
    with open(yol, "r", encoding="utf-8") as f:
        for sat in f:
            sat = sat.strip()
            if not sat:
                continue
            try:
                kayitlar.append(json.loads(sat))
            except Exception:
                pass
    return kayitlar


def meta_esik_oku(varsayılan: float) -> float:
    if not _AUTO:
        return varsayılan
    try:
        with open(_META_YOLU, "r", encoding="utf-8") as f:
            j = json.load(f)
            deger = float(j.get("onerilen_esik_k1", varsayılan))
            return deger if 0.0 <= deger <= 1.0 else varsayılan
    except Exception:
        return varsayılan
