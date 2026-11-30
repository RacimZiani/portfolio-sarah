"""
Analyse : liste les unités de dessin de chaque page et produit des planches
de contrôle numérotées (utile pour écrire la configuration des éléments).

Usage : python analyse_calques.py "<pdf source>" <dossier de travail>
"""
import json
import os
import sys

import pymupdf
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pdfcalques import bbox_alpha, charger_unites, pdf_de_rendu  # noqa: E402

SRC, WORK = sys.argv[1], sys.argv[2]
os.makedirs(WORK, exist_ok=True)

src, pages = charger_unites(SRC)
toutes = [u for p in pages.values() for u in p]
doc = pdf_de_rendu(src, [[u] for u in toutes])

infos = []
for u, lp in zip(toutes, doc):
    bb = bbox_alpha(lp)
    kinds = []
    if lp.get_image_info():
        kinds.append("image")
    txt = lp.get_text("text").strip().replace("\n", " ")
    if txt:
        kinds.append("texte")
    if lp.get_drawings():
        kinds.append("vecteur")
    infos.append({"page": u.page, "id": u.uid, "bbox": [round(v, 1) for v in bb] if bb else None,
                  "kind": "+".join(kinds) or "?", "text": txt[:70]})

with open(os.path.join(WORK, "unites.json"), "w") as f:
    json.dump(infos, f, ensure_ascii=False, indent=1)

pdf = pymupdf.open(SRC)
try:
    font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 14)
except Exception:
    font = ImageFont.load_default()
for pno, p in enumerate(pdf):
    pix = p.get_pixmap(alpha=False)
    base = Image.frombytes("RGB", (pix.w, pix.h), pix.samples).convert("RGBA")
    base = Image.blend(base, Image.new("RGBA", base.size, (0, 0, 0, 255)), 0.35)
    over = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    for m in infos:
        if m["page"] != pno + 1 or not m["bbox"] or m["id"] in ("0", "1"):
            continue
        x0, y0, x1, y1 = m["bbox"]
        col = {"image": (255, 80, 80), "texte": (80, 180, 255), "vecteur": (255, 210, 0)}.get(
            m["kind"].split("+")[0], (255, 0, 255))
        d.rectangle([x0, y0, x1, y1], outline=col + (255,), width=2)
        lab = m["id"]
        tx, ty = min(max(2, x0 + 3), 1400), min(max(2, y0 + 2), 790)
        d.rectangle([tx - 2, ty - 1, tx + 8 * len(lab) + 4, ty + 16], fill=(0, 0, 0, 220))
        d.text((tx, ty), lab, fill=col + (255,), font=font)
    Image.alpha_composite(base, over).convert("RGB").save(os.path.join(WORK, f"planche_p{pno+1:02d}.png"))

for m in infos:
    print(f"p{m['page']:>2} {m['id']:>6}  {m['kind']:<14} {m['bbox']}  {m['text']}")
