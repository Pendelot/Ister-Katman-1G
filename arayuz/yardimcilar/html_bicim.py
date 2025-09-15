import html
import re
from typing import Any, Dict


def vurgula_normatif(metin: str, normatif: str) -> str:
    if not normatif:
        return html.escape(metin)
    try:
        pat = re.compile(re.escape(normatif), re.I)
        return pat.sub(
            lambda m: f'<span style="background:#ffd54d; color:#1a1a1a; padding:0 3px; border-radius:4px;">{html.escape(m.group(0))}</span>',
            html.escape(metin),
        )
    except re.error:
        return html.escape(metin)


def _rozet(baslik: str) -> str:
    return (
        '<span style="display:inline-block;background:#3b4250;color:#f4f7fb;'
        'border:1px solid #525c6d;border-radius:10px;padding:2px 8px;'
        'margin-right:6px;font-weight:600;">'
        f'{html.escape(baslik)}:</span>'
    )


def baglam_html(k: Dict[str, Any]) -> str:
    cumle = k.get("cumle", "") or ""
    normatif = k.get("normatif_kelime", "") or ""
    baglam = k.get("baglam") or ["", ""]
    onceki = baglam[0] if isinstance(baglam, list) and len(baglam) > 0 else ""
    sonraki = baglam[1] if isinstance(baglam, list) and len(baglam) > 1 else ""

    h_cumle = vurgula_normatif(cumle, normatif)
    h_onceki = html.escape(onceki)
    h_sonraki = html.escape(sonraki)

    parcalar = ['<div style="display:flex;flex-direction:column;gap:10px;font-size:14px;line-height:1.45;">']
    if onceki:
        parcalar.append(f'<div>{_rozet("Önceki")} <span>{h_onceki}</span></div>')
    parcalar.append(f'<div>{_rozet("Cümle")} <span>{h_cumle}</span></div>')
    if sonraki:
        parcalar.append(f'<div>{_rozet("Sonraki")} <span>{h_sonraki}</span></div>')
    parcalar.append("</div>")
    return "\n".join(parcalar)
