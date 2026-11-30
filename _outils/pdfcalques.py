"""
Outils communs : découpe un PDF Canva en « unités » de dessin indépendantes.

Chez Canva, chaque élément de la page est un bloc « q … Q » de profondeur 2,
et chaque zone de texte un sous-bloc de profondeur 3. On isole ces blocs pour
pouvoir les rendre séparément (fond transparent) puis les superposer en HTML
dans le même ordre : le résultat est identique au PDF, mais chaque élément
devient manipulable (survol, animation, lien…).
"""
import numpy as np
import pikepdf
import pymupdf
from PIL import Image

# Marges autour de la page pour garder ce qui déborde (ex. un vinyle coupé par
# le bord) : la page HTML recoupe ensuite à ses bords, comme le PDF.
MX, MY = 720.0, 405.0
PAGE_CLIP = [0, 0, 6000, 3375]
PAINT = {"f", "F", "f*", "S", "s", "B", "B*", "b", "b*", "Do", "sh", "BI",
         "Tj", "TJ", "'", '"', "BT"}


def _num(x):
    try:
        return float(x)
    except Exception:
        return None


def _strip(ops, unclip=False):
    """Retire le marquage de contenu (BMC/BDC/EMC, déséquilibré entre blocs chez
    Canva) et les découpes « page entière ». Avec unclip=True, retire aussi les
    découpes rectangulaires propres à l'élément (recadrage Canva)."""
    out, i = [], 0
    while i < len(ops):
        operands, op = ops[i]
        name = str(op)
        if name in ("BMC", "BDC", "EMC"):
            i += 1
            continue
        if name == "re" and i + 2 < len(ops):
            n1, n2 = str(ops[i + 1][1]), str(ops[i + 2][1])
            if n1 in ("W", "W*") and n2 == "n":
                if [_num(v) for v in operands] == PAGE_CLIP or unclip:
                    i += 3
                    continue
        out.append((operands, op))
        i += 1
    return out


def _split_depth(ops, target, start=0):
    """Découpe une liste d'opérateurs (commençant à la profondeur `start`)
    en : ops hors blocs, liste de blocs « q … Q » de profondeur `target`,
    et pour chaque bloc les ops hors blocs qui le précèdent."""
    depth = start
    outside, blocks, before, cur = [], [], [], None
    for operands, op in ops:
        name = str(op)
        if name == "q":
            depth += 1
            if depth == target:
                cur = [(operands, op)]
                before.append(list(outside))
                continue
        elif name == "Q":
            if depth == target and cur is not None:
                cur.append((operands, op))
                blocks.append(cur)
                cur = None
                depth -= 1
                continue
            depth -= 1
        if cur is not None:
            cur.append((operands, op))
        else:
            outside.append((operands, op))
    return outside, blocks, before


class Unite:
    def __init__(self, uid, page, group, sub, prefix, ops, mediabox):
        self.uid, self.page, self.group, self.sub = uid, page, group, sub
        self.prefix, self.ops, self.mediabox = prefix, ops, mediabox

    def contenu(self, unclip=False):
        body = _strip(self.ops, unclip=unclip)
        return self.prefix + body + [([], pikepdf.Operator("Q"))]


def charger_unites(pdf_path):
    """Renvoie (pdf pikepdf, {page: [Unite…]})."""
    src = pikepdf.open(pdf_path)
    pages = {}
    for pno, page in enumerate(src.pages):
        ops = pikepdf.parse_content_stream(page)
        # profondeur 1 : « q » global + matrice ; profondeur 2 : les éléments
        outside, groups, before = _split_depth(ops, 2, 0)
        prefix = [(o, p) for (o, p) in before[0] if str(p) in ("q", "cm")]
        mb = [float(v) for v in page.MediaBox]
        units = []
        for gi, g in enumerate(groups):
            inner = g[1:-1]
            g_out, subs, before = _split_depth(inner, 1, 0)
            painting_outside = any(str(p) in PAINT for (_, p) in g_out)
            if len(subs) <= 1 or painting_outside:
                units.append(Unite(f"{gi}", pno + 1, gi, None, prefix, g, mb))
                continue
            for k, sb in enumerate(subs):
                state = [(o, p) for (o, p) in before[k] if str(p) not in PAINT]
                ops_k = [g[0]] + state + sb + [g[-1]]
                units.append(Unite(f"{gi}.{k}", pno + 1, gi, k, prefix, ops_k, mb))
        pages[pno + 1] = units
    return src, pages


def pdf_de_rendu(src, liste, unclip_ids=()):
    """Construit un PDF (en mémoire) avec une page par liste d'unités à fusionner.
    `liste` : [[Unite, …], …]. Retourne un document PyMuPDF."""
    out = pikepdf.new()
    res_cache = {}
    for unites in liste:
        pno = unites[0].page
        if pno not in res_cache:
            res_cache[pno] = out.copy_foreign(src.make_indirect(src.pages[pno - 1].Resources))
        content = []
        for u in unites:
            content += u.contenu(unclip=(f"p{u.page}:{u.uid}" in unclip_ids))
        mb = unites[0].mediabox
        newpage = pikepdf.Dictionary(
            Type=pikepdf.Name.Page,
            MediaBox=[mb[0] - MX, mb[1] - MY, mb[2] + MX, mb[3] + MY],
            Resources=res_cache[pno],
            Contents=out.make_stream(pikepdf.unparse_content_stream(content)),
        )
        out.pages.append(pikepdf.Page(newpage))
    import io
    buf = io.BytesIO()
    out.save(buf)
    return pymupdf.open("pdf", buf.getvalue())


def bbox_alpha(lp, scale=0.5, seuil=8):
    """Boîte englobante (coordonnées design, origine = coin haut-gauche de la
    page d'origine) des pixels visibles d'une page de rendu."""
    pix = lp.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=True)
    img = Image.frombytes("RGBA", (pix.w, pix.h), pix.samples)
    bb = img.getchannel("A").point(lambda a: 255 if a > seuil else 0).getbbox()
    if bb is None:
        return None
    x0, y0, x1, y1 = [v / scale for v in bb]
    return [x0 - MX, y0 - MY, x1 - MX, y1 - MY]


def vers_pil(pix):
    """Pixmap MuPDF (alpha prémultiplié) → image PIL RGBA (alpha « droit »)."""
    a = np.frombuffer(pix.samples, np.uint8).reshape(pix.h, pix.w, 4).astype(np.float32)
    al = a[..., 3:4]
    rgb = np.where(al > 0, a[..., :3] * 255.0 / np.maximum(al, 1), 0)
    out = np.concatenate([np.clip(rgb + 0.5, 0, 255), al], axis=2).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def rendu(lp, bbox, scale):
    """Rend la zone `bbox` (coordonnées design) en RGBA à l'échelle `scale`."""
    x0, y0, x1, y1 = bbox
    clip = pymupdf.Rect(x0 + MX, y0 + MY, x1 + MX, y1 + MY)
    pix = lp.get_pixmap(matrix=pymupdf.Matrix(scale, scale), clip=clip, alpha=True)
    return vers_pil(pix)
