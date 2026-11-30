"""
Étape 2 : génère le site web (index.html + images) à partir du PDF.

Usage (depuis la racine du projet) :
  python _outils/construire_site.py                    # valeurs par défaut ci-dessous
  python _outils/construire_site.py "<pdf>" "<mp3>" <dossier site> [dossier contrôle]

Par défaut : pdf = « portfolio sarah 2026.pdf », mp3 = l'audio déjà présent dans
site/assets/audio/, site = site/, pas de dossier de contrôle.

Le dossier « site » doit déjà contenir assets/style.css, assets/app.js et
assets/polices/ (écrits à la main). Ce script (re)génère :
  site/index.html, site/assets/p01…p11/, site/assets/zoom/, site/assets/audio/,
  site/assets/og.jpg, site/assets/favicon.png, site/<pdf>
et, dans le dossier de contrôle, des images de comparaison avec le PDF.
"""
import base64
import html
import math
import os
import re
import shutil
import subprocess
import sys

import cv2
import numpy as np
import pymupdf
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config_pages import FOND_PAGE, LIENS, PAGES  # noqa: E402
from pdfcalques import MX, MY, bbox_alpha, charger_unites, pdf_de_rendu, rendu, vers_pil  # noqa: E402

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARGS = sys.argv[1:] + [None] * 4
SRC = ARGS[0] or os.path.join(RACINE, "portfolio sarah 2026.pdf")
SITE = ARGS[2] or os.path.join(RACINE, "site")
MP3 = ARGS[1] or os.path.join(SITE, "assets", "audio", "extraits-radio-sarah-camara.mp3")
CTRL = ARGS[3]
W, H = 1440, 810
A = os.path.join(SITE, "assets")
FOND_RGB = tuple(int(FOND_PAGE[i:i + 2], 16) for i in (1, 3, 5))
PDF_PUBLIC = "portfolio-sarah-camara-2026.pdf"
MP3_PUBLIC = "assets/audio/extraits-radio-sarah-camara.mp3"


def pct(v, total):
    return f"{v / total * 100:.4f}".rstrip("0").rstrip(".") + "%"


def esc(s):
    return html.escape(s, quote=True)


# ---------------------------------------------------------------------------
# 1. Unités du PDF et sous-calques de chaque élément
# ---------------------------------------------------------------------------
src, pages_unites = charger_unites(SRC)
pdf = pymupdf.open(SRC)

# format de chaque unité : « svg » (texte / vecteur) ou « webp » (contient une image)
toutes = [u for p in pages_unites.values() for u in p]
doc_u = pdf_de_rendu(src, [[u] for u in toutes])
fmt_unite = {}
for u, lp in zip(toutes, doc_u):
    fmt_unite[(u.page, u.uid)] = "webp" if lp.get_image_info() else "svg"

souscalques = []      # liste globale (ordre de rendu)
for pno, conf in PAGES.items():
    par_id = {u.uid: u for u in pages_unites[pno]}
    for el in conf["elements"]:
        el["_page"] = pno
        couches = el.get("couches") or [{"u": el["u"]}]
        el["_sc"] = []
        for c in couches:
            us = sorted((par_id[x] for x in c["u"]), key=lambda u: (u.group, u.sub or 0))
            if el.get("couches") is None:
                # découpe automatique par format : le texte reste vectoriel (net)
                runs = []
                for u in us:
                    f = fmt_unite[(pno, u.uid)]
                    if runs and runs[-1]["fmt"] == f:
                        runs[-1]["u"].append(u)
                    else:
                        runs.append({"u": [u], "fmt": f})
            else:
                f = "webp" if any(fmt_unite[(pno, u.uid)] == "webp" for u in us) else "svg"
                runs = [{"u": us, "fmt": f}]
            for r in runs:
                r.update(cls=c.get("cls"), d=c.get("d"), el=el,
                         z=min((u.group, u.sub or 0) for u in r["u"]))
                el["_sc"].append(r)
                souscalques.append(r)
        el["_z"] = min(sc["z"] for sc in el["_sc"])

unclip_ids = set()
for pno, conf in PAGES.items():
    for el in conf["elements"]:
        if el.get("unclip"):
            for sc in el["_sc"]:
                for u in sc["u"]:
                    unclip_ids.add(f"p{pno}:{u.uid}")

print(f"{len(souscalques)} sous-calques à rendre…")
doc = pdf_de_rendu(src, [sc["u"] for sc in souscalques], unclip_ids=unclip_ids)


def bbox_exacte(lp):
    gros = bbox_alpha(lp, 0.5, seuil=0)
    if gros is None:
        return None, None
    clip = [math.floor(gros[0]) - 4, math.floor(gros[1]) - 4, math.ceil(gros[2]) + 4, math.ceil(gros[3]) + 4]
    im = rendu(lp, clip, 2)
    bb = im.getchannel("A").getbbox()
    if bb is None:
        return None, None
    b = [clip[0] + bb[0] / 2, clip[1] + bb[1] / 2, clip[0] + bb[2] / 2, clip[1] + bb[3] / 2]
    b = [math.floor(b[0]), math.floor(b[1]), math.ceil(b[2]), math.ceil(b[3])]
    ox, oy = (b[0] - clip[0]) * 2, (b[1] - clip[1]) * 2
    im2 = im.crop((ox, oy, ox + (b[2] - b[0]) * 2, oy + (b[3] - b[1]) * 2))
    return b, im2


def svg_recadre(lp, b):
    svg = lp.get_svg_image(matrix=pymupdf.Identity, text_as_path=True)
    w, h = b[2] - b[0], b[3] - b[1]
    vb = f'{b[0] + MX:g} {b[1] + MY:g} {w:g} {h:g}'
    svg = re.sub(r'<svg ([^>]*?)width="[^"]*" height="[^"]*" viewBox="[^"]*"',
                 lambda m: f'<svg {m.group(1)}width="{w}" height="{h}" viewBox="{vb}"', svg, count=1)
    svg = svg.replace(' xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape"', "")
    svg = re.sub(r' data-text="[^"]*"', "", svg)
    # arrondi des nombres (taille ÷ 2, sans perte visible)
    svg = re.sub(r"-?\d+\.\d{4,}", lambda m: f"{float(m.group(0)):.4f}".rstrip("0").rstrip("."), svg)
    svg = re.sub(r">\s+<", "><", svg)
    return svg


