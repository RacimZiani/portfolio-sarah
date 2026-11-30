"""
Configuration des éléments de chaque page.

Chaque élément regroupe une ou plusieurs « unités » du PDF (numéros visibles
sur les planches de contrôle : « 5 » = bloc n°5, « 6.1 » = 2e zone de texte du
bloc n°6). L'ordre de superposition d'origine est conservé.

Options d'un élément :
  hv       comportement au survol / toucher (voir style.css : .hv-xxx)
  entree   animation d'apparition quand la page arrive à l'écran
  d        rang dans la cascade d'apparition (délai)
  anim     animation continue
  lien     URL ou ancre (#p3…) → l'élément devient un lien
  zoom     nom de l'image du PDF à afficher en grand (visionneuse)
  label    texte accessible (lecteurs d'écran)
  origine  point fixe (coordonnées page 1440×810) pour rotation / balancier
  unclip   retire le recadrage Canva (pour pouvoir faire tourner l'élément)
  couches  découpe explicite de l'élément en sous-calques (classe CSS propre)
  special  traitement dédié (lecteur audio de la page 10)

Pour les transitions entre pages :
  groupe   éléments qui se déplacent ensemble (ex. un texte et son papier)
  partage  objet « persistant » : s'il existe sur la page suivante, il glisse
           d'une page à l'autre au lieu de partir (les rubriques le sont d'office)
  roule    l'élément roule (rotation) en se déplaçant, comme un disque
  extrait  (artiste, titre, album) : extrait de 30 s joué au survol (aperçu officiel Apple)
"""

FOND_PAGE = "#346137"          # vert des pages (0.2039, 0.3804, 0.2157)

LIENS = {
    "youtube": "https://www.youtube.com/@superst4rkids",
    "instagram": "https://www.instagram.com/superst4rkids/",
    "linktree": "https://linktr.ee/vibessofrnb",
    "spotify": "https://open.spotify.com/show/0u4HIVadG0FqbqMF8eBSLQ",
    "tel": "tel:+33656787247",
    "whatsapp": "https://wa.me/33656787247",
    "mail": "mailto:sarahcamra12@gmail.com",
}


def E(id, u=None, **kw):
    d = {"id": id, "u": u or []}
    d.update(kw)
    return d


def C(u, **kw):
    d = {"u": u}
    d.update(kw)
    return d


