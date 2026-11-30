# Consignes pour Claude — portfolio de Sarah Camara

Site web tiré d'un PDF Canva de 11 pages 16:9 (`portfolio sarah 2026.pdf`). Lire aussi `README.md`.

## Règles du projet

- **Au repos, chaque page doit être identique au PDF**, sur tous les écrans. Les interactions
  (survols, animations, transitions) ne changent l'apparence que pendant qu'elles se jouent.
- Lecture **une page à la fois**, pas de défilement vertical. Pas de look « présentation web ».
- Ne jamais écrire de clé ou de jeton dans un fichier suivi par Git. Les accès Cloudflare sont
  dans `.env` (ignoré) : `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`.
- Le dépôt GitHub (public) est en lecture seule pour Sarah : on publie avec
  `npx wrangler pages deploy`, sans `git push`. Committer localement reste utile pour l'historique.
- Avant de publier, tester dans un vrai moteur Chromium **et** WebKit (Safari/iPhone), au minimum
  la page modifiée, la navigation et l'audio, et vérifier qu'il n'y a pas d'erreur dans la console.

## Comment le site est fabriqué

`_outils/construire_site.py` découpe le PDF en calques : chaque bloc `q … Q` de profondeur 2 du
flux Canva est un élément, chaque sous-bloc de profondeur 3 une zone de texte (`pdfcalques.py`).
Chaque calque est rendu seul (texte et vecteurs en SVG, images en WebP 1x/2x) puis replacé en
pourcentage dans `site/index.html`. Le script contrôle aussi la fidélité au PDF (écarts affichés).

- `_outils/config_pages.py` décrit les éléments de chaque page : unités du PDF regroupées, survol
  (`hv`), lien, zoom, animation, comportement en transition (`groupe`, `partage`, `roule`),
  morceau de la page 3 (`extrait`). Les numéros d'unités se lisent sur les planches de
  `_outils/analyse_calques.py`.
- `site/index.html`, les images et `site/assets/linktree.json` sont **générés** : ne pas les
  modifier à la main, modifier la config ou le script puis relancer la génération.
- `site/assets/style.css` et `site/assets/app.js` sont **écrits à la main**.
- La génération ajoute `?v=<empreinte>` à chaque fichier appelé par la page : relancer la
  génération après toute modification de `style.css` ou `app.js`, sinon les navigateurs
  garderont l'ancienne version (cache de 24 h, voir `site/_headers`).

Commandes (depuis la racine, environnement Python 3.12 de `_outils/requirements.txt`, `ffmpeg`) :

```bash
.venv/bin/python _outils/construire_site.py                         # régénère site/ (≈ 20 s grâce au cache)
.venv/bin/python _outils/construire_site.py "" "" "" _controle      # + images d'écart avec le PDF
.venv/bin/python _outils/analyse_calques.py "portfolio sarah 2026.pdf" _analyse   # planches numérotées
python3 _outils/serveur_local.py site 8765                          # aperçu sur http://localhost:8765
npx wrangler pages deploy                                           # publication Cloudflare (lit .env)
```

## Pièges connus

- **Audio et Safari** : Safari exige des réponses partielles (Range, code 206). Cloudflare Pages
  ne les fait pas pour les fichiers statiques : `functions/assets/audio/[nom].js` s'en charge.
  En local, `serveur_local.py` aussi (pas `python -m http.server`).
- **Son et navigateurs** : aucun son n'est permis avant un premier geste sur la page. L'audio de
  la page 10 est lancé dans le geste qui mène à la page ; les extraits de la page 3 passent par un
  lecteur « déverrouillé » au premier clic (silence), sinon un ▶ invite à cliquer.
- **Extraits de la page 3** : aperçus officiels Apple (API iTunes Search), lus depuis les serveurs
  d'Apple, jamais copiés dans le site. Résolus à la génération par `_outils/extraits.py` (cache
  `.cache-extraits.json`). Apple refuse les requêtes venant de Cloudflare (403) : si un lien expire,
  c'est le navigateur du visiteur qui en redemande un à Apple (CORS autorisé).
- **Linktree** : `functions/api/linktree.js` (en ligne) et `_outils/linktree.py` (copie de secours,
  serveur local) lisent `__NEXT_DATA__` de linktr.ee. Linktree change parfois sa structure (la liste
  est passée de `account.links` à `pageProps.links`) : si les liens disparaissent, regarder là.
- **Rendu MuPDF** : les pixmaps avec alpha sont prémultipliées ; toujours passer par `vers_pil()`.
- L'adresse `portfolio-sarah.pages.dev` était prise : le projet Cloudflare est servi sur
  `portfolio-sarah-2oy.pages.dev`.
