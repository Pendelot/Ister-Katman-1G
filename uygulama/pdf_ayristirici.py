from typing import List, Dict, Tuple
import io
import os
import re

from pdfminer.converter import TextConverter
from pdfminer.layout import LAParams
from pdfminer.pdfinterp import PDFPageInterpreter, PDFResourceManager
from pdfminer.pdfpage import PDFPage

_YASAKLI_BASLIK_ADLARI = [
    r"terms(?:,)?\s+definitions(?:\s+and\s+abbreviations)?",
    r"normative\s+references",
    r"introduction",
    r"objective",
]
_YASAKLI_BASLIK_RGX = re.compile(
    r"^\s*(?:\d+(?:\.\d+)*)?\s*(?:" + r"|".join(_YASAKLI_BASLIK_ADLARI) + r")\s*(?:\d+(?:\.\d+)*)?\s*$",
    re.I,
)

_NUMARALI_BASLIK = re.compile(r"^\s*\d+(?:\.\d+)*\s+[A-Z][A-Za-z]", re.I)
_CUMLE_SONU = re.compile(r"[.!?]\s*$")
_KELIME_RGX = re.compile(r"[A-Za-z][A-Za-z\-]+")
_BOLUM_NO_RGX = re.compile(r"^\s*(\d+(?:\.\d+)+)\b")
_MODAL_RGX = re.compile(r"\b(shall|must|should|may|can)\b", re.I)

_NOTE_BASLIK_TAM_SATIR = re.compile(r"^\s*notes?(?:\s+\d+)?(?:\s+to\s+entry)?\s*[:\-—–]?\s*$", re.I)
_NOTE_BASLIK_SATIR_BASI = re.compile(r"^\s*notes?(?:\s+\d+)?(?:\s+to\s+entry)?(?:\s*[:\-—–]\s*|\s+)", re.I)
_NOTE_CUMLER = re.compile(r"^\s*notes?\b", re.I)
_BASINDA_NOTE_ILK10 = re.compile(r"^[^A-Za-z]{0,10}notes?\b", re.I)

_EXAMPLE_BASLIK_TAM_SATIR = re.compile(r"^\s*examples?(?:\s+\d+)?\s*[:\-—–]?\s*$", re.I)
_EXAMPLE_BASLIK_SATIR_BASI = re.compile(r"^\s*examples?(?:\s+\d+)?(?:\s*[:\-—–]\s*|\s+)", re.I)
_EXAMPLE_CUMLER = re.compile(r"^\s*examples?\b", re.I)
_BASINDA_EXAMPLE_ILK10 = re.compile(r"^[^A-Za-z]{0,10}examples?\b", re.I)

_NUM_SATIR = re.compile(r"^\s*\d+(?:\.\d+)*\s*$")
_NUM_ONLY_SENT = re.compile(r"^\s*(?:\d+(?:\.\d+)*|[ivxlcdm]+)\s*$", re.I)

_THE_FOLLOWING = re.compile(r"\bthe\s+following\b", re.I)
_COLON = re.compile(r":")
_BULLET_BAS = re.compile(r"^\s*[a-h]\)\s")

_TOC_DOTLINE = re.compile(r"^[\sA-Za-z0-9,()/%&\-–—]+\.{4,}\s+\d+\s*$")
_TOC_DASHLINE = re.compile(r"^[\sA-Za-z0-9,()/%&]+[\-–—]{3,}\s+\d+\s*$")

_BOLUM_ETIKETLERI = {
    "objectives",
    "input documents",
    "output documents",
    "requirements",
    "example",
    "examples",
}
_REQ_LOOSE = re.compile(
    r"r[\s\-]*e[\s\-]*q[\s\-]*u[\s\-]*i[\s\-]*r[\s\-]*e[\s\-]*m[\s\-]*e[\s\-]*n[\s\-]*t[\s\-]*s?",
    re.I,
)


def _req_var_mi(s: str) -> bool:
    return bool(_REQ_LOOSE.search(s or ""))


def _satir_baslik_mi(s: str) -> bool:
    if not s:
        return False
    t = s.strip()
    if _TOC_DOTLINE.match(t) or _TOC_DASHLINE.match(t):
        return True
    if _YASAKLI_BASLIK_RGX.match(t):
        return True
    if _NOTE_CUMLER.match(t) or _EXAMPLE_CUMLER.match(t):
        return True
    if _NUM_SATIR.match(t):
        return True
    if _NUMARALI_BASLIK.match(t):
        first_tok = t.split()[0]
        dot_count = first_tok.count(".")
        if dot_count >= 2:
            return False
        if _MODAL_RGX.search(t) or _COLON.search(t) or _THE_FOLLOWING.search(t):
            return False
        if len(t) <= 80 and not _CUMLE_SONU.search(t):
            return True
        return False
    if len(t) <= 80 and not _CUMLE_SONU.search(t):
        kelimeler = _KELIME_RGX.findall(t)
        if kelimeler:
            buyuk_say = sum(1 for w in kelimeler if w[0].isupper())
            if buyuk_say / len(kelimeler) >= 0.8:
                return True
    return False


