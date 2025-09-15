from typing import Callable, Dict, List, Tuple
import json
import os
import re

from .pdf_ayristirici import PdfAyristirici
from .aday_suzgeci import adaylari_isaretle
from .siniflandirici import GereksinimSiniflandirici, _kayit_metin_birlestir

try:
    from .ayarlar import ESIK_K1 as _ESIK_K1
except Exception:
    _ESIK_K1 = 0.60

try:
    from .ayarlar import JSON_CIKTI_KLASORU as _JSON_CIKTI_KLASORU
except Exception:
    _JSON_CIKTI_KLASORU = os.path.join("ciktilar", "json")

try:
    from .ayarlar import ESIK_K1_OTOMATIK as _ESIK_K1_OTOMATIK
except Exception:
    _ESIK_K1_OTOMATIK = True

try:
    from .ayarlar import TOC_BILDIRIMI_ACIK
except Exception:
    TOC_BILDIRIMI_ACIK = False

_META_YOLU = os.path.join("modeller", "kucuk_siniflandirici", "meta.json")


def _meta_esik_oku(varsayılan: float) -> float:
    if not _ESIK_K1_OTOMATIK:
        return varsayılan
    try:
        with open(_META_YOLU, "r", encoding="utf-8") as f:
            j = json.load(f)
            deger = float(j.get("onerilen_esik_k1", varsayılan))
            if 0.0 <= deger <= 1.0:
                return deger
    except Exception:
        pass
    return varsayılan


_NOTE_BAS = re.compile(r"^\s*notes?\b", re.I)
_EXAMPLE_BAS = re.compile(r"^\s*examples?\b", re.I)
_BULLET_BAS = re.compile(r"^[\s\u00A0]*(?:[a-z]\)|\([a-z]\)|-|•)\s+", re.I)
_MODAL_RGX = re.compile(r"\b(shall|must|should|may|can)\b", re.I)
_SERI_NO_BASI = re.compile(r"^\s*(\d+(?:\.\d+){2,})(?:\s+|\.)")
_SERI_BASI_GENIS = re.compile(r"^\s*\d+(?:\.\d+){2,}\b")
_THE_FOLLOWING = re.compile(r"\bthe\s+following\b", re.I)


