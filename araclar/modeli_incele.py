import argparse
import csv
import os

import numpy as np
from joblib import load

MODEL_YOLU = os.path.join("modeller", "kucuk_siniflandirici", "model.joblib")
RAPOR_YOLU = os.path.join("ciktilar", "raporlar", "model_ozet.csv")


def modeli_yukle():
    if not os.path.exists(MODEL_YOLU):
        raise FileNotFoundError(f"Model bulunamadı: {MODEL_YOLU}\nÖnce uygulamada bir PDF tarat.")
    boru = load(MODEL_YOLU)
    tfidf = boru.named_steps["tfidf"]
    siniflayici = boru.named_steps.get("lr") or boru.named_steps.get("clf")
    if siniflayici is None:
        raise KeyError("Ne 'lr' ne de 'clf' adında bir adım bulunamadı.")
    ozellikler = tfidf.get_feature_names_out()
    if hasattr(siniflayici, "coef_"):
        agirliklar = siniflayici.coef_[0]
        return ozellikler, agirliklar
    agirlik_list = []
    if hasattr(siniflayici, "calibrated_classifiers_"):
        for cc in siniflayici.calibrated_classifiers_:
            base = getattr(cc, "base_estimator", None) or getattr(cc, "estimator", None)
            if base is not None and hasattr(base, "coef_"):
                agirlik_list.append(base.coef_[0])
    if agirlik_list:
        agirliklar = np.mean(np.vstack(agirlik_list), axis=0)
        return ozellikler, agirliklar
    raise RuntimeError("Sınıflandırıcının katsayılarına erişilemedi (desteklenmeyen tür).")


def en_iyi_kotuler(ozellikler, agirliklar, k=20):
    sirali_ind = np.argsort(agirliklar)
    ind_neg = sirali_ind[:k]
    ind_poz = sirali_ind[-k:][::-1]
    pozitif = [(ozellikler[i], float(agirliklar[i])) for i in ind_poz]
    negatif = [(ozellikler[i], float(agirliklar[i])) for i in ind_neg]
    return pozitif, negatif


def kelime_sor(ozellikler, agirliklar, terimler):
    indeks = {t: i for i, t in enumerate(ozellikler)}
    sonuc = {}
    for t in terimler:
        i = indeks.get(t.lower())
        sonuc[t] = float(agirliklar[i]) if i is not None else None
    return sonuc


def csv_kaydet(ozellikler, agirliklar):
    os.makedirs(os.path.dirname(RAPOR_YOLU), exist_ok=True)
    satirlar = sorted(zip(ozellikler, agirliklar), key=lambda x: x[1], reverse=True)
    with open(RAPOR_YOLU, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["ozellik", "agirlik"])
        for oz, ag in satirlar:
            w.writerow([oz, float(ag)])
    return RAPOR_YOLU


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--kelime", nargs="*", default=[])
    p.add_argument("--en-iyi", type=int, default=20)
    p.add_argument("--csv", action="store_true")
    args = p.parse_args()

    ozellikler, agirliklar = modeli_yukle()
    poz, neg = en_iyi_kotuler(ozellikler, agirliklar, k=args.en_iyi)

    print("\n>>> En POZİTİF özellikler:")
    for oz, ag in poz:
        print(f"{oz:<28} {ag: .4f}")

    print("\n>>> En NEGATİF özellikler:")
    for oz, ag in neg:
        print(f"{oz:<28} {ag: .4f}")

    if args.kelime:
        print("\n>>> Sorgulanan terimler:")
        sonuc = kelime_sor(ozellikler, agirliklar, args.kelime)
        for t, ag in sonuc.items():
            print(f"{t} → {ag if ag is not None else 'modelde yok'}")

    if args.csv:
        yol = csv_kaydet(ozellikler, agirliklar)
        print(f"\nCSV kaydedildi: {yol}")


if __name__ == "__main__":
    main()