def _satir_bolum_basligi_mi(s: str) -> bool:
    if not s:
        return False
    t = s.strip()
    if _NOTE_CUMLER.match(t) or _EXAMPLE_CUMLER.match(t):
        return False
    if _CUMLE_SONU.search(t):
        return False
    if len(t) > 120:
        return False
    return bool(_BOLUM_NO_RGX.match(t))


def _cumle_gecerli_mi(c: str) -> bool:
    t = (c or "").strip()
    if not t:
        return False
    if _NUM_ONLY_SENT.match(t):
        return False
    if len(t) <= 3 and not any(ch.isalpha() for ch in t):
        return False
    if sum(ch.isalpha() for ch in t) < 4:
        return False
    if t.lower() in _BOLUM_ETIKETLERI:
        return False
    if _BASINDA_NOTE_ILK10.match(t) or _BASINDA_EXAMPLE_ILK10.match(t):
        return False
    if _NOTE_CUMLER.match(t) or _EXAMPLE_CUMLER.match(t):
        return False
    return True


def _sayfa_metinlerini_al(dosya_yolu: str) -> List[str]:
    sayfalar: List[str] = []
    rsrc = PDFResourceManager()
    laparams = LAParams(line_margin=0.2, char_margin=2.0, word_margin=0.1)
    with open(dosya_yolu, "rb") as f:
        for sayfa in PDFPage.get_pages(f):
            cikti = io.StringIO()
            cihaz = TextConverter(rsrc, cikti, laparams=laparams)
            yorumlayici = PDFPageInterpreter(rsrc, cihaz)
            yorumlayici.process_page(sayfa)
            cihaz.close()
            sayfa_metin = cikti.getvalue()
            cikti.close()
            sayfalar.append(sayfa_metin.replace("\r", ""))
    return sayfalar


def _cumlelere_bol_basit(ham_metin: str) -> List[str]:
    ABRV = re.compile(r"\b(?:vs|e\.g|i\.e|etc|dr|mr|mrs|ms|fig|eq|sec|no|ref|ch)\.", re.I)

    def _koru(m):
        return m.group(0).replace(".", "∯")

    metin = ABRV.sub(_koru, ham_metin)
    ptn = re.compile(r"(?<!\d)([.!?])\s+(?=[A-Z0-9(])")
    parcalar, bas = [], 0
    for es in ptn.finditer(metin):
        son = es.end(1)
        parcalar.append(metin[bas:son].strip())
        bas = es.end()
    parcalar.append(metin[bas:].strip())
    parcalar = [p.replace("∯", ".") for p in parcalar if p.strip()]

    p_num = re.compile(r"\d+(?:\.\d+){2,}\b")
    p_modal_near = _MODAL_RGX
    p_colon_near = _COLON
    p_bullet_near = _BULLET_BAS
    p_following_near = _THE_FOLLOWING
    ATIF_ONCESI = re.compile(
        r"(?:\bsee\b|\bwith\b|\bper\b|\baccording\s+to\b|\bin\s+accordance\s+with\b)\s*$",
        re.I,
    )

    ikincil: List[str] = []
    for p in parcalar:
        i = 0
        bas = 0
        uzun = len(p)
        while True:
            m = p_num.search(p, i)
            if not m:
                break
            onceki = p[max(0, m.start() - 30) : m.start()]
            if ATIF_ONCESI.search(onceki):
                i = m.end()
                continue
            win80 = p[m.end() : min(uzun, m.end() + 80)]
            win60 = p[m.end() : min(uzun, m.end() + 60)]
            win40 = p[m.end() : min(uzun, m.end() + 40)]
            tetik = p_modal_near.search(win80) or p_colon_near.search(win60) or p_bullet_near.search(win40) or p_following_near.search(win80)
            if not tetik:
                i = m.end()
                continue
            sol = p[bas:m.start()].strip()
            if sol:
                ikincil.append(sol)
            bas = m.start()
            i = m.end()
        son = p[bas:].strip()
        if son:
            ikincil.append(son)

    return [s for s in ikincil if s]