class BoruHatti:
    def __init__(self) -> None:
        self.ayristirici = PdfAyristirici()

    def _jsonl_yaz(self, yol: str, kayitlar: List[Dict]) -> None:
        os.makedirs(os.path.dirname(yol), exist_ok=True)
        with open(yol, "w", encoding="utf-8") as f:
            for k in kayitlar:
                f.write(json.dumps(k, ensure_ascii=False) + "\n")

    def _json_yolu(self, taban: str, skorlu: bool) -> str:
        ad = f"{taban}_cumleler_skorlu.jsonl" if skorlu else f"{taban}_cumleler.jsonl"
        return os.path.join(_JSON_CIKTI_KLASORU, ad)

    def _seri_tutarliligi_uygula(self, kayitlar: List[Dict]) -> int:
        gruplar: Dict[str, List[int]] = {}
        sira_no: Dict[int, Tuple[str, int]] = {}
        for ix, k in enumerate(kayitlar):
            cumle = (k.get("cumle") or "").strip()
            m = _SERI_NO_BASI.match(cumle)
            if not m:
                continue
            no = m.group(1)
            parc = no.split(".")
            if len(parc) < 3:
                continue
            ebeveyn = ".".join(parc[:-1])
            try:
                son = int(parc[-1])
            except Exception:
                son = -1
            gruplar.setdefault(ebeveyn, []).append(ix)
            sira_no[ix] = (ebeveyn, son)
        if not gruplar:
            return 0
        for ebeveyn, idxs in gruplar.items():
            idxs.sort(key=lambda i: sira_no[i][1])
        ek = 0
        for _, idxs in gruplar.items():
            if not idxs:
                continue
            secili_mask = [bool(kayitlar[i].get("k1_secilen")) for i in idxs]
            oran = (sum(secili_mask) / len(secili_mask)) if idxs else 0.0
            for j, i in enumerate(idxs):
                k = kayitlar[i]
                if k.get("k1_secilen"):
                    continue
                cumle = (k.get("cumle") or "")
                if not _MODAL_RGX.search(cumle):
                    continue
                komsu_secili = (j > 0 and secili_mask[j - 1]) or (j + 1 < len(idxs) and secili_mask[j + 1])
                if komsu_secili or oran >= 0.5:
                    k["k1_secilen"] = True
                    if k.get("aday_mi"):
                        k["k1_secilen_ve_aday"] = True
                    k["seri_tutarliligi"] = True
                    secili_mask[j] = True
                    ek += 1
        return ek

    def tara_pdf(self, pdf_yolu: str, ilerleme_yaz: Callable[[str], None]) -> Tuple[str, Dict]:
        def _ornek_blok_mu(ix: int) -> bool:
            for j in (ix - 1, ix - 2):
                if j >= 0:
                    tj = (cumle_kayitlari[j].get("cumle") or "").strip()
                    if _EXAMPLE_BAS.match(tj):
                        return True
            return False

        ilerleme_yaz("PDF ayrıştırma başlıyor...")
        hedef_bolumler = self.ayristirici.toc_gereksinim_bolumleri(pdf_yolu)
        if TOC_BILDIRIMI_ACIK:
            if hedef_bolumler:
                ilerleme_yaz(f"İçindekiler: Requirements bölümleri → {', '.join(hedef_bolumler)}")
            else:
                ilerleme_yaz("Uyarı: TOC içinde 'Requirements' bulunamadı (yedek kurallar devrede).")

        cumle_kayitlari = self.ayristirici.cumlelere_bol(pdf_yolu)
        ilerleme_yaz(f"Ayrıştırılan cümle: {len(cumle_kayitlari)}")

        adaylari_isaretle(cumle_kayitlari)
        aday_sayisi = sum(1 for k in cumle_kayitlari if k.get("aday_mi"))
        ilerleme_yaz(f"Aday işaretlenen: {aday_sayisi}")

        taban = os.path.splitext(os.path.basename(pdf_yolu))[0]
        jsonl_ham = self._json_yolu(taban, skorlu=False)
        self._jsonl_yaz(jsonl_ham, cumle_kayitlari)
        ilerleme_yaz(f"JSONL yazıldı: {jsonl_ham}")

        ilerleme_yaz("Katman-1 yükleniyor/eğitiliyor...")
        k1 = GereksinimSiniflandirici()
        if k1.yuklu_mu():
            k1.yukle()
            ilerleme_yaz("Mevcut model yüklendi.")
        else:
            p, n = k1.egit(jsonl_ham)
            ilerleme_yaz(f"Model eğitildi. Pozitif:{p} Negatif:{n}")

        _esik = _meta_esik_oku(_ESIK_K1)
        if cumle_kayitlari:
            tum_metinler = [_kayit_metin_birlestir(k) for k in cumle_kayitlari]
            olasiliklar = k1.olasilik_tahmin(tum_metinler)
            for ix, p in enumerate(olasiliklar):
                p = float(round(p, 4))
                k = cumle_kayitlari[ix]
                k["k1_olasilik"] = p
                k["k1_secilen"] = bool(p >= _esik)
                k["k1_secilen_ve_aday"] = bool(k.get("aday_mi") and p >= _esik)
                t = (k.get("cumle") or "").strip()
                if _NOTE_BAS.match(t) or _EXAMPLE_BAS.match(t):
                    k["k1_secilen"] = False
                    k["k1_secilen_ve_aday"] = False
                    k["etiket_dislanmis"] = True

        if hedef_bolumler:
            hedef_cumle_kaliplar = [re.compile(rf"^\s*{re.escape(h)}(?:\.|$|[^0-9])") for h in hedef_bolumler]
            hedef_bolum_prefix = [re.compile(rf"^{re.escape(h)}(?:\.|$)") for h in hedef_bolumler]
            secilen_artis, secim_sayac = 0, {h: 0 for h in hedef_bolumler}
            for ix, k in enumerate(cumle_kayitlari):
                cumle = (k.get("cumle") or "").strip()
                if not cumle or _NOTE_BAS.match(cumle) or _EXAMPLE_BAS.match(cumle):
                    continue
                onceki_secim = bool(k.get("k1_secilen"))
                sec = False
                eslesen_hedef = None
                for i, rgx in enumerate(hedef_cumle_kaliplar):
                    if rgx.match(cumle):
                        sec = True
                        eslesen_hedef = hedef_bolumler[i]
                        break
                if (not sec) and _BULLET_BAS.match(cumle) and (not _ornek_blok_mu(ix)):
                    bolum = (k.get("bolum") or "")
                    for i, rgx_pref in enumerate(hedef_bolum_prefix):
                        if rgx_pref.match(bolum):
                            sec = True
                            eslesen_hedef = hedef_bolumler[i]
                            break
                if not sec:
                    bolum = (k.get("bolum") or "")
                    if bolum and _MODAL_RGX.search(cumle):
                        for i, rgx_pref in enumerate(hedef_bolum_prefix):
                            if rgx_pref.match(bolum):
                                sec = True
                                eslesen_hedef = hedef_bolumler[i]
                                break
                if not sec:
                    continue
                k["k1_secilen"] = True
                k["hedef_bolum_secimi"] = True
                if k.get("aday_mi"):
                    k["k1_secilen_ve_aday"] = True
                if not onceki_secim:
                    secilen_artis += 1
                    if eslesen_hedef in secim_sayac:
                        secim_sayac[eslesen_hedef] += 1
            if secilen_artis:
                top = ", ".join(
                    [f"{b}:{s}" for b, s in sorted(secim_sayac.items(), key=lambda x: x[1], reverse=True) if s > 0][:5]
                )
                ilerleme_yaz(f"Requirements altında eşik dışı ek seçim: +{secilen_artis}" + (f" • {top}" if top else ""))

        ek_numara_basi = 0
        for k in cumle_kayitlari:
            if k.get("k1_secilen"):
                continue
            t = (k.get("cumle") or "").strip()
            if _EXAMPLE_BAS.match(t):
                continue
            if _SERI_BASI_GENIS.match(t) and _MODAL_RGX.search(t):
                k["k1_secilen"] = True
                k["numara_basi_kural"] = True
                if k.get("aday_mi"):
                    k["k1_secilen_ve_aday"] = True
                ek_numara_basi += 1
        if ek_numara_basi:
            ilerleme_yaz(f"Numara-başı kuralıyla ek seçilen: +{ek_numara_basi}")

        ek_preamble = 0
        N = len(cumle_kayitlari)
        for ix, k in enumerate(cumle_kayitlari):
            if k.get("k1_secilen"):
                continue
            t = (k.get("cumle") or "").strip()
            if not t or _NOTE_BAS.match(t) or _EXAMPLE_BAS.match(t):
                continue
            if _SERI_BASI_GENIS.match(t) and (_THE_FOLLOWING.search(t) or t.endswith(":")):
                sonraki_madde_var = False
                for j in range(ix + 1, min(ix + 4, N)):
                    cj = (cumle_kayitlari[j].get("cumle") or "").strip()
                    if _BULLET_BAS.match(cj) and (not _ornek_blok_mu(j)):
                        sonraki_madde_var = True
                        break
                if not sonraki_madde_var:
                    continue
                k["k1_secilen"] = True
                k["numara_basi_giris"] = True
                if k.get("aday_mi"):
                    k["k1_secilen_ve_aday"] = True
                ek_preamble += 1
        if ek_preamble:
            ilerleme_yaz(f"Preamble kuralıyla ek seçilen: +{ek_preamble}")

        ek_seri = self._seri_tutarliligi_uygula(cumle_kayitlari)
        if ek_seri:
            ilerleme_yaz(f"Seri tutarlılığı ile ek seçilen: +{ek_seri}")

        jsonl_skor = self._json_yolu(taban, skorlu=True)
        self._jsonl_yaz(jsonl_skor, cumle_kayitlari)
        try:
            ilerleme_yaz(f"Skorlu JSONL: {jsonl_skor} (eşik={_esik:.3f})")
        except Exception:
            ilerleme_yaz(f"Skorlu JSONL: {jsonl_skor}")

        sayaclar = {
            "cumle": len(cumle_kayitlari),
            "aday": aday_sayisi,
            "secilen_k1": sum(1 for k in cumle_kayitlari if k.get("k1_secilen")),
            "secilen_k1_ve_aday": sum(1 for k in cumle_kayitlari if k.get("k1_secilen_ve_aday")),
        }
        return jsonl_skor, sayaclar