PAGES = {
    1: dict(titre="Portfolio — Sarah Camara", elements=[
        E("polaroid", ["2", "3"], hv="tilt", entree="drop", d=3),
        E("etoiles", ["4"], anim="scintille", entree="pop", d=4),
        E("vinyle", ["5"], unclip=True, anim="tourne", entree="roule", d=0, roule=True),
        E("titre", ["6.0"], entree="up", d=1),
        E("nom", ["6.1"], entree="up", d=2),
    ]),
    2: dict(titre="Sommaire", elements=[
        E("papier-1", ["2"]),
        E("cassette", ["3"], hv="wiggle", entree="pop", d=3),
        E("papier-2", ["4"]),
        E("titre", ["5.0"]),
        E("lien-1", ["5.1"], lien="#p3", hv="glisse", entree="left", d=1, label="1 - Qui suis-je ?"),
        E("lien-2", ["5.2"], lien="#p5", hv="glisse", entree="left", d=2, label="2 - Mon parcours"),
        E("lien-4", ["5.3"], lien="#p7", hv="glisse", entree="left", d=4, label="4 - Mes projets"),
        E("lien-3", ["5.4"], lien="#p6", hv="glisse", entree="left", d=3, label="3 - Mes compétences"),
        E("lien-5", ["5.5"], lien="#p11", hv="glisse", entree="left", d=5, label="5 - Contact"),
    ]),
    3: dict(titre="1 - Qui suis-je ?", elements=[
        E("papier", ["2"], groupe="note"),
        E("appareil", ["3", "4"], hv="flash", label="Appareil photo : déclencher le flash"),
        E("pochette-5", ["5"], hv="pochette", entree="deal", d=1, extrait=("D'Angelo", "Brown Sugar", "Brown Sugar")),
        E("pochette-6", ["6"], hv="pochette", entree="deal", d=2, extrait=("Janet Jackson", "I Get Lonely", "The Velvet Rope")),
        E("pochette-7", ["7"], hv="pochette", entree="deal", d=4,
          extrait=("Aaliyah", "At Your Best (You Are Love)", "Age Ain't Nothing But a Number")),
        E("pochette-8", ["8"], hv="pochette", entree="deal", d=3, extrait=("Teddy Pendergrass", "Turn Off the Lights", "Teddy")),
        E("pochette-9", ["9"], hv="pochette", entree="deal", d=6, extrait=("Kut Klose", "I Like", "Surrender")),
        E("pochette-10", ["10"], hv="pochette", entree="deal", d=5, extrait=("Mary J. Blige", "My Life", "My Life")),
        E("pochette-11", ["11"], hv="pochette", entree="deal", d=0, extrait=("Jodeci", "Cry for You", "Diary of a Mad Band")),
        E("fleche", ["12"], entree="trace", d=4),
        E("texte", ["13.0"], groupe="note"),
        E("rubrique", ["13.1"]),
    ]),
    4: dict(titre="Mes inspirations", elements=[
        E("janet", ["2"], hv="sticker", entree="pop", d=1, groupe="janet"),
        E("issa", ["3"], hv="sticker", entree="pop", d=2, groupe="issa"),
        E("aaliyah", ["4"], hv="sticker", entree="pop", d=3, groupe="aaliyah"),
        E("neefa", ["5"], hv="sticker", entree="pop", d=4, groupe="neefa"),
        E("foxy", ["6"], hv="sticker", entree="pop", d=5, groupe="foxy"),
        E("bandeau", ["7"], groupe="bandeau"),
        E("pince", ["8"], hv="wiggle", origine=(1040, 40), groupe="bandeau"),
        E("titre", ["9.0"], groupe="bandeau"),
        E("nom-janet", ["9.1"], groupe="janet"),
        E("nom-issa", ["9.2"], groupe="issa"),
        E("nom-aaliyah", ["9.3"], groupe="aaliyah"),
        E("nom-neefa", ["9.4"], groupe="neefa"),
        E("nom-foxy", ["9.5"], groupe="foxy"),
        E("rubrique", ["9.6"]),
    ]),
    5: dict(titre="2 - Mon parcours", elements=[
        E("disque-2024", couches=[C(["2"]), C(["6.0"]), C(["8"], cls="noeud")], hv="carte", entree="drop", d=1,
          origine=(420, 330)),
        E("disque-2025", couches=[C(["3"]), C(["6.1"]), C(["7"], cls="noeud")], hv="carte", entree="drop", d=2,
          origine=(925, 40)),
        E("disque-2026", couches=[C(["4"]), C(["9.1"]), C(["5"], cls="noeud")], hv="carte", entree="drop", d=3,
          origine=(1340, 385)),
        E("rubrique", ["9.0"]),
    ]),
    6: dict(titre="3 - Mes compétences", elements=[
        E("sac", ["2", "10"], hv="balance", origine=(612, 246)),
        E("telephone", couches=[
            C(["3"]), C(["9"]), C(["11", "12", "13", "14"]),
            C(["17"], cls="etoile", d=1), C(["21"], cls="etoile", d=2),
            C(["23"], cls="etoile", d=3), C(["20"], cls="etoile", d=4), C(["19"], cls="etoile", d=5),
            C(["16"], cls="etoile", d=6), C(["15"], cls="etoile", d=7), C(["18"], cls="etoile", d=8),
            C(["22"], cls="etoile", d=9),
            C(["24"]),
        ], entree="right", d=2),
        E("bulle-polyvalence", ["4", "26.5"], hv="bulle", entree="bulle", d=3, origine=(668, 322)),
        E("bulle-gestion", ["5", "26.6"], hv="bulle", entree="bulle", d=4, origine=(724, 414)),
        E("bulle-curiosite", ["6", "26.3"], hv="bulle", entree="bulle", d=5, origine=(500, 578)),
        E("bulle-redaction", ["7", "26.1"], hv="bulle", entree="bulle", d=1, origine=(424, 230)),
        E("bulle-equipe", ["8", "26.2"], hv="bulle", entree="bulle", d=2, origine=(476, 414)),
        E("epingle", ["25"], hv="wiggle", origine=(1272, 185)),
        E("rubrique", ["26.0"]),
        # « 26.4 » : second « Curiosité » vert sur vert, invisible dans le PDF → ignoré
    ]),
    7: dict(titre="4 - Mes projets : Superstar", elements=[
        E("youtube", ["2", "4"], lien="youtube", hv="ecran", entree="left", d=1,
          label="Chaîne YouTube Superstar Kids (@superst4rkids)"),
        E("etiquette", ["3", "5", "9.1"], unclip=True, hv="balance", entree="balance", d=0, origine=(520, 0)),
        E("instagram", ["6", "7"], lien="instagram", hv="ecran", entree="right", d=2,
          label="Instagram Superstar Kids (@superst4rkids)"),
        E("logo", ["8"], hv="brille", entree="pop", d=3),
        E("rubrique", ["9.0"]),
    ]),
    8: dict(titre="4 - Mes projets : affiches", elements=[
        E("affiche-runway", ["2"], zoom="X4", hv="affiche", entree="left", d=1,
          label="Agrandir l'affiche « Workshop Runway 101 »"),
        E("affiche-practice", ["3"], zoom="X6", hv="affiche", entree="pop", d=2,
          label="Agrandir l'affiche « Super Practice »"),
        E("telephone", ["4", "5"], zoom="X7", hv="affiche", entree="right", d=3, partage="telephone",
          label="Agrandir la publication « S.T.A.R. Workshop »"),
        E("etoiles", ["6"], anim="scintille", entree="pop", d=4),
        E("rubrique", ["7.0"]),
        E("insta", ["7.1"], lien="instagram", hv="lien", label="Instagram @superst4rkids"),
    ]),
    9: dict(titre="4 - Mes projets : VibesofRnB", elements=[
        E("etiquette", ["2", "3", "4"], unclip=True, hv="balance", entree="balance", d=0, origine=(527, 0)),
        E("telephone", couches=[C(["5"], cls="ecran-capture"), C(["6"], cls="cadre")], lien="linktree", hv="ecran",
          entree="left", d=1, label="Ouvrir le Linktree de VibesofRnB", partage="telephone"),
        E("logo", ["7"], lien="spotify", hv="disque", entree="roule-d", d=2, label="Écouter VibesofRnB sur Spotify",
          partage="disque", roule=True),
        E("polaroid", ["8", "9", "10"], hv="tilt", entree="drop", d=3),
        E("rubrique", ["11.0"]),
        E("lien", ["11.1"], lien="linktree", hv="lien", label="Ouvrir le Linktree de VibesofRnB"),
    ]),
    10: dict(titre="4 - Mes projets : extraits radio", elements=[
        E("cd", ["2"], special="cd"),
        E("onde", ["3"], special="onde"),
        E("notes", ["4"], anim="notes"),
        E("lecteur", ["5"], special="lecteur"),
        E("lapin", ["6"], hv="coucou", origine=(1440, 330)),
        E("bulle", ["7", "11.2"], entree="pop", d=2, origine=(1300, 230)),
        E("coeurs", ["8"], anim="coeurs"),
        E("qr", ["9"], special="qr", label="Écouter les extraits radio"),
        E("fleche", ["10"], anim="pointe"),
        E("rubrique", ["11.0"]),
        E("extraits", ["11.1"]),
        E("scanne", ["11.3"]),
    ]),
    11: dict(titre="5 - Contact", elements=[
        E("whatsapp", ["2"], lien="whatsapp", hv="lien", entree="pop", d=1, label="WhatsApp", groupe="tel"),
        E("mail", ["3"], lien="mail", hv="lien", entree="pop", d=2, label="Envoyer un e-mail", groupe="mail"),
        E("spotify", ["4"], lien="spotify", hv="lien", entree="pop", d=3, label="VibesofRnB sur Spotify", groupe="spotify"),
        E("pochette", ["5"], unclip=True, hv="sortie"),
        E("deco", ["6"], hv="wiggle", entree="pop", d=4),
        E("rubrique", ["7.0"]),
        E("tel", ["7.1"], lien="tel", hv="lien", label="Appeler le +33 6 56 78 72 47", groupe="tel"),
        E("email", ["7.2"], lien="mail", hv="lien", label="sarahcamra12@gmail.com", groupe="mail"),
        E("vibes", ["7.3"], lien="spotify", hv="lien", label="VibesofRnB sur Spotify", groupe="spotify"),
    ]),
}