for i, sc in enumerate(souscalques):
    lp = doc[i]
    b, im2 = bbox_exacte(lp)
    if b is None:
        sc["vide"] = True
        continue
    sc["bbox"] = b
    sc["ras2"] = im2
    sc["ras1"] = rendu(lp, b, 1)
    if sc["fmt"] == "svg":
        sc["svg"] = svg_recadre(lp, b)
    infos = lp.get_image_info()
    if infos:
        t = infos[0]["transform"]
        sc["angle"] = math.degrees(math.atan2(t[1], t[0]))
    sc["lp_index"] = i

for pno, conf in PAGES.items():
    for el in conf["elements"]:
        el["_sc"] = [sc for sc in el["_sc"] if not sc.get("vide")]
        bbs = [sc["bbox"] for sc in el["_sc"]]
        el["_bbox"] = [min(b[0] for b in bbs), min(b[1] for b in bbs), max(b[2] for b in bbs), max(b[3] for b in bbs)]
        angs = [sc["angle"] for sc in el["_sc"] if "angle" in sc]
        el["_angle"] = angs[0] if angs else 0.0


# ---------------------------------------------------------------------------
# 2. Traitements spéciaux de la page 10 (lecteur audio)
# ---------------------------------------------------------------------------
def el_par_id(pno, eid):
    return next(e for e in PAGES[pno]["elements"] if e["id"] == eid)


def special_cd(el):
    """Sépare le boîtier et le disque ; reconstruit la moitié cachée du disque
    par symétrie pour pouvoir le faire tourner pendant la lecture."""
    sc = el["_sc"][0]
    b, im = sc["bbox"], np.array(sc["ras2"])
    alpha = im[:, :, 3]
    bord = 824.5                                   # bord droit du boîtier (mesuré)
    xb = int(round((bord - b[0]) * 2))
    # cercle ajusté (moindres carrés) sur le contour extérieur visible du disque
    pts = []
    for xd in np.arange(845, b[2] - 4, 1.0):
        col = np.nonzero(alpha[:, int((xd - b[0]) * 2)] > 128)[0]
        if len(col):
            pts += [(xd, b[1] + col.min() / 2), (xd, b[1] + (col.max() + 1) / 2)]
    P = np.array(pts)
    M = np.c_[2 * P[:, 0], 2 * P[:, 1], np.ones(len(P))]
    sol = np.linalg.lstsq(M, P[:, 0] ** 2 + P[:, 1] ** 2, rcond=None)[0]
    cx, cy = sol[0], sol[1]
    r = math.sqrt(sol[2] + cx ** 2 + cy ** 2)
    # disque complet (2x), centré
    n = int(math.ceil(r * 2)) * 2 + 4
    disque = np.zeros((n, n, 4), np.uint8)
    x0d, y0d = cx - n / 4, cy - n / 4               # coin haut-gauche (design)
    yy, xx = np.mgrid[0:n, 0:n]
    X = x0d + (xx + 0.5) / 2
    Y = y0d + (yy + 0.5) / 2
    # les ~2 px collés au boîtier portent l'ombre de son arête : on ne prend que
    # des pixels « propres » (x ≥ propre) et on reflète la fine bande restante
    propre = max(bord + 3.0, cx + 1.5)
    Xm = np.where(X >= cx, X, 2 * cx - X)            # miroir pour la moitié cachée
    Xs = np.where(Xm >= propre, Xm, 2 * propre - Xm)
    px = np.floor((Xs - b[0]) * 2).astype(int)
    py = np.floor((Y - b[1]) * 2).astype(int)
    ok = (px >= 0) & (px < im.shape[1]) & (py >= 0) & (py < im.shape[0]) & (px >= xb)
    disque[ok] = im[py[ok], px[ok]]
    boitier = im.copy()
    boitier[:, xb:, :] = 0
    el["_cd"] = dict(cx=cx, cy=cy, r=r, bord=bord, x0=x0d, y0=y0d, taille=n / 2)
    el["_cd_img"] = (Image.fromarray(boitier), Image.fromarray(disque))
    print(f"  CD : centre ({cx:.1f}, {cy:.1f}) rayon {r:.1f}")


def special_onde(el):
    """Repère chaque barre de l'onde sonore (elles deviendront des éléments HTML
    animés au rythme de l'audio)."""
    sc = el["_sc"][0]
    lp = doc[sc["lp_index"]]
    b = sc["bbox"]
    im = np.array(rendu(lp, b, 4))
    a = (im[:, :, 3] > 127).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(a, connectivity=8)
    barres = []
    for k in range(1, n):
        x, y, w, h, aire = stats[k]
        if aire < 6:
            continue
        barres.append([b[0] + x / 4, b[1] + y / 4, w / 4, h / 4])
    barres.sort(key=lambda t: t[0])
    couleur = im[:, :, :3][im[:, :, 3] > 200].mean(axis=0)
    el["_barres"] = barres
    el["_barre_couleur"] = "#%02x%02x%02x" % tuple(int(round(c)) for c in couleur)
    print(f"  onde : {len(barres)} barres, couleur {el['_barre_couleur']}")


