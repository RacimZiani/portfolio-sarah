"""
Petit serveur local pour prévisualiser le site.

Contrairement à « python -m http.server », il gère les requêtes partielles
(Range) : indispensable pour que Safari / iPhone lisent l'audio et pour
pouvoir se déplacer dans la piste.

Usage : python serveur_local.py [dossier] [port] [adresse]
  ex.   python serveur_local.py site 8765            (cet ordinateur seulement)
        python serveur_local.py site 8765 0.0.0.0    (visible depuis le téléphone, même Wi-Fi)
"""
import json
import mimetypes
import os
import re
import sys
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import linktree  # noqa: E402  (même rôle que functions/api/linktree.js sur Cloudflare)

_CACHE_LT = {"t": 0, "donnees": None}

DOSSIER = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "site")
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 8765
ADRESSE = sys.argv[3] if len(sys.argv) > 3 else "127.0.0.1"

for ext, typ in {".webp": "image/webp", ".svg": "image/svg+xml", ".woff2": "font/woff2",
                 ".mp3": "audio/mpeg", ".js": "text/javascript", ".css": "text/css"}.items():
    mimetypes.add_type(typ, ext)


class Gestionnaire(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=DOSSIER, **kw)

    def do_GET(self):
        if self.path.split("?")[0] == "/api/linktree":
            return self._linktree()
        return super().do_GET()

    def _json(self, statut, donnees):
        corps = json.dumps(donnees, ensure_ascii=False).encode()
        self.send_response(statut)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def end_headers(self):
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def send_head(self):
        plage = self.headers.get("Range")
        chemin = self.translate_path(self.path)
        if not plage or os.path.isdir(chemin) or not os.path.isfile(chemin):
            return super().send_head()
        m = re.match(r"bytes=(\d*)-(\d*)$", plage.strip())
        taille = os.path.getsize(chemin)
        if not m:
            return super().send_head()
        debut, fin = m.group(1), m.group(2)
        if debut == "":
            debut, fin = max(0, taille - int(fin)), taille - 1
        else:
            debut, fin = int(debut), (int(fin) if fin else taille - 1)
        fin = min(fin, taille - 1)
        if debut > fin or debut >= taille:
            self.send_response(416)
            self.send_header("Content-Range", f"bytes */{taille}")
            self.end_headers()
            return None
        f = open(chemin, "rb")
        f.seek(debut)
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(chemin))
        self.send_header("Content-Range", f"bytes {debut}-{fin}/{taille}")
        self.send_header("Content-Length", str(fin - debut + 1))
        self.end_headers()
        self._reste = fin - debut + 1
        return f

    def copyfile(self, source, sortie):
        reste = getattr(self, "_reste", None)
        if reste is None:
            return super().copyfile(source, sortie)
        while reste > 0:
            bloc = source.read(min(65536, reste))
            if not bloc:
                break
            sortie.write(bloc)
            reste -= len(bloc)
        self._reste = None

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    print(f"Portfolio servi sur http://{'localhost' if ADRESSE == '127.0.0.1' else ADRESSE}:{PORT}  (Ctrl+C pour arrêter)")
    ThreadingHTTPServer((ADRESSE, PORT), Gestionnaire).serve_forever()