def _satir_araligi_bul(satirlar: List[str], cumle: str) -> Tuple[int, int]:
    tum = "\n".join(satirlar)
    bas = tum.find(cumle)
    if bas == -1:
        k = cumle[: min(50, len(cumle))]
        bas = tum.find(k)
        if bas == -1:
            return (1, max(1, len(satirlar)))
    birikimli, s = [], 0
    for sat in satirlar:
        birikimli.append(s)
        s += len(sat) + 1
    bit = bas + len(cumle)
    bas_satir, bit_satir = 1, len(satirlar)
    for i in range(len(birikimli)):
        if birikimli[i] <= bas < (birikimli[i + 1] if i + 1 < len(birikimli) else 10**12):
            bas_satir = i + 1
            break
    for j in range(len(birikimli)):
        if birikimli[j] <= bit <= (birikimli[j + 1] if j + 1 < len(birikimli) else 10**12):
            bit_satir = j + 1
            break
    return (bas_satir, max(bit_satir, bas_satir))


def _icerik_satirlarini_temizle(satirlar: List[str]) -> List[str]:
    if not satirlar:
        return satirlar
    is_toc = []
    for s in satirlar:
        t = (s or "").strip()
        is_toc.append(bool(_TOC_DOTLINE.match(t) or _TOC_DASHLINE.match(t)))
    if sum(is_toc) < 5:
        return satirlar
    temiz: List[str] = []
    skip_next_if_num = False
    for i, s in enumerate(satirlar):
        t = (s or "").strip()
        if is_toc[i]:
            skip_next_if_num = True
            continue
        if skip_next_if_num and _NUM_SATIR.match(t):
            skip_next_if_num = False
            continue
        skip_next_if_num = False
        temiz.append(s)
    return temiz


def _note_maskesi_durumlu(satirlar: List[str], in_note_bas: bool) -> Tuple[List[bool], bool]:
    mask = [False] * len(satirlar)
    in_note = bool(in_note_bas)
    for i, raw in enumerate(satirlar):
        t = (raw or "").strip()
        if (not in_note) and (
            _NOTE_BASLIK_TAM_SATIR.match(t)
            or _NOTE_BASLIK_SATIR_BASI.match(t)
            or _EXAMPLE_BASLIK_TAM_SATIR.match(t)
            or _EXAMPLE_BASLIK_SATIR_BASI.match(t)
        ):
            in_note = True
            mask[i] = True
            continue
        if in_note:
            if (not t) or _BOLUM_NO_RGX.match(t) or _BULLET_BAS.match(t) or _NOTE_BASLIK_TAM_SATIR.match(t) or _NOTE_BASLIK_SATIR_BASI.match(t) or _EXAMPLE_BASLIK_TAM_SATIR.match(t) or _EXAMPLE_BASLIK_SATIR_BASI.match(t):
                in_note = False
            else:
                mask[i] = True
                continue
    return mask, in_note


def _note_bloklarini_cikar_durumlu_indeksli(satirlar_ham: List[str], in_note_devam: bool) -> Tuple[List[str], bool, List[int]]:
    temiz: List[str] = []
    kept_raw_indices: List[int] = []
    in_note = bool(in_note_devam)
    for raw_ix, raw in enumerate(satirlar_ham):
        s = raw.rstrip("\n")
        t = s.strip()
        if (not in_note) and (
            _NOTE_BASLIK_TAM_SATIR.match(t)
            or _NOTE_BASLIK_SATIR_BASI.match(t)
            or _EXAMPLE_BASLIK_TAM_SATIR.match(t)
            or _EXAMPLE_BASLIK_SATIR_BASI.match(t)
        ):
            in_note = True
            continue
        if in_note:
            if (not t) or _BOLUM_NO_RGX.match(t) or _BULLET_BAS.match(t) or _NOTE_BASLIK_TAM_SATIR.match(t) or _NOTE_BASLIK_SATIR_BASI.match(t) or _EXAMPLE_BASLIK_TAM_SATIR.match(t) or _EXAMPLE_BASLIK_SATIR_BASI.match(t):
                in_note = False
            else:
                continue
        temiz.append(s)
        kept_raw_indices.append(raw_ix)
    return temiz, in_note, kept_raw_indices