def special_lecteur(el):
    """Détache le curseur de la barre de progression dessinée et repère les
    boutons ⏮ ■ ▶ ‖ ⏭."""
    sc = el["_sc"][0]
    b = sc["bbox"]
    im = np.array(sc["ras2"]).astype(np.float32)
    h2, w2 = im.shape[:2]
    yy, xx = np.mgrid[0:h2, 0:w2]
    X = b[0] + (xx + 0.5) / 2
    Y = b[1] + (yy + 0.5) / 2
    kx, ky = 718.6, 653.8
    masque = (((X - kx) / 9.6) ** 2 + ((Y - ky) / 8.2) ** 2 <= 1) | \
             ((np.abs(X - 719.3) <= 3.6) & (Y >= 632.5) & (Y <= 673.5))
    # curseur seul
    curseur = im.copy()
    curseur[~masque] = 0
    # ligne réparée sous le curseur : fondu entre les colonnes de part et d'autre
    cols = np.nonzero(masque.any(axis=0))[0]
    ca, cb = cols.min() - 1, cols.max() + 1
    ligne = im.copy()
    for c in range(ca + 1, cb):
        t = (c - ca) / (cb - ca)
        col = (1 - t) * im[:, ca, :] + t * im[:, cb, :]
        m = masque[:, c]
        ligne[m, c, :] = col[m]
    # trajet du curseur : centre de la ligne colonne par colonne
    a = ligne[:, :, 3]
    haut_boutons = int((672 - b[1]) * 2)
    pts = []
    for xd in np.arange(594, 822, 4):
        c = int((xd - b[0]) * 2)
        colonne = a[:haut_boutons, c]
        if colonne.sum() > 50:
            ymoy = (np.arange(len(colonne)) * colonne).sum() / colonne.sum()
            pts.append([float(xd), float(b[1] + (ymoy + 0.5) / 2)])
    pts = np.array(pts)
    pts[:, 1] = np.convolve(np.pad(pts[:, 1], 3, mode="edge"), np.ones(7) / 7, mode="valid")
    decal = ky - np.interp(kx, pts[:, 0], pts[:, 1])
    trajet = [[round(x, 1), round(y + decal, 1)] for x, y in pts]
    # boutons : composantes connexes sous la ligne, regroupées par proximité
    bas = (a > 100).astype(np.uint8)
    bas[:haut_boutons, :] = 0
    n, lab, stats, _ = cv2.connectedComponentsWithStats(bas, connectivity=8)
    comps = sorted([list(stats[k][:4]) for k in range(1, n) if stats[k][4] > 20], key=lambda s: s[0])
    groupes = []
    for x, y, w, h in comps:
        if groupes and x - groupes[-1][2] < 7.8 * 2:      # « ‖ » : 7 px d'écart ; « ▶ ‖ » : 8,5 px
            g = groupes[-1]
            g[1], g[2], g[3] = min(g[1], y), max(g[2], x + w), max(g[3], y + h)
        else:
            groupes.append([x, y, x + w, y + h])
    boutons = [[b[0] + g[0] / 2, b[1] + g[1] / 2, b[0] + g[2] / 2, b[1] + g[3] / 2] for g in groupes]
    print(f"  lecteur : {len(boutons)} boutons détectés {[[round(v) for v in bt] for bt in boutons]}")
    assert len(boutons) == 5, "on attend 5 boutons : ⏮ ■ ▶ ‖ ⏭"
    el["_lecteur"] = dict(trajet=trajet, boutons=boutons, curseur=[kx, ky])
    el["_lecteur_img"] = (Image.fromarray(ligne.clip(0, 255).astype(np.uint8)),
                          Image.fromarray(curseur.clip(0, 255).astype(np.uint8)))


special_cd(el_par_id(10, "cd"))
special_onde(el_par_id(10, "onde"))
special_lecteur(el_par_id(10, "lecteur"))


# ---------------------------------------------------------------------------
# 3. Écriture des images
# ---------------------------------------------------------------------------
DOSSIERS = [f"p{n:02d}" for n in PAGES] + ["zoom"]
for d in DOSSIERS + ["audio"]:
    os.makedirs(os.path.join(A, d), exist_ok=True)

# cache : une image identique à la précédente génération n'est pas ré-encodée
import hashlib  # noqa: E402
import json  # noqa: E402
FICHIER_CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache-images.json")
try:
    CACHE = json.load(open(FICHIER_CACHE))
except Exception:
    CACHE = {}
PRODUITS = set()


def save_webp(img, path, q=86):
    path = os.path.abspath(path)
    PRODUITS.add(path)
    cle = os.path.relpath(path, os.path.abspath(SITE))      # clé portable d'une machine à l'autre
    h = hashlib.sha1(img.tobytes() + repr((img.size, img.mode, q)).encode()).hexdigest()
    if CACHE.get(cle) == h and os.path.exists(path):
        return
    img.save(path, "WEBP", quality=q, method=6, alpha_quality=100)
    CACHE[cle] = h


def enregistrer(sc, nom):
    """Écrit le sous-calque et renvoie ses attributs <img>."""
    pno = sc["el"]["_page"]
    rel = f"assets/p{pno:02d}/{nom}"
    b = sc["bbox"]
    w = b[2] - b[0]
    if sc["fmt"] == "svg":
        with open(os.path.join(SITE, rel + ".svg"), "w") as f:
            f.write(sc["svg"])
        PRODUITS.add(os.path.abspath(os.path.join(SITE, rel + ".svg")))
        return {"src": rel + ".svg"}
    save_webp(sc["ras2"], os.path.join(SITE, rel + ".webp"))
    save_webp(sc["ras2"].resize((w, b[3] - b[1]), Image.LANCZOS), os.path.join(SITE, rel + "@1x.webp"))
    return {"src": rel + ".webp", "srcset": f"{rel}@1x.webp {w}w, {rel}.webp {2 * w}w", "w": w}


for pno, conf in PAGES.items():
    for el in conf["elements"]:
        multi = len(el["_sc"]) > 1
        for k, sc in enumerate(el["_sc"]):
            nom = el["id"] + (f"-{k + 1}" if multi else "")
            if el.get("special") in ("cd", "lecteur", "onde"):
                continue
            sc["img"] = enregistrer(sc, nom)

# CD et lecteur : images dédiées
cd = el_par_id(10, "cd")
boitier, disque = cd["_cd_img"]
b = cd["_sc"][0]["bbox"]
save_webp(boitier, os.path.join(A, "p10", "cd-boitier.webp"))
save_webp(boitier.resize((b[2] - b[0], b[3] - b[1]), Image.LANCZOS), os.path.join(A, "p10", "cd-boitier@1x.webp"))
save_webp(disque, os.path.join(A, "p10", "cd-disque.webp"))
lec = el_par_id(10, "lecteur")
ligne, curseur = lec["_lecteur_img"]
lb = lec["_sc"][0]["bbox"]
save_webp(ligne, os.path.join(A, "p10", "lecteur.webp"))
save_webp(ligne.resize((lb[2] - lb[0], lb[3] - lb[1]), Image.LANCZOS), os.path.join(A, "p10", "lecteur@1x.webp"))
cb_ = curseur.getbbox()
curseur_c = curseur.crop(cb_)
save_webp(curseur_c, os.path.join(A, "p10", "curseur.webp"))
lec["_curseur_box"] = [lb[0] + cb_[0] / 2, lb[1] + cb_[1] / 2, lb[0] + cb_[2] / 2, lb[1] + cb_[3] / 2]

