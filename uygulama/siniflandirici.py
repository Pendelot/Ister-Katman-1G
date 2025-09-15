from __future__ import annotations

import json
import os
import re
from typing import Dict, List, Tuple

from joblib import dump, load
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_recall_curve
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

_KRITIK_TERIMLER = {"shall", "must", "should", "may", "can", "be"}
OZEL_DURAK_KELIMELERI = sorted(set(ENGLISH_STOP_WORDS) - _KRITIK_TERIMLER)

_MODEL_YOLU = os.path.join("modeller", "kucuk_siniflandirici", "model.joblib")
_META_YOLU = os.path.join("modeller", "kucuk_siniflandirici", "meta.json")

_TEMIZLE_KALIPLARI = [
    (re.compile(r"\b(table|figure|fig|tab|section)\s+\d+(\.\d+)*\b", re.I), " "),
    (re.compile(r"\bbs\s*en\b", re.I), " "),
    (re.compile(r"\bthis\s+document\b", re.I), " "),
    (re.compile(r"\b\d+\b"), " "),
]


def _on_temizle(metin: str) -> str:
    for rgx, rep in _TEMIZLE_KALIPLARI:
        metin = rgx.sub(rep, metin)
    return re.sub(r"\s{2,}", " ", metin).strip()


def _kayit_metin_birlestir(k: Dict) -> str:
    cumle = k.get("cumle", "")
    baglam = k.get("baglam") or ["", ""]
    onceki = baglam[0] if isinstance(baglam, list) and len(baglam) > 0 else ""
    sonraki = baglam[1] if isinstance(baglam, list) and len(baglam) > 1 else ""
    birlesik = f"ONCEKI {onceki} CUMLE {cumle} SONRAKI {sonraki}"
    return birlesik.strip()


def _jsonl_oku(jsonl_yolu: str) -> List[Dict]:
    veriler: List[Dict] = []
    with open(jsonl_yolu, "r", encoding="utf-8") as f:
        for sat in f:
            sat = sat.strip()
            if not sat:
                continue
            try:
                veriler.append(json.loads(sat))
            except Exception:
                continue
    return veriler


def _onerilen_esik_k1(y_true, proba, hedef_precision=0.90) -> float:
    p, r, t = precision_recall_curve(y_true, proba)
    adaylar = [(t[i], p[i], r[i]) for i in range(len(t)) if p[i] >= hedef_precision]
    if adaylar:
        adaylar.sort(key=lambda x: (x[1], x[2], x[0]), reverse=True)
        return float(adaylar[0][0])
    en_iyi_f1, en_iyi_th = -1.0, 0.50
    for i in range(len(t)):
        if (p[i] + r[i]) > 0:
            f1 = 2 * p[i] * r[i] / (p[i] + r[i])
            if f1 > en_iyi_f1:
                en_iyi_f1, en_iyi_th = f1, t[i]
    return float(en_iyi_th)


def _kalibreli_lr():
    try:
        return CalibratedClassifierCV(
            estimator=LogisticRegression(class_weight="balanced", max_iter=200),
            method="sigmoid",
            cv=3,
        )
    except TypeError:
        return CalibratedClassifierCV(
            base_estimator=LogisticRegression(class_weight="balanced", max_iter=200),
            method="sigmoid",
            cv=3,
        )


class GereksinimSiniflandirici:
    def __init__(self, model_yolu: str = _MODEL_YOLU) -> None:
        self.model_yolu = model_yolu
        self.boru_hatti: Pipeline | None = None

    def yuklu_mu(self) -> bool:
        return os.path.exists(self.model_yolu)

    def yukle(self) -> None:
        self.boru_hatti = load(self.model_yolu)

    def egit(self, jsonl_yolu: str) -> Tuple[int, int]:
        veriler = _jsonl_oku(jsonl_yolu)
        X_tum = [_on_temizle(_kayit_metin_birlestir(k)) for k in veriler]
        y_tum = [1 if k.get("aday_mi") else 0 for k in veriler]
        if len(set(y_tum)) < 2:
            X_tr, y_tr = X_tum, y_tum
            X_va, y_va = X_tum, y_tum
        else:
            X_tr, X_va, y_tr, y_va = train_test_split(
                X_tum, y_tum, test_size=0.2, stratify=y_tum, random_state=42
            )
        boru = Pipeline(
            steps=[
                (
                    "tfidf",
                    TfidfVectorizer(
                        lowercase=True,
                        ngram_range=(1, 3),
                        max_features=50000,
                        stop_words=OZEL_DURAK_KELIMELERI,
                        token_pattern=r"[A-Za-z][A-Za-z\-]{1,}",
                        min_df=2,
                        max_df=0.9,
                        sublinear_tf=True,
                    ),
                ),
                ("clf", _kalibreli_lr()),
            ]
        )
        boru.fit(X_tr, y_tr)
        try:
            proba_va = boru.predict_proba(X_va)[:, 1]
            esik_oneri = _onerilen_esik_k1(y_va, proba_va)
        except Exception:
            esik_oneri = 0.60
        boru.fit(X_tum, y_tum)
        self.boru_hatti = boru
        os.makedirs(os.path.dirname(self.model_yolu), exist_ok=True)
        dump(self.boru_hatti, self.model_yolu)
        meta = {
            "onerilen_esik_k1": round(esik_oneri, 3),
            "hedef_precision": 0.90,
            "ngram_range": [1, 3],
            "min_df": 2,
            "max_df": 0.9,
            "sublinear_tf": True,
            "stopword_ozel": True,
            "n_toplam": int(len(y_tum)),
            "n_pozitif": int(sum(y_tum)),
            "n_negatif": int(len(y_tum) - sum(y_tum)),
        }
        with open(_META_YOLU, "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)
        return int(sum(y_tum)), int(len(y_tum) - sum(y_tum))

    def olasilik_tahmin(self, metinler: List[str]) -> List[float]:
        if self.boru_hatti is None:
            raise RuntimeError("Model yüklenmedi.")
        metinler_temiz = [_on_temizle(m) for m in metinler]
        proba = self.boru_hatti.predict_proba(metinler_temiz)[:, 1]
        return proba.tolist()