class PdfAyristirici:
    def toc_gereksinim_bolumleri(self, dosya_yolu: str, max_sayfa: int | None = None) -> List[str]:
        sayfalar = _sayfa_metinlerini_al(dosya_yolu)
        sayfa_iter = sayfalar if max_sayfa is None else sayfalar[:max_sayfa]
        hedefler: List[str] = []
        in_note_devam = False
        for sayfa in sayfa_iter:
            ham_satirlar_raw = [s for s in sayfa.split("\n")]
            _note_maskesi_durumlu(ham_satirlar_raw, in_note_devam)
            satirlar, in_note_devam, _ = _note_bloklarini_cikar_durumlu_indeksli(ham_satirlar_raw, in_note_devam)
            satirlar = _icerik_satirlarini_temizle(satirlar)
            satirlar = [s for s in satirlar if s.strip()]
            i = 0
            while i < len(satirlar):
                s = satirlar[i].strip()
                m_num = _BOLUM_NO_RGX.match(s)
                if m_num and _req_var_mi(s):
                    no = m_num.group(1)
                    if no not in hedefler:
                        hedefler.append(no)
                    i += 1
                    continue
                if m_num and (not _req_var_mi(s)):
                    no = m_num.group(1)
                    j_son = min(i + 3, len(satirlar))
                    alt_blok = [satirlar[j].strip() for j in range(i + 1, j_son)]
                    if any(_req_var_mi(x) for x in alt_blok):
                        if no not in hedefler:
                            hedefler.append(no)
                        i += 1
                        continue
                i += 1
        return hedefler

    def cumlelere_bol(self, dosya_yolu: str) -> List[Dict]:
        sayfalar = _sayfa_metinlerini_al(dosya_yolu)
        kayitlar: List[Dict] = []
        onceki_sayfa_son_bolum = ""
        in_note_devam = False

        for s_no, sayfa_metin in enumerate(sayfalar, start=1):
            ham_satirlar_raw = sayfa_metin.split("\n")

            # NOTE/EXAMPLE maskeleme (raw düzeyde)
            note_mask_raw, in_note_devam = _note_maskesi_durumlu(ham_satirlar_raw, in_note_devam)
            ham_satirlar, _in_note_tmp, kept_raw_ix = _note_bloklarini_cikar_durumlu_indeksli(ham_satirlar_raw, False)

            # İçerik temizliği
            ham_satirlar = _icerik_satirlarini_temizle(ham_satirlar)
            ham_satirlar = [x for x in ham_satirlar if x.strip()]

            # Bölüm başlıklarını topla (ham indekslerle)
            header_listesi: List[Tuple[int, str]] = []
            for i, sat in enumerate(ham_satirlar):
                if _satir_bolum_basligi_mi(sat):
                    m = _BOLUM_NO_RGX.match(sat)
                    if m:
                        header_listesi.append((i, m.group(1)))

            # Başlık olmayan satırları filtrele; ham->filtreli eşlemesi tut
            filtreli_satirlar, filtreli2ham = [], []
            for i, sat in enumerate(ham_satirlar):
                if not _satir_baslik_mi(sat):
                    filtreli_satirlar.append(sat)
                    filtreli2ham.append(i)

            sayfa_temiz = "\n".join(filtreli_satirlar)

            # --- DEĞİŞİKLİK: Önce tüm cümleleri çıkar, komşuları buradan al ---
            tum_cumleler = _cumlelere_bol_basit(sayfa_temiz)
            gecerli_ixler = [ix for ix, c in enumerate(tum_cumleler) if _cumle_gecerli_mi(c)]

            sayfa_son_bolum = onceki_sayfa_son_bolum
            for ix in gecerli_ixler:
                cumle = tum_cumleler[ix]
                onceki = tum_cumleler[ix - 1] if ix - 1 >= 0 else ""
                sonraki = tum_cumleler[ix + 1] if ix + 1 < len(tum_cumleler) else ""

                # Satır aralığı: filtreli satırlar üzerinden
                bas, bit = _satir_araligi_bul(filtreli_satirlar, cumle)

                # Ham indekslere projeksiyon
                ham_ix_bas = filtreli2ham[bas - 1] if 1 <= bas <= len(filtreli2ham) else 0
                ham_ix_bit = filtreli2ham[bit - 1] if 1 <= bit <= len(filtreli2ham) else ham_ix_bas
                try:
                    raw_ix_bas = kept_raw_ix[ham_ix_bas]
                except Exception:
                    raw_ix_bas = 0
                try:
                    raw_ix_bit = kept_raw_ix[ham_ix_bit]
                except Exception:
                    raw_ix_bit = raw_ix_bas

                # Cümle NOTE/EXAMPLE kapsıyorsa atla (raw maske ile kontrol)
                if any(note_mask_raw[j] for j in range(max(0, raw_ix_bas), min(len(note_mask_raw), raw_ix_bit + 1))):
                    continue

                # Bölüm tespiti (ham indeksle en yakın önceki başlığa bak)
                bolum = onceki_sayfa_son_bolum
                for (h_ix, h_no) in header_listesi:
                    if h_ix <= ham_ix_bas:
                        bolum = h_no
                    else:
                        break
                sayfa_son_bolum = bolum or sayfa_son_bolum

                kayitlar.append({
                    "kaynak_dosya": os.path.basename(dosya_yolu),
                    "sayfa": s_no,
                    "satir_araligi": [bas, bit],
                    "cumle": cumle,
                    "baglam": [onceki, sonraki],
                    "bolum": bolum or "",
                })

            onceki_sayfa_son_bolum = sayfa_son_bolum

        return kayitlar