# images en grand (visionneuse)
for pno, conf in PAGES.items():
    page = pdf[pno - 1]
    for el in conf["elements"]:
        if not el.get("zoom"):
            continue
        im = next(i for i in page.get_images(full=True) if i[7] == el["zoom"])
        info = pdf.extract_image(im[0])
        ext = "jpg" if info["ext"] in ("jpeg", "jpg") else info["ext"]
        rel = f"assets/zoom/p{pno:02d}-{el['id']}.{ext}"
        with open(os.path.join(SITE, rel), "wb") as f:
            f.write(info["image"])
        PRODUITS.add(os.path.abspath(os.path.join(SITE, rel)))
        el["_zoom"] = (rel, info["width"], info["height"])

# ---------------------------------------------------------------------------
# 4. Audio : copie + spectre précalculé (animations synchronisées, sans Web Audio)
# ---------------------------------------------------------------------------
if os.path.abspath(MP3) != os.path.abspath(os.path.join(SITE, MP3_PUBLIC)):
    shutil.copyfile(MP3, os.path.join(SITE, MP3_PUBLIC))
SR, FPS, NB = 22050, 25, 24
pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", MP3, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                     capture_output=True, check=True).stdout
sig = np.frombuffer(pcm, np.float32)
hop, nfft = SR // FPS, 2048
nfr = len(sig) // hop
fen = np.hanning(nfft)
freqs = np.fft.rfftfreq(nfft, 1 / SR)
bords = np.geomspace(55, 9000, NB + 1)
spec = np.zeros((nfr, NB), np.float32)
for f in range(nfr):
    seg = sig[f * hop: f * hop + nfft]
    if len(seg) < nfft:
        seg = np.pad(seg, (0, nfft - len(seg)))
    mag = np.abs(np.fft.rfft(seg * fen))
    for k in range(NB):
        m = (freqs >= bords[k]) & (freqs < bords[k + 1])
        spec[f, k] = mag[m].mean() if m.any() else 0
spec = np.log1p(spec * 8)
ref = np.percentile(spec, 97, axis=0) + 1e-6
plancher = np.percentile(spec, 20, axis=0)
spec = np.clip((spec - plancher) / (ref - plancher), 0, 1)
octets = (spec * 255).round().astype(np.uint8).tobytes()
with open(os.path.join(A, "audio", "spectre.js"), "w") as f:
    f.write("window.SPECTRE={fps:%d,bandes:%d,data:\"%s\"};\n" % (FPS, NB, base64.b64encode(octets).decode()))
duree = len(sig) / SR
print(f"  audio : {duree:.1f} s, spectre {nfr}×{NB}")

# ---------------------------------------------------------------------------
# 5. Contrôle de fidélité : recomposition de chaque page vs rendu du PDF
# ---------------------------------------------------------------------------
def ordre_dom(conf):
    return sorted(conf["elements"], key=lambda e: e["_z"])


def coller(fond, img, x, y):
    tmp = Image.new("RGBA", fond.size, (0, 0, 0, 0))
    tmp.paste(img, (int(x), int(y)))
    fond.alpha_composite(tmp)


if CTRL:
    os.makedirs(CTRL, exist_ok=True)
