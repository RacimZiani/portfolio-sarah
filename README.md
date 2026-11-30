# Portfolio de Sarah Camara — site web

Le portfolio PDF (fait sur Canva) transformé en site interactif, identique au PDF sur tous les écrans.

- **Site en ligne** : https://portfolio-sarah-2oy.pages.dev (Cloudflare Pages, projet `portfolio-sarah`)
- **Code** : https://github.com/RacimZiani/portfolio-sarah (public, en lecture seule)

## Ce que fait le site

- Une page à la fois, comme le PDF. On tourne les pages en glissant (doigt, souris, trackpad),
  à la molette, au clavier (flèches, Espace), avec les flèches et les points de la barre du bas,
  ou par le sommaire. La transition suit le geste.
- Le bouton en bas à gauche (icône en grille) ouvre la vue de toutes les pages.
- Page 3 : survoler une pochette joue 30 s du morceau (au doigt : toucher la pochette).
- Page 9 : le téléphone (ou l'adresse linktr.ee) ouvre le Linktree à jour.
- Page 10 : les extraits radio démarrent en arrivant sur la page ; les boutons dessinés fonctionnent.
- L'adresse suit la page (`#p5`…) : on peut envoyer un lien vers une page précise.

## Contenu du dossier

| Élément | Rôle |
|---|---|
| `portfolio sarah 2026.pdf` | Le PDF d'origine (Canva) : la source de tout le site |
| `site/` | Le site publié (généré, sauf `style.css` et `app.js`) |
| `site/assets/style.css`, `site/assets/app.js` | Apparence et interactions, écrits à la main |
| `functions/` | Deux petites fonctions Cloudflare : Linktree à jour, audio lisible par Safari |
| `_outils/` | Les scripts qui fabriquent `site/` à partir du PDF |
| `_outils/config_pages.py` | Ce que fait chaque élément de chaque page (liens, animations, morceaux de la page 3…) |
| `CLAUDE.md` | Les consignes pour Claude (lues automatiquement par Claude Code) |

## Première installation (sur un nouvel ordinateur)

Il faut `git` et Node.js (pour `npx`). Pour régénérer le site depuis le PDF, il faut aussi
Python 3.12 et `ffmpeg`.

1. **Récupérer le projet** (dépôt public, aucun compte GitHub nécessaire) :
   ```bash
   git clone https://github.com/RacimZiani/portfolio-sarah.git
   cd portfolio-sarah
   ```
2. **Donner l'accès Cloudflare** : créer à la racine du projet un fichier `.env`
   (ignoré par Git, jamais publié) avec la clé et l'identifiant de compte fournis en privé :
   ```
   CLOUDFLARE_API_TOKEN=la-cle-cloudflare-fournie
   CLOUDFLARE_ACCOUNT_ID=identifiant-de-compte-fourni
   ```
3. **Pour régénérer le site** (seulement si le PDF change) :
   ```bash
   python3.12 -m venv .venv && .venv/bin/pip install -r _outils/requirements.txt
   ```

Le plus simple : ouvrir le dossier avec Claude Code et lui demander ce qu'on veut changer.
Il trouvera tout ce qu'il faut savoir dans `CLAUDE.md`.

## Voir le site en local

```bash
python3 _outils/serveur_local.py site 8765            # puis ouvrir http://localhost:8765
python3 _outils/serveur_local.py site 8765 0.0.0.0    # pour tester sur un téléphone (même Wi-Fi)
```

Ne pas ouvrir `index.html` par double-clic ni utiliser `python -m http.server` :
`serveur_local.py` gère l'audio pour Safari et sert aussi le Linktree à jour.

## Modifier le portfolio

- **Le contenu** (textes, images, mise en page) : modifier le design dans Canva, exporter le PDF,
  remplacer `portfolio sarah 2026.pdf`, puis régénérer :
  ```bash
  .venv/bin/python _outils/construire_site.py
  ```
  Si des éléments ont été ajoutés, retirés ou déplacés dans Canva, les numéros d'éléments de
  `_outils/config_pages.py` sont à revérifier (planches numérotées :
  `.venv/bin/python _outils/analyse_calques.py "portfolio sarah 2026.pdf" _analyse`).
- **Les interactions** : `_outils/config_pages.py` (liens, morceaux de la page 3…),
  `site/assets/style.css` et `site/assets/app.js`.

## Publier

```bash
npx wrangler pages deploy        # publie site/ et functions/ sur Cloudflare (lit la clé dans .env)
```

C'est la seule étape nécessaire : le site en ligne est mis à jour directement.
Le dépôt GitHub est en lecture seule (seul son propriétaire peut y envoyer des modifications) ;
garder son dossier local comme copie de travail. Pour conserver l'historique de ses propres
modifications en ligne, il suffit de créer un compte GitHub gratuit et d'y faire sa copie (fork).
