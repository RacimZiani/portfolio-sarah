"""
Extraits musicaux (30 s) des pochettes de la page 3.

Les extraits viennent de l'API publique d'Apple (iTunes Search) : ce sont les
aperçus officiels prévus pour la promotion, lus directement depuis les serveurs
d'Apple. Aucun fichier audio n'est copié dans le site.

Les résultats sont gardés dans `.cache-extraits.json` (à supprimer pour forcer
une nouvelle recherche). Sur le site, si un lien d'aperçu a expiré, le navigateur
du visiteur en redemande un neuf directement à Apple (l'API l'autorise ; elle
refuse en revanche les serveurs de Cloudflare).
"""
import json
import os
import re
import urllib.parse
import urllib.request

CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache-extraits.json")
PARASITES = re.compile(r"remix|mix\]|mix\)|beats|a cappella|acapella|instrumental|live|edit|version|demo|interlude", re.I)


def _norme(s):
    return re.sub(r"[^a-z0-9]+", " ", s.lower().replace("’", "'")).strip()


def chercher(artiste, titre, album, pays="fr"):
    q = urllib.parse.urlencode({"term": f"{artiste} {titre}", "entity": "song", "limit": 50, "country": pays})
    with urllib.request.urlopen(f"https://itunes.apple.com/search?{q}", timeout=15) as r:
        resultats = [x for x in json.load(r).get("results", []) if x.get("previewUrl")]

    def score(x):
        s = 0
        if _norme(artiste) in _norme(x.get("artistName", "")):
            s += 5
        nom = _norme(x.get("trackName", ""))
        if nom == _norme(titre):
            s += 6                                   # titre exact = version de l'album
        elif nom.startswith(_norme(titre)):
            s += 3
        if _norme(album) in _norme(x.get("collectionName", "")):
            s += 3
        if PARASITES.search(x.get("trackName", "")):
            s -= 6
        return s

    resultats.sort(key=score, reverse=True)
    if not resultats or score(resultats[0]) < 8:
        raise LookupError(f"aucun extrait fiable pour {artiste} — {titre}")
    x = resultats[0]
    return {
        "id": x["trackId"],
        "titre": x["trackName"],
        "artiste": x["artistName"],
        "album": x.get("collectionName", album),
        "apercu": x["previewUrl"],
        "lien": x.get("trackViewUrl", ""),
    }


def resoudre(demandes):
    """demandes : {cle: (artiste, titre, album)} → {cle: infos}. Utilise le cache."""
    try:
        cache = json.load(open(CACHE))
    except Exception:
        cache = {}
    sortie = {}
    for cle, (artiste, titre, album) in demandes.items():
        signature = f"{artiste}|{titre}|{album}"
        if cache.get(signature):
            sortie[cle] = cache[signature]
            continue
        try:
            cache[signature] = sortie[cle] = chercher(artiste, titre, album)
        except Exception as e:
            print(f"  extrait introuvable pour {artiste} — {titre} : {e}")
    json.dump(cache, open(CACHE, "w"), ensure_ascii=False, indent=1)
    return sortie


if __name__ == "__main__":
    import sys
    print(json.dumps(chercher(*sys.argv[1:4]), ensure_ascii=False, indent=1))