for pno, conf in PAGES.items():
    pix = pdf[pno - 1].get_pixmap(alpha=False)
    orig = np.array(Image.frombytes("RGB", (pix.w, pix.h), pix.samples)).astype(np.int16)
    comp = Image.new("RGBA", (W, H), FOND_RGB + (255,))
    for el in ordre_dom(conf):
        for sc in el["_sc"]:
            if el.get("special") == "cd":
                bx, dq = el["_cd_img"]
                c = el["_cd"]
                dq1 = dq.resize((int(dq.width / 2), int(dq.height / 2)), Image.LANCZOS)
                dq1a = np.array(dq1)
                xs = c["x0"] + (np.arange(dq1.width) + 0.5)
                dq1a[:, xs < c["bord"], 3] = 0
                coller(comp, Image.fromarray(dq1a), round(c["x0"]), round(c["y0"]))
                coller(comp, bx.resize((bx.width // 2, bx.height // 2), Image.LANCZOS), sc["bbox"][0], sc["bbox"][1])
                continue
            if el.get("special") == "lecteur":
                lg, cu = el["_lecteur_img"]
                coller(comp, lg.resize((lg.width // 2, lg.height // 2), Image.LANCZOS), sc["bbox"][0], sc["bbox"][1])
                coller(comp, cu.resize((cu.width // 2, cu.height // 2), Image.LANCZOS), sc["bbox"][0], sc["bbox"][1])
                continue
            coller(comp, sc["ras1"], sc["bbox"][0], sc["bbox"][1])
    compa = np.array(comp.convert("RGB")).astype(np.int16)
    diff = np.abs(compa - orig).max(axis=2)
    gros = (diff > 40).sum()
    # écart après léger flou : ignore le rééchantillonnage des bords (1 px),
    # garde les vraies erreurs (ordre de superposition, élément manquant…)
    flou = np.abs(cv2.blur(compa.astype(np.float32), (5, 5)) - cv2.blur(orig.astype(np.float32), (5, 5))).max(axis=2)
    print(f"  contrôle p{pno:>2} : écart moyen {diff.mean():.3f}, max {diff.max()}, pixels > 40 : {gros}, "
          f"max après flou {flou.max():.0f}")
    if CTRL:
        heat = np.zeros((H, W, 3), np.uint8)
        heat[..., 0] = np.clip(diff * 4, 0, 255)
        base = (orig.astype(np.float32) * 0.35).astype(np.uint8)
        Image.fromarray(np.maximum(base, heat)).save(os.path.join(CTRL, f"ecart_p{pno:02d}.png"))
        comp.convert("RGB").save(os.path.join(CTRL, f"recompo_p{pno:02d}.png"))

# ---------------------------------------------------------------------------
# 6. HTML
# ---------------------------------------------------------------------------
def polygone(el):
    """Enveloppe convexe des pixels visibles (zone cliquable précise)."""
    b = el["_bbox"]
    w, h = b[2] - b[0], b[3] - b[1]
    acc = np.zeros((h, w), np.uint8)
    for sc in el["_sc"]:
        a = np.array(sc["ras1"].getchannel("A"))
        x, y = sc["bbox"][0] - b[0], sc["bbox"][1] - b[1]
        acc[y:y + a.shape[0], x:x + a.shape[1]] = np.maximum(acc[y:y + a.shape[0], x:x + a.shape[1]], a)
    pts = cv2.findNonZero((acc > 60).astype(np.uint8))
    if pts is None:
        return None
    hull = cv2.convexHull(pts)
    hull = cv2.approxPolyDP(hull, 1.2, True).reshape(-1, 2)
    return "polygon(" + ",".join(f"{pct(x + .5, w)} {pct(y + .5, h)}" for x, y in hull) + ")"


def texte_page(pno):
    """Texte de la page pour lecteurs d'écran et moteurs de recherche."""
    blocs = []
    for b in pdf[pno - 1].get_text("blocks"):
        t = " ".join(b[4].split())
        if t and not t.isspace():
            blocs.append((round(b[1] / 40), b[0], t))
    blocs.sort()
    vus, out = set(), []
    for _, _, t in blocs:
        if t not in vus:
            vus.add(t)
            out.append(t)
    return out


def attrs_img(info, eager, vw, extra_cls=None, style=""):
    cls = f' class="{extra_cls}"' if extra_cls else ""
    load = 'fetchpriority="high"' if eager else 'loading="lazy"'
    a = f'<img{cls} src="{info["src"]}"'
    if "srcset" in info:
        sizes = f"{vw:.1f}vw" if eager else f"auto, {vw:.1f}vw"
        a += f' srcset="{info["srcset"]}" sizes="{sizes}"'
    return a + f' alt="" {load} decoding="async" draggable="false" style="{style}">'


def lien_attrs(cle):
    url = LIENS.get(cle, cle)
    ext = url.startswith("http")
    return url, (' target="_blank" rel="noopener"' if ext else "")


INCLINE = {"pochette", "sticker", "tilt", "carte", "bulle", "affiche", "ecran", "wiggle", "sortie", "flash"}


def attrs_transition(el):
    """Indices pour la transition entre pages (voir app.js)."""
    a = []
    partage = el.get("partage") or ("rubrique" if el["id"].startswith("rubrique") else None)
    if partage:
        a.append(f' data-partage="{partage}"')
    if el.get("groupe"):
        a.append(f' data-groupe="{el["groupe"]}"')
    if el.get("roule") or el.get("anim") == "tourne":
        a.append(" data-roule")
    if el.get("hv") == "balance":
        a.append(" data-balance")
    if el.get("hv") in INCLINE or el.get("groupe") == "note":
        a.append(" data-incline")
    return "".join(a)


def html_element(el):
    pno = el["_page"]
    b = el["_bbox"]
    w, h = b[2] - b[0], b[3] - b[1]
    eager = pno == 1
    cls = ["el", f"el-{el['id']}"]
    if el.get("hv"):
        cls.append(f"hv-{el['hv']}")
    if el.get("entree"):
        cls.append(f"in-{el['entree']}")
    if el.get("anim"):
        cls.append(f"an-{el['anim']}")
    if el.get("special"):
        cls.append(f"sp-{el['special']}")
    style = [f"left:{pct(b[0], W)}", f"top:{pct(b[1], H)}", f"width:{pct(w, W)}", f"height:{pct(h, H)}"]
    if el.get("origine"):
        ox, oy = el["origine"]
        style.append(f"--o:{pct(ox - b[0], w)} {pct(oy - b[1], h)}")
    elif el.get("anim") == "tourne":
        style.append("--o:50% 50%")
    if el.get("d") is not None:
        style.append(f"--d:{el['d']}")
    if abs(el["_angle"]) > 0.3:
        style.append(f"--a:{el['_angle']:.2f}deg")
    data = attrs_transition(el)

    # zone active
    hit = ""
    interactif = el.get("hv") or el.get("lien") or el.get("zoom") or el.get("special") == "qr"
    if interactif:
        poly = polygone(el)
        cp = f' style="clip-path:{poly}"' if poly else ""
        label = esc(el.get("label", ""))
        if el.get("lien"):
            url, ext = lien_attrs(el["lien"])
            hit = f'<a class="hit" href="{esc(url)}"{ext} draggable="false" aria-label="{label}"{cp}></a>'
        elif el.get("zoom"):
            rel, zw, zh = el["_zoom"]
            hit = (f'<button class="hit" type="button" data-zoom="{rel}" data-zw="{zw}" data-zh="{zh}" '
                   f'aria-label="{label}"{cp}></button>')
        elif el.get("special") == "qr":
            hit = f'<button class="hit" type="button" data-action="lecture" aria-label="{label}"{cp}></button>'
        elif el.get("hv") == "flash":
            hit = f'<button class="hit" type="button" data-action="flash" aria-label="{label}"{cp}></button>'
        elif el.get("_extrait"):
            x = el["_extrait"]
            hit = (f'<button class="hit" type="button" data-action="extrait" '
                   f'aria-label="Écouter un extrait : {esc(x["titre"])} — {esc(x["artiste"])}"{cp}></button>')
        else:
            hit = f'<span class="hit" aria-hidden="true"{cp}></span>'

    imgs = []
    for sc in el["_sc"]:
        sb = sc["bbox"]
        st = (f"left:{pct(sb[0] - b[0], w)};top:{pct(sb[1] - b[1], h)};"
              f"width:{pct(sb[2] - sb[0], w)};height:{pct(sb[3] - sb[1], h)}")
        if sc.get("d") is not None:
            st += f";--d:{sc['d']}"
        vw = (sb[2] - sb[0]) / W * 100
        imgs.append(attrs_img(sc["img"], eager, vw, sc.get("cls"), st))
    if el.get("_extrait"):
        x = el["_extrait"]
        data += f' data-extrait="{esc(x["apercu"])}" data-extrait-id="{x["id"]}"'
    return (f'<div class="{" ".join(cls)}"{data} style="{";".join(style)}">{hit}'
            f'<div class="vis">{"".join(imgs)}</div></div>')


def html_cd(el):
    c = el["_cd"]
    b = el["_sc"][0]["bbox"]
    w, h = b[2] - b[0], b[3] - b[1]
    t = c["taille"]
    style = f"left:{pct(b[0], W)};top:{pct(b[1], H)};width:{pct(w, W)};height:{pct(h, H)}"
    bord_pct = pct(c["bord"] - c["x0"], t)
    disque = (f'<div class="cd-disque" data-partage="disque" data-roule style="left:{pct(c["x0"] - b[0], w)};top:{pct(c["y0"] - b[1], h)};'
              f'width:{pct(t, w)};height:{pct(t, h)};--bord:{bord_pct}">'
              f'<img src="assets/p10/cd-disque.webp" alt="" loading="lazy" decoding="async" draggable="false"></div>')
    boitier = attrs_img({"src": "assets/p10/cd-boitier.webp",
                         "srcset": f"assets/p10/cd-boitier@1x.webp {w}w, assets/p10/cd-boitier.webp {2 * w}w"},
                        False, w / W * 100, "cd-boitier", "left:0;top:0;width:100%;height:100%")
    poly = polygone(el)
    hit = (f'<button class="hit" type="button" data-action="lecture" aria-label="Écouter les extraits radio" '
           f'style="clip-path:{poly}"></button>')
    return f'<div class="el el-cd sp-cd" data-incline style="{style}">{hit}<div class="vis">{disque}{boitier}</div></div>'


def html_onde(el):
    b = el["_sc"][0]["bbox"]
    w, h = b[2] - b[0], b[3] - b[1]
    style = f"left:{pct(b[0], W)};top:{pct(b[1], H)};width:{pct(w, W)};height:{pct(h, H)};--barre:{el['_barre_couleur']}"
    barres = []
    for i, (x, y, bw, bh) in enumerate(el["_barres"]):
        cy = y + bh / 2
        barres.append(f'<i data-h="{bh:.2f}" data-w="{bw:.2f}" style="left:{pct(x - b[0], w)};width:{pct(bw, w)};'
                      f'top:{pct(cy - b[1], h)};--h:{pct(bh, h)};--d:{i}"></i>')
    return f'<div class="el el-onde sp-onde in-onde" style="{style}" aria-hidden="true"><div class="vis">{"".join(barres)}</div></div>'


def html_lecteur(el):
    L = el["_lecteur"]
    b = el["_sc"][0]["bbox"]
    w, h = b[2] - b[0], b[3] - b[1]
    style = f"left:{pct(b[0], W)};top:{pct(b[1], H)};width:{pct(w, W)};height:{pct(h, H)}"
    img = attrs_img({"src": "assets/p10/lecteur.webp",
                     "srcset": f"assets/p10/lecteur@1x.webp {w}w, assets/p10/lecteur.webp {2 * w}w"},
                    False, w / W * 100, None, "left:0;top:0;width:100%;height:100%")
    cbx = el["_curseur_box"]
    kx, ky = L["curseur"]
    cur = (f'<div class="curseur" style="left:{pct(cbx[0] - b[0], w)};top:{pct(cbx[1] - b[1], h)};'
           f'width:{pct(cbx[2] - cbx[0], w)};height:{pct(cbx[3] - cbx[1], h)}">'
           f'<img src="assets/p10/curseur.webp" alt="" loading="lazy" decoding="async" draggable="false"></div>')
    actions = ["recul", "stop", "lecture", "pause", "avance"]
    noms = {"recul": "Reculer de 10 secondes", "stop": "Arrêter", "lecture": "Lecture",
            "pause": "Pause", "avance": "Avancer de 10 secondes"}
    bts = []
    for act, bt in zip(actions, L["boutons"]):
        x0, y0, x1, y1 = bt[0] - 4, bt[1] - 6, bt[2] + 4, bt[3] + 6
        bts.append(f'<button class="bt" type="button" data-action="{act}" aria-label="{noms[act]}" '
                   f'style="left:{pct(x0 - b[0], w)};top:{pct(y0 - b[1], h)};width:{pct(x1 - x0, w)};'
                   f'height:{pct(y1 - y0, h)}"></button>')
    xs = [p[0] for p in L["trajet"]]
    ys = [p[1] for p in L["trajet"]]
    y_top = min(ys) - 14
    y_bot = max(ys) + 12
    marge = 6 / (xs[-1] - xs[0] + 12)
    barre = (f'<div class="bt-barre" role="slider" tabindex="0" aria-label="Position de lecture" '
             f'aria-valuemin="0" aria-valuemax="100" aria-valuenow="0" data-marge="{marge:.4f}" '
             f'style="left:{pct(xs[0] - 6 - b[0], w)};top:{pct(y_top - b[1], h)};'
             f'width:{pct(xs[-1] - xs[0] + 12, w)};height:{pct(y_bot - y_top, h)}"></div>')
    trajet = ";".join(f"{pct(x - b[0], w)},{pct(y - b[1], h)}" for x, y in L["trajet"])
    cx_rel = (pct(kx - b[0], w), pct(ky - b[1], h))
    data = (f' data-trajet="{trajet}" data-repos="{cx_rel[0]},{cx_rel[1]}" '
            f'data-cw="{pct(cbx[2] - cbx[0], w)}" data-ch="{pct(cbx[3] - cbx[1], h)}" '
            f'data-cdx="{pct(kx - cbx[0], w)}" data-cdy="{pct(ky - cbx[1], h)}"')
    return (f'<div class="el el-lecteur sp-lecteur" style="{style}"{data}>'
            f'<div class="vis">{img}{cur}</div>{barre}{"".join(bts)}</div>')


# extraits musicaux des pochettes (aperçus officiels Apple, lus depuis leurs serveurs)
import extraits as _extraits  # noqa: E402
EXTRAITS = _extraits.resoudre({f"p{pno}:{el['id']}": el["extrait"] for pno, conf in PAGES.items()
                               for el in conf["elements"] if el.get("extrait")})
for pno, conf in PAGES.items():
    for el in conf["elements"]:
        el["_extrait"] = EXTRAITS.get(f"p{pno}:{el['id']}")
print(f"  extraits : {len(EXTRAITS)} morceaux")

COURT = {1: "Couverture", 2: "Sommaire", 3: "Qui suis-je ?", 4: "Mes inspirations", 5: "Mon parcours",
         6: "Mes compétences", 7: "Superstar", 8: "Affiches", 9: "VibesofRnB", 10: "Extraits radio",
         11: "Contact"}
sections = []
for pno, conf in PAGES.items():
    parts = []
    for el in ordre_dom(conf):
        sp = el.get("special")
        if sp == "cd":
            parts.append(html_cd(el))
        elif sp == "onde":
            parts.append(html_onde(el))
        elif sp == "lecteur":
            parts.append(html_lecteur(el))
        else:
            parts.append(html_element(el))
    textes = texte_page(pno)
    sr = f'<h2>{esc(conf["titre"])}</h2>' + "".join(f"<p>{esc(t)}</p>" for t in textes)
    extra = '<div class="flash" aria-hidden="true"></div>' if pno == 3 else ""
    sections.append(
        f'<section class="page" id="p{pno}" data-titre="{esc(COURT[pno])}" '
        f'aria-label="Page {pno} sur {len(PAGES)} : {esc(conf["titre"])}">'
        f'<div class="sr">{sr}</div>{"".join(parts)}{extra}</section>')

# image de partage + favicon
pix = pdf[0].get_pixmap(matrix=pymupdf.Matrix(1200 / W, 1200 / W), alpha=False)
Image.frombytes("RGB", (pix.w, pix.h), pix.samples).save(os.path.join(A, "og.jpg"), quality=86)
vin = el_par_id(1, "vinyle")["_sc"][0]["ras2"]
bbv = vin.getbbox()
vin.crop(bbv).resize((96, 96), Image.LANCZOS).save(os.path.join(A, "favicon.png"))
vin.crop(bbv).resize((180, 180), Image.LANCZOS).save(os.path.join(A, "apple-touch-icon.png"))
shutil.copyfile(SRC, os.path.join(SITE, PDF_PUBLIC))

# flèche dessinée de la page 10 → boutons « page précédente / suivante »
p10 = pdf[9]
im = next(i for i in p10.get_images(full=True) if i[7] == "X22")
pxf = pymupdf.Pixmap(pdf, im[0])
if im[1]:
    pxf = pymupdf.Pixmap(pxf, pymupdf.Pixmap(pdf, im[1]))
fl = vers_pil(pxf) if pxf.alpha else Image.frombytes("RGB", (pxf.w, pxf.h), pxf.samples).convert("RGBA")
fl = fl.resize((180, round(180 * fl.height / fl.width)), Image.LANCZOS)
save_webp(fl, os.path.join(A, "fleche.webp"), q=90)

# vignettes de toutes les pages (vue d'ensemble)
os.makedirs(os.path.join(A, "apercus"), exist_ok=True)
for pno in PAGES:
    for larg, suffixe in ((480, ""), (960, "@2x")):
        z = larg / W
        px = pdf[pno - 1].get_pixmap(matrix=pymupdf.Matrix(z, z), alpha=False)
        chemin = os.path.join(A, "apercus", f"p{pno:02d}{suffixe}.webp")
        save_webp(Image.frombytes("RGB", (px.w, px.h), px.samples).convert("RGBA"), chemin, q=82)
DOSSIERS.append("apercus")
vignettes = "".join(
    f'<li><button type="button" data-apercu="{n}" aria-label="Page {n} : {esc(COURT[n])}">'
    f'<img src="assets/apercus/p{n:02d}.webp" srcset="assets/apercus/p{n:02d}.webp 480w, '
    f'assets/apercus/p{n:02d}@2x.webp 960w" sizes="(min-width: 900px) 290px, 46vw" alt="" '
    f'width="480" height="270" loading="lazy" decoding="async" draggable="false">'
    f'<span><b>{n}</b>{esc(COURT[n])}</span></button></li>' for n in PAGES)

# Linktree : copie de secours embarquée (le site lit d'abord /api/linktree, à jour)
import linktree  # noqa: E402
try:
    copie = linktree.recuperer()
    if not copie["liens"]:
        raise ValueError("aucun lien trouvé (structure Linktree modifiée ?)")
    copie["source"] = "copie"
    copie["maj"] = __import__("time").strftime("%Y-%m-%d")
    with open(os.path.join(A, "linktree.json"), "w") as f:
        json.dump(copie, f, ensure_ascii=False)
    print(f"  linktree : {len(copie['liens'])} liens (copie de secours à jour)")
except Exception as e:
    print("  linktree : impossible de joindre Linktree, copie précédente conservée :", e)

# géométrie de l'écran dans le cadre du téléphone de la page 9 (pour la vue « Linktree »)
tel = el_par_id(9, "telephone")
ecran_bb, cadre_bb = tel["_sc"][0]["bbox"], tel["_sc"][1]["bbox"]
cw, ch = cadre_bb[2] - cadre_bb[0], cadre_bb[3] - cadre_bb[1]
ECRAN = (f"left:{pct(ecran_bb[0] - cadre_bb[0], cw)};top:{pct(ecran_bb[1] - cadre_bb[1], ch)};"
         f"width:{pct(ecran_bb[2] - ecran_bb[0], cw)};height:{pct(ecran_bb[3] - ecran_bb[1], ch)}")
RATIO_TEL = f"{cw} / {ch}"

# en-têtes Cloudflare Pages : cache et sécurité
with open(os.path.join(SITE, "_headers"), "w") as f:
    f.write("""/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=()
/assets/*
  Cache-Control: public, max-age=86400, stale-while-revalidate=604800
/assets/linktree.json
  Cache-Control: public, max-age=600
/
  Cache-Control: no-cache
/index.html
  Cache-Control: no-cache
""")

points = "".join(f'<button type="button" data-aller="{n}" data-titre="{esc(COURT[n])}" '
                 f'aria-label="Page {n} : {esc(COURT[n])}"></button>' for n in PAGES)

HTML = f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Sarah Camara — Portfolio 2026</title>
<meta name="description" content="Portfolio de Sarah Camara, étudiante en Information-Communication (Paris 8), passionnée de R&amp;B et de soul, créatrice de l'émission radio-podcast VibesofRnB.">
<meta name="author" content="Sarah Camara">
<meta name="theme-color" content="#161a17">
<meta property="og:type" content="website">
<meta property="og:title" content="Sarah Camara — Portfolio 2026">
<meta property="og:description" content="Radio, R&amp;B, soul et projets culturels : le portfolio de Sarah Camara.">
<meta property="og:image" content="assets/og.jpg">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/png" href="assets/favicon.png">
<link rel="apple-touch-icon" href="assets/apple-touch-icon.png">
<link rel="preload" href="assets/polices/playfair-display-700-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="assets/style.css">
<script>document.documentElement.classList.add("js");setTimeout(function(){{if(!window.__portfolioOK)document.documentElement.classList.remove("js")}},4000)</script>
</head>
<body>
<h1 class="sr">Sarah Camara — Portfolio 2026</h1>
<main class="scene" aria-roledescription="portfolio page par page">
{chr(10).join(sections)}
</main>

<nav class="nav" aria-label="Pages du portfolio">
  <button class="nav-apercu" type="button" aria-haspopup="dialog" aria-label="Voir toutes les pages" title="Toutes les pages">
    <svg class="nav-grille" viewBox="0 0 20 20" aria-hidden="true"><rect x="1" y="2.5" width="8" height="6" rx="1.4"/><rect x="11" y="2.5" width="8" height="6" rx="1.4"/><rect x="1" y="11.5" width="8" height="6" rx="1.4"/><rect x="11" y="11.5" width="8" height="6" rx="1.4"/></svg>
    <span class="nav-etat"><b>1</b><span class="nav-total">/{len(PAGES)}</span><span class="nav-titre">Couverture</span></span>
  </button>
  <p class="sr" aria-live="polite" id="annonce"></p>
  <div class="nav-centre">
    <button class="nav-fleche nav-prec" type="button" data-nav="-1" aria-label="Page précédente"><img src="assets/fleche.webp" alt=""></button>
    <div class="nav-points">{points}<span class="nav-curseur" aria-hidden="true"></span></div>
    <button class="nav-fleche nav-suiv" type="button" data-nav="1" aria-label="Page suivante"><img src="assets/fleche.webp" alt=""></button>
  </div>
  <a class="nav-pdf" href="{PDF_PUBLIC}" download>Télécharger le PDF</a>
</nav>
<p class="astuce" aria-hidden="true">Tournez le téléphone pour agrandir · glissez pour tourner les pages</p>

<div class="mini" hidden>
  <button class="mini-pp" type="button" data-action="bascule" aria-label="Lecture"><span class="mini-cd" aria-hidden="true"></span></button>
  <div class="mini-info">
    <a class="mini-titre" href="#p10">Extraits radio<span> — Sarah Camara</span></a>
    <div class="mini-barre" role="slider" tabindex="0" aria-label="Position de lecture" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><i></i></div>
  </div>
  <span class="mini-temps">0:00</span>
  <button class="mini-x" type="button" data-action="fermer" aria-label="Arrêter et fermer le lecteur">×</button>
</div>

<div class="apercu" hidden role="dialog" aria-modal="true" aria-labelledby="apercu-titre">
  <div class="apercu-tete">
    <h2 id="apercu-titre">Toutes les pages</h2>
    <button class="apercu-x" type="button" aria-label="Fermer la vue d'ensemble">×</button>
  </div>
  <ol class="apercu-grille">{vignettes}</ol>
</div>

<div class="linktree" hidden role="dialog" aria-modal="true" aria-label="Linktree de VibesofRnB">
  <div class="lt-tel" style="aspect-ratio:{RATIO_TEL}">
    <div class="lt-ecran" style="{ECRAN}">
      <img class="lt-capture" src="assets/p09/telephone-1.webp" alt="">
      <div class="lt-vivant"></div>
    </div>
    <img class="lt-cadre" src="assets/p09/telephone-2.webp" alt="">
  </div>
  <a class="lt-ouvrir" href="https://linktr.ee/vibessofrnb" target="_blank" rel="noopener">Ouvrir sur Linktree ↗</a>
  <button class="lt-x" type="button" aria-label="Fermer le Linktree">×</button>
</div>

<div class="visionneuse" hidden role="dialog" aria-modal="true" aria-label="Image agrandie">
  <img alt="">
  <button class="vis-x" type="button" aria-label="Fermer">×</button>
</div>

<audio id="audio" src="{MP3_PUBLIC}" preload="none" data-duree="{duree:.2f}"></audio>
<script src="assets/audio/spectre.js" defer></script>
<script src="assets/app.js" defer></script>
</body>
</html>
"""
# chaque fichier est appelé avec l'empreinte de son contenu (assets/app.js?v=3f2a…) :
# une nouvelle version est téléchargée tout de suite, malgré le cache des navigateurs
_empreintes = {}


def _versionner(m):
    rel = m.group(1)
    if rel not in _empreintes:
        chemin = os.path.join(SITE, rel)
        _empreintes[rel] = (hashlib.md5(open(chemin, "rb").read()).hexdigest()[:10]
                            if os.path.isfile(chemin) else None)
    return f"{rel}?v={_empreintes[rel]}" if _empreintes[rel] else rel


HTML = re.sub(r'(?<=["\s,])(assets/[^"\s,?]+\.(?:webp|svg|jpg|jpeg|png|css|js|woff2|mp3))(?=["\s,])',
              _versionner, HTML)
with open(os.path.join(SITE, "index.html"), "w") as f:
    f.write(HTML)
print(f"  {len(_empreintes)} fichiers appelés avec leur empreinte")
for d in DOSSIERS:
    for nom in os.listdir(os.path.join(A, d)):
        chemin = os.path.abspath(os.path.join(A, d, nom))
        if chemin not in PRODUITS:
            os.remove(chemin)
json.dump({k: v for k, v in sorted(CACHE.items()) if os.path.abspath(os.path.join(SITE, k)) in PRODUITS},
          open(FICHIER_CACHE, "w"), indent=0)
print("site généré :", os.path.join(SITE, "index.html"))
