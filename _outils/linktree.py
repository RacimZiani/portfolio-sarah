"""
Lecture du Linktree de VibesofRnB (même logique que functions/api/linktree.js).

Utilisé pour :
  - la copie de secours embarquée dans le site (site/assets/linktree.json) ;
  - la route /api/linktree du serveur local (aperçu « en direct » sans Cloudflare).
"""
import json
import re
import urllib.request

PSEUDO = "vibessofrnb"
ADRESSE = f"https://linktr.ee/{PSEUDO}"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
SCHEMAS_SURS = re.compile(r"^(https?:|mailto:|tel:)", re.I)


def _sur(url):
    return isinstance(url, str) and bool(SCHEMAS_SURS.match(url))


def extraire(html):
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        raise ValueError("données Linktree introuvables")
    pp = json.loads(m.group(1))["props"]["pageProps"]
    a = pp.get("account") or {}
    th = a.get("theme") or pp.get("theme") or {}
    bouton = th.get("buttonStyle") or {}
    liens = []
    # Linktree a déplacé la liste : pageProps.links (avant : account.links)
    bruts = pp.get("links") or a.get("links") or []
    for l in sorted(bruts, key=lambda x: int(x.get("position") or 0)):
        if not _sur(l.get("url")) or l.get("locked"):
            continue
        mod = l.get("modifiers") or {}
        liens.append({
            "titre": str(l.get("title") or "")[:120],
            "url": l["url"],
            "type": l.get("type") or "CLASSIC",
            "image": mod.get("thumbnailUrl") if _sur(mod.get("thumbnailUrl")) else None,
            "vedette": mod.get("layoutOption") == "featured",
        })
    reseaux = [{"type": s.get("type"), "url": s["url"]} for s in (a.get("socialLinks") or []) if _sur(s.get("url"))]
    avatar = a.get("profilePictureUrl") or a.get("customAvatar")
    return {
        "pseudo": a.get("username") or PSEUDO,
        "titre": a.get("pageTitle") or a.get("username") or PSEUDO,
        "description": a.get("description") or "",
        "avatar": avatar if _sur(avatar) else None,
        "theme": {
            "fond": ((th.get("background") or {}).get("color")) or "#23492E",
            "bouton": ((bouton.get("backgroundStyle") or {}).get("color")) or "#3D7753",
            "texte": ((bouton.get("textStyle") or {}).get("color")) or "#ffffff",
            "police": ((th.get("typeface") or {}).get("color")) or "#ffffff",
        },
        "liens": liens,
        "reseaux": reseaux,
        "adresse": ADRESSE,
    }


def recuperer(timeout=10):
    req = urllib.request.Request(ADRESSE, headers={"User-Agent": UA, "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return extraire(r.read().decode("utf-8", "replace"))


if __name__ == "__main__":
    print(json.dumps(recuperer(), ensure_ascii=False, indent=1))
