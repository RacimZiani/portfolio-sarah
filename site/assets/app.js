/* Portfolio — Sarah Camara : lecture page par page, transitions, audio */
(() => {
  "use strict";
  const doc = document;
  const racine = doc.documentElement;
  const mouvementReduit = matchMedia("(prefers-reduced-motion: reduce)").matches;
  window.__portfolioOK = true;

  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const lisse = (a, b, t) => { const x = clamp((t - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
  const easeInOut = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
  const easeOut = (t) => 1 - Math.pow(1 - t, 3);

  const scene = doc.querySelector(".scene");
  const pages = [...scene.querySelectorAll(".page")];
  const N = pages.length;
  const nav = doc.querySelector(".nav");

  /* ---------------------------------------------------------------------
     1. Survol au doigt (écrans tactiles) et animations jouées en entier
     --------------------------------------------------------------------- */
  let dernierPointeur = "mouse";
  doc.addEventListener("pointerdown", (e) => { dernierPointeur = e.pointerType || "mouse"; },
    { capture: true, passive: true });

  let elTouche = null;
  let minuterieTouche = 0;
  doc.addEventListener("click", (e) => {
    if (dernierPointeur !== "touch") return;
    const hit = e.target.closest(".hit");
    const el = hit && hit.closest(".el");
    if (elTouche && elTouche !== el) elTouche.classList.remove("touche");
    if (!el) return;
    el.classList.add("touche");
    elTouche = el;
    clearTimeout(minuterieTouche);
    minuterieTouche = setTimeout(() => el.classList.remove("touche"), 1800);
  });

  const jouer = (el) => { if (!el.classList.contains("joue")) el.classList.add("joue"); };
  doc.addEventListener("animationend", (e) => {
    if (!e.target.classList || !e.target.classList.contains("vis")) return;
    const el = e.target.parentElement;
    if (el && el.classList.contains("joue")) el.classList.remove("joue");
  });
  for (const el of doc.querySelectorAll(".hv-wiggle, .hv-balance, .hv-coucou")) {
    const hit = el.querySelector(".hit");
    if (!hit) continue;
    hit.addEventListener("pointerenter", (e) => { if (e.pointerType === "mouse" && !trans) jouer(el); });
    hit.addEventListener("click", () => jouer(el));
  }

  /* ---------------------------------------------------------------------
     2. Appareil photo : flash
     --------------------------------------------------------------------- */
  const relancer = (noeud, classe) => {
    noeud.classList.remove(classe);
    void noeud.offsetWidth;
    noeud.classList.add(classe);
  };
  doc.querySelectorAll('[data-action="flash"]').forEach((b) => b.addEventListener("click", () => {
    const page = b.closest(".page");
    const flash = page && page.querySelector(".flash");
    if (flash && !mouvementReduit) relancer(flash, "go");
    relancer(b.closest(".el"), "clic");
  }));

  /* ---------------------------------------------------------------------
     3. Visionneuse (affiches en grand)
     --------------------------------------------------------------------- */
  const vis = doc.querySelector(".visionneuse");
  const apercu = doc.querySelector(".apercu");
  const lt = doc.querySelector(".linktree");
  const modalOuvert = () => !vis.hidden || !apercu.hidden || !lt.hidden;
  const visImg = vis.querySelector("img");
  let retourFocus = null;
  function ouvrirVisionneuse(bouton) {
    retourFocus = bouton;
    visImg.src = bouton.dataset.zoom;
    visImg.alt = (bouton.getAttribute("aria-label") || "").replace(/^Agrandir /, "");
    vis.hidden = false;
    requestAnimationFrame(() => requestAnimationFrame(() => vis.classList.add("ouverte")));
    vis.querySelector(".vis-x").focus({ preventScroll: true });
  }
  function fermerVisionneuse() {
    if (vis.hidden) return;
    vis.classList.remove("ouverte");
    setTimeout(() => { vis.hidden = true; visImg.removeAttribute("src"); }, 260);
    if (retourFocus) retourFocus.focus({ preventScroll: true });
  }
  doc.addEventListener("click", (e) => {
    const z = e.target.closest("[data-zoom]");
    if (z) ouvrirVisionneuse(z);
  });
  vis.addEventListener("click", fermerVisionneuse);

  /* ---------------------------------------------------------------------
     4. Lecteur audio (page 10)
     --------------------------------------------------------------------- */
  const audio = doc.getElementById("audio");
  const p10 = doc.getElementById("p10");
  const P10 = pages.indexOf(p10);
  const lecteur = p10.querySelector(".sp-lecteur");
  const curseur = lecteur.querySelector(".curseur");
  const barreDessin = lecteur.querySelector(".bt-barre");
  const barres = [...p10.querySelectorAll(".sp-onde i")];
  const mini = doc.querySelector(".mini");
  const miniBarre = mini.querySelector(".mini-barre");
  const miniProg = miniBarre.querySelector("i");
  const miniTemps = mini.querySelector(".mini-temps");
  const miniPP = mini.querySelector(".mini-pp");

  const duree = () => (isFinite(audio.duration) && audio.duration > 0 ? audio.duration : parseFloat(audio.dataset.duree) || 1);
  const fmt = (s) => {
    s = Math.max(0, Math.floor(s));
    return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0");
  };
  // le volume n'est pas réglable sur iPhone/iPad : on le détecte pour les fondus
  const volumeReglable = (() => {
    try { const a = new Audio(); a.volume = 0.5; return Math.abs(a.volume - 0.5) < 0.01; } catch (_) { return false; }
  })();
  const regleVolume = (v) => { if (volumeReglable) audio.volume = clamp(v, 0, 1); };

  // trajet du curseur sur la ligne dessinée (coordonnées en % de l'élément)
  const trajet = lecteur.dataset.trajet.split(";").map((s) => s.split(",").map(parseFloat));
  const repos = lecteur.dataset.repos.split(",").map(parseFloat);
  const cdx = parseFloat(lecteur.dataset.cdx);
  const cdy = parseFloat(lecteur.dataset.cdy);
  const xa = trajet[0][0];
  const xb = trajet[trajet.length - 1][0];

  function placerCurseur(p) {
    let x;
    let y;
    if (p == null) {
      [x, y] = repos;
    } else {
      x = xa + (xb - xa) * clamp(p, 0, 1);
      let i = 1;
      while (i < trajet.length - 1 && trajet[i][0] < x) i++;
      const [x0, y0] = trajet[i - 1];
      const [x1, y1] = trajet[i];
      y = y0 + (y1 - y0) * ((x - x0) / (x1 - x0 || 1));
    }
    curseur.style.left = (x - cdx) + "%";
    curseur.style.top = (y - cdy) + "%";
  }

  // hauteur de repos et largeur de chaque barre (px design), pour doser l'animation
  const hRepos = barres.map((b) => parseFloat(b.dataset.h));
  const largeurBarre = barres.map((b) => parseFloat(b.dataset.w));
  // chaque barre écoute une bande de fréquences différente (ordre mélangé fixe)
  const ORDRE = [2, 9, 4, 14, 1, 19, 7, 11, 3, 16, 6, 21, 0, 12, 8, 17, 5, 13, 10, 20, 15, 22, 18, 23];

  let spectre = null;
  function chargerSpectre() {
    if (spectre || !window.SPECTRE) return;
    const bin = atob(window.SPECTRE.data);
    spectre = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) spectre[i] = bin.charCodeAt(i);
  }

  let actif = false;          // lecture démarrée (lecture ou pause)
  let boucle = 0;
  const lissage = new Float32Array(24);
  let positionEnAttente = null;

  function majProgression() {
    const t = positionEnAttente != null ? positionEnAttente : audio.currentTime;
    const d = duree();
    const p = t / d;
    if (actif) placerCurseur(p);
    miniProg.style.width = (p * 100).toFixed(2) + "%";
    miniTemps.textContent = fmt(t) + " / " + fmt(d);
    const pc = Math.round(p * 100);
    for (const b of [miniBarre, barreDessin]) {
      b.setAttribute("aria-valuenow", pc);
      b.setAttribute("aria-valuetext", fmt(t));
    }
  }

  function animer() {
    boucle = 0;
    if (audio.paused) return;
    majProgression();
    if (spectre && !mouvementReduit) {
      const S = window.SPECTRE;
      const f = audio.currentTime * S.fps;
      const i0 = Math.min(Math.floor(f), spectre.length / S.bandes - 2);
      const fr = f - i0;
      let somme = 0;
      let basse = 0;
      for (let k = 0; k < S.bandes; k++) {
        const v = (spectre[i0 * S.bandes + k] * (1 - fr) + spectre[(i0 + 1) * S.bandes + k] * fr) / 255;
        lissage[k] = v > lissage[k] ? v : lissage[k] * 0.82 + v * 0.18;
        somme += lissage[k];
        if (k < 4) basse += lissage[k];
      }
      barres.forEach((b, i) => {
        const v = lissage[ORDRE[i % ORDRE.length]];
        const h0 = hRepos[i];
        let h;
        if (h0 > 200) h = h0 * (0.86 + 0.18 * v);                   // les deux grandes barres de fin
        else h = Math.min(Math.max(h0 * 1.2, 112), h0 * (0.4 + 0.85 * v) + 72 * v);
        h = Math.max(h, largeurBarre[i]);
        b.style.setProperty("--k", (h / h0).toFixed(3));
      });
      p10.style.setProperty("--e", (somme / S.bandes).toFixed(3));
      p10.style.setProperty("--b", (basse / 4).toFixed(3));
    }
    boucle = requestAnimationFrame(animer);
  }

  function reposVisuels() {
    barres.forEach((b) => b.style.removeProperty("--k"));
    p10.style.removeProperty("--e");
    p10.style.removeProperty("--b");
    lissage.fill(0);
  }

  function afficherMini(oui) {
    if (oui) {
      mini.hidden = false;
      requestAnimationFrame(() => mini.classList.add("visible"));
    } else {
      mini.classList.remove("visible");
      setTimeout(() => { if (!mini.classList.contains("visible")) mini.hidden = true; }, 500);
    }
  }

  function lire() {
    chargerSpectre();
    const pr = audio.play();
    if (pr && pr.catch) {
      pr.catch(() => {
        // lecture refusée par le navigateur (aucun clic encore) : on invite à cliquer
        p10.classList.add("audio-bloque");
        regleVolume(1);
      });
    }
  }
  function pause() { audio.pause(); }
  function basculer() { (audio.paused ? lire : pause)(); }
  function arreter() {
    audio.pause();
    audio.currentTime = 0;
    actif = false;
    p10.classList.remove("lecture-active", "en-lecture");
    lecteur.querySelectorAll(".bt.actif").forEach((b) => b.classList.remove("actif"));
    placerCurseur(null);
    reposVisuels();
    majProgression();
  }
  // l'audio n'est chargé qu'au premier usage (preload="none") : un déplacement
  // demandé avant le chargement est appliqué dès que la durée est connue
  function aller(t) {
    t = clamp(t, 0, duree() - 0.05);
    if (audio.readyState < 1) {
      positionEnAttente = t;
      audio.preload = "auto";
      audio.load();
    } else {
      audio.currentTime = t;
    }
    majProgression();
  }
  audio.addEventListener("loadedmetadata", () => {
    if (positionEnAttente != null) {
      audio.currentTime = positionEnAttente;
      positionEnAttente = null;
    }
    majProgression();
  });

  audio.addEventListener("play", () => {
    actif = true;
    p10.classList.add("lecture-active", "en-lecture", "deja-lu");
    p10.classList.remove("audio-bloque");
    mini.classList.add("joue");
    miniPP.setAttribute("aria-label", "Pause");
    lecteur.querySelector('[data-action="pause"]').classList.remove("actif");
    afficherMini(true);
    if (!boucle) boucle = requestAnimationFrame(animer);
  });
  audio.addEventListener("pause", () => {
    p10.classList.remove("en-lecture");
    mini.classList.remove("joue");
    miniPP.setAttribute("aria-label", "Lecture");
    if (actif) lecteur.querySelector('[data-action="pause"]').classList.add("actif");
    reposVisuels();
    majProgression();
  });
  audio.addEventListener("ended", arreter);
  audio.addEventListener("timeupdate", () => { if (audio.paused) majProgression(); });

  const actions = {
    lecture: lire,
    pause,
    stop: arreter,
    bascule: basculer,
    recul: () => { aller(audio.currentTime - 10); if (audio.paused && !actif) lire(); },
    avance: () => { aller(audio.currentTime + 10); if (audio.paused && !actif) lire(); },
    fermer: () => { arreter(); afficherMini(false); },
  };
  doc.addEventListener("click", (e) => {
    const b = e.target.closest("[data-action]");
    if (!b || b.dataset.action === "flash") return;
    const a = b.dataset.action;
    if (a === "lecture" && b.classList.contains("hit")) { basculer(); return; }   // QR code / CD
    if (actions[a]) actions[a]();
  });

  // barres de progression (dessinée et mini-lecteur) : clic, glisser, clavier
  function brancherBarre(el, marge) {
    const posVers = (e) => {
      const r = el.getBoundingClientRect();
      const fr = (e.clientX - r.left) / r.width;
      return clamp((fr - marge) / (1 - 2 * marge), 0, 1);
    };
    let glisse = false;
    el.addEventListener("pointerdown", (e) => {
      e.stopPropagation();
      glisse = true;
      el.setPointerCapture(e.pointerId);
      lecteur.classList.add("glisse");
      if (!actif) { actif = true; p10.classList.add("lecture-active", "deja-lu"); afficherMini(true); }
      aller(posVers(e) * duree());
    });
    el.addEventListener("pointermove", (e) => { if (glisse) aller(posVers(e) * duree()); });
    const fin = () => {
      if (!glisse) return;
      glisse = false;
      lecteur.classList.remove("glisse");
      if (audio.paused) lire();
    };
    el.addEventListener("pointerup", fin);
    el.addEventListener("pointercancel", fin);
    el.addEventListener("keydown", (e) => {
      const pas = { ArrowRight: 5, ArrowUp: 5, ArrowLeft: -5, ArrowDown: -5, PageUp: 15, PageDown: -15 }[e.key];
      if (pas) { e.preventDefault(); e.stopPropagation(); if (!actif) lire(); aller(audio.currentTime + pas); }
      if (e.key === "Home") { e.preventDefault(); e.stopPropagation(); aller(0); }
      if (e.key === "End") { e.preventDefault(); e.stopPropagation(); aller(duree() - 1); }
      if (e.key === " " || e.key === "Enter") { e.preventDefault(); e.stopPropagation(); basculer(); }
    });
  }
  brancherBarre(barreDessin, parseFloat(barreDessin.dataset.marge) || 0);
  brancherBarre(miniBarre, 0);

  // commandes système (écran verrouillé, casque…)
  if ("mediaSession" in navigator) {
    try {
      navigator.mediaSession.metadata = new MediaMetadata({
        title: "Extraits radio",
        artist: "Sarah Camara",
        album: "VibesofRnB",
        artwork: [{ src: new URL("assets/apple-touch-icon.png", location.href).href, sizes: "180x180", type: "image/png" }],
      });
      navigator.mediaSession.setActionHandler("play", lire);
      navigator.mediaSession.setActionHandler("pause", pause);
      navigator.mediaSession.setActionHandler("stop", actions.fermer);
      navigator.mediaSession.setActionHandler("seekbackward", actions.recul);
      navigator.mediaSession.setActionHandler("seekforward", actions.avance);
    } catch (_) { /* prise en charge partielle */ }
  }

  // Arrivée sur la page 10 : la musique démarre avec la transition (fondu).
  // Appelée dans le geste de l'utilisateur (clic, touche, glisser) : c'est ce
  // qui autorise la lecture automatique dans les navigateurs.
  function audioEntree() {
    if (!audio.paused) return;
    if (audio.ended || audio.currentTime >= duree() - 0.4) audio.currentTime = 0;
    regleVolume(0);
    lire();
  }

  /* ---------------------------------------------------------------------
     5. Pages et transitions
     --------------------------------------------------------------------- */
  let courant = 0;
  let trans = null;              // transition en cours
  let jetonAmorti = 0;           // pour interrompre un balancement en cours

  const navNum = nav.querySelector(".nav-etat b");
  const navTitre = nav.querySelector(".nav-titre");
  const navCurseur = nav.querySelector(".nav-curseur");
  const btPrec = nav.querySelector(".nav-prec");
  const btSuiv = nav.querySelector(".nav-suiv");
  const points = [...nav.querySelectorAll("[data-aller]")];

  const annonce = doc.getElementById("annonce");
  function majNav(i) {
    navNum.textContent = i + 1;
    navTitre.textContent = pages[i].dataset.titre;
    btPrec.disabled = i === 0;
    btSuiv.disabled = i === N - 1;
    points.forEach((p, k) => (k === i ? p.setAttribute("aria-current", "page") : p.removeAttribute("aria-current")));
    navCurseur.style.setProperty("--i", i);
    if (annonce && majNav.deja) annonce.textContent = "Page " + (i + 1) + " sur " + N + " : " + pages[i].dataset.titre;
    majNav.deja = true;
    try { history.replaceState(null, "", "#p" + (i + 1)); } catch (_) { /* fichier local */ }
  }

  function preparer(i) {
    for (const k of [i - 1, i, i + 1, i + 2]) if (k >= 0 && k < N) pages[k].classList.add("prete");
    precharger();
  }

  function rectDans(node, page) {
    const r = node.getBoundingClientRect();
    const pr = page.getBoundingClientRect();
    return { x: r.left - pr.left, y: r.top - pr.top, w: r.width, h: r.height };
  }

  // éléments d'une page, avec leur « profondeur » (ordre de superposition) :
  // plus un objet est haut dans la pile, plus il se déplace vite (parallaxe)
  function mesurer(page) {
    const els = [...page.querySelectorAll(":scope > .el")];
    const n = els.length;
    const groupes = {};
    return els.map((el, i) => {
      const g = el.dataset.groupe;
      let f = 1 + 0.45 * (n > 1 ? i / (n - 1) : 0);
      if (g) { if (groupes[g] == null) groupes[g] = f; f = groupes[g]; }
      el.style.transform = "";
      el.style.opacity = "";
      return {
        el, r: rectDans(el, page), f, rang: n > 1 ? i / (n - 1) : 0,
        roule: el.hasAttribute("data-roule"), balance: el.hasAttribute("data-balance"),
        incline: el.hasAttribute("data-incline"), ang: 0, dxPrec: null,
      };
    });
  }

  // clone visuel d'un objet partagé (pour le faire voyager d'une page à l'autre)
  function cloneVisuel(n) {
    const wrap = doc.createElement("div");
    const src = n.classList.contains("el") ? n.querySelector(".vis") : n;
    const c = src.cloneNode(true);
    c.removeAttribute("style");
    c.classList.remove("cache-partage");
    c.querySelectorAll("[loading]").forEach((i) => i.removeAttribute("loading"));
    wrap.append(c);
    return wrap;
  }

  function creerFantome(cle, na, nb, A, B) {
    const ra = rectDans(na, A);
    const rb = rectDans(nb, B);
    const g = doc.createElement("div");
    g.className = "fantome";
    const ca = cloneVisuel(na);
    const cb = cloneVisuel(nb);
    cb.style.opacity = "0";
    g.append(ca, cb);
    const ancre = nb.closest(".el") || nb;     // même niveau de superposition que la cible
    ancre.parentNode.insertBefore(g, ancre);
    na.classList.add("cache-partage");
    nb.classList.add("cache-partage");
    const f = { cle, na, nb, ra, rb, g, ca, cb };
    if (cle === "disque") {
      // un disque roule : nombre de tours entier pour arriver pile dans le bon sens
      const d = Math.hypot(rb.x + rb.w / 2 - ra.x - ra.w / 2, rb.y + rb.h / 2 - ra.y - ra.h / 2);
      const tours = Math.max(1, Math.round(d / ((ra.w + rb.w) / 4) / (2 * Math.PI)));
      f.angle = Math.sign(rb.x - ra.x || 1) * tours * 360;
      f.fondu = [0.45, 0.85];
    } else {
      f.angle = 0;
      f.fondu = [0.3, 0.75];
    }
    return f;
  }

  function creer(iA, iB, dir, opts = {}) {
    jetonAmorti++;
    if (iA != null) arreterExtrait();
    const A = iA == null ? null : pages[iA];
    const B = pages[iB];
    B.classList.add("prete", "visible");
    B.inert = false;
    if (A) B.classList.add("entrante");
    else B.classList.add("active");
    scene.classList.add("en-transition");
    const W = B.getBoundingClientRect().width;
    const elsA = A ? mesurer(A) : [];
    const elsB = mesurer(B);

    // objets partagés : ils glissent d'une page à l'autre au lieu de partir
    const fantomes = [];
    if (A && !mouvementReduit) {
      const partB = new Map();
      B.querySelectorAll("[data-partage]").forEach((n) => partB.set(n.dataset.partage, n));
      A.querySelectorAll("[data-partage]").forEach((na) => {
        const nb = partB.get(na.dataset.partage);
        if (nb) fantomes.push(creerFantome(na.dataset.partage, na, nb, A, B));
      });
    }
    const exclus = new Set(fantomes.flatMap((f) => [f.na, f.nb]));
    const lA = elsA.filter((it) => !exclus.has(it.el));
    const lB = elsB.filter((it) => !exclus.has(it.el));
    // distance à parcourir pour sortir entièrement de la page (au moins une largeur)
    for (const it of lA) it.D = Math.max(W, dir > 0 ? it.r.x + it.r.w : W - it.r.x) * it.f;
    for (const it of lB) it.D = Math.max(W, dir > 0 ? W - it.r.x : it.r.x + it.r.w) * it.f;

    const t = { iA, iB, A, B, dir, e: 0, raf: 0, drag: false, intro: !!opts.intro, fini: false };

    function appliquer(it, dx, dt, opacite) {
      const v = it.dxPrec == null || !dt ? 0 : (dx - it.dxPrec) / dt;     // px/ms
      it.dxPrec = dx;
      let rot = 0;
      if (it.roule) rot = (dx / (it.r.w / 2)) * 57.2958;                 // roule sans glisser
      else if (it.balance) { it.ang = lerp(it.ang, clamp(v * 9, -24, 24), 0.16); rot = it.ang; }
      else if (it.incline) { it.ang = lerp(it.ang, clamp(v * 2, -5, 5), 0.2); rot = it.ang; }
      it.el.style.transform = "translate3d(" + dx.toFixed(1) + "px,0,0)" + (rot ? " rotate(" + rot.toFixed(2) + "deg)" : "");
      if (opacite != null) it.el.style.opacity = opacite.toFixed(3);
    }

    t.maj = (e, dt = 16) => {
      t.e = e;
      if (mouvementReduit) {
        lA.forEach((it) => { it.el.style.opacity = (1 - e).toFixed(3); });
        lB.forEach((it) => { it.el.style.opacity = e.toFixed(3); });
      } else if (t.intro) {
        for (const it of lB) {
          const k = easeOut(clamp((e - it.rang * 0.3) / 0.7, 0, 1));
          appliquer(it, (1 - k) * it.D * 0.3, dt, k);
        }
      } else {
        for (const it of lA) appliquer(it, -dir * e * it.D, dt);
        for (const it of lB) appliquer(it, dir * (1 - e) * it.D, dt);
        for (const f of fantomes) {
          const r = { x: lerp(f.ra.x, f.rb.x, e), y: lerp(f.ra.y, f.rb.y, e), w: lerp(f.ra.w, f.rb.w, e), h: lerp(f.ra.h, f.rb.h, e) };
          const s = f.g.style;
          s.left = r.x + "px"; s.top = r.y + "px"; s.width = r.w + "px"; s.height = r.h + "px";
          if (f.angle) s.transform = "rotate(" + (f.angle * e).toFixed(1) + "deg)";
          const k = lisse(f.fondu[0], f.fondu[1], e);
          f.ca.style.opacity = (1 - k).toFixed(3);
          f.cb.style.opacity = k.toFixed(3);
        }
      }
      if (iA != null) navCurseur.style.setProperty("--i", lerp(iA, iB, e).toFixed(3));
      // la musique de la page 10 suit la transition
      if (!audio.paused) {
        if (iB === P10) regleVolume(lisse(0.1, 1, e));
        else if (iA === P10) regleVolume(1 - lisse(0, 0.85, e));
      }
    };

    t.lancer = (cible, dureeMs, ease) => {
      cancelAnimationFrame(t.raf);
      const e0 = t.e;
      const t0 = performance.now();
      let prec = t0;
      const pas = (now) => {
        const k = clamp((now - t0) / dureeMs, 0, 1);
        t.maj(e0 + (cible - e0) * ease(k), now - prec);
        prec = now;
        if (k < 1) t.raf = requestAnimationFrame(pas);
        else t.finir(cible === 1);
      };
      t.raf = requestAnimationFrame(pas);
    };

    t.finir = (versB) => {
      if (t.fini) return;
      t.fini = true;
      cancelAnimationFrame(t.raf);
      const restent = versB ? lB : lA;
      for (const it of [...lA, ...lB]) { it.el.style.transform = ""; it.el.style.opacity = ""; }
      for (const f of fantomes) {
        f.g.remove();
        f.na.classList.remove("cache-partage");
        f.nb.classList.remove("cache-partage");
      }
      scene.classList.remove("en-transition");
      if (versB) {
        if (A) { A.classList.remove("active", "visible", "vu"); A.inert = true; }
        B.classList.remove("entrante");
        B.classList.add("active");
        B.inert = false;
        courant = iB;
        void B.offsetWidth;
        B.classList.add("vu");
        // les étiquettes suspendues finissent de se balancer
        restent.forEach((it) => { if (it.balance) it.ang = (Math.sign(it.ang) || -dir) * Math.max(Math.abs(it.ang), 9); });
      } else {
        B.classList.remove("entrante", "visible");
        if (A) { B.inert = true; } else { B.classList.add("active"); }
      }
      amortir(restent);
      majNav(courant);
      // audio : on garde la musique sur la page 10, on la coupe en la quittant
      if (versB && iA === P10) { audio.pause(); regleVolume(1); afficherMini(false); }
      if (!versB && iB === P10 && iA != null) { audio.pause(); regleVolume(1); afficherMini(false); }
      if (versB && iB === P10) regleVolume(1);
      if (!versB && iA === P10) regleVolume(1);
      trans = null;
      preparer(courant);
      if (versB) setTimeout(survolApresArrivee, 60);
    };

    t.maj(0, 0);
    return t;
  }

  // balancement amorti des étiquettes (et léger retour des objets inclinés)
  function amortir(items) {
    const vivants = items.filter((it) => (it.balance || it.incline) && Math.abs(it.ang) > 0.3);
    if (!vivants.length || mouvementReduit) return;
    const jeton = jetonAmorti;
    const t0 = performance.now();
    const pas = (now) => {
      if (jeton !== jetonAmorti) return;
      const s = (now - t0) / 1000;
      let fini = true;
      for (const it of vivants) {
        const tau = it.balance ? 0.55 : 0.12;
        const w = it.balance ? 8.5 : 16;
        const a = it.ang * Math.exp(-s / tau) * Math.cos(w * s);
        if (Math.abs(a) > 0.05) fini = false;
        it.el.style.transform = "rotate(" + a.toFixed(2) + "deg)";
      }
      if (fini || s > 3) vivants.forEach((it) => { it.el.style.transform = ""; });
      else requestAnimationFrame(pas);
    };
    requestAnimationFrame(pas);
  }

  function naviguer(cible, dureeMs) {
    cible = clamp(cible, 0, N - 1);
    if (trans) {
      if (trans.drag) return;
      trans.finir(true);                        // on accélère : la page en cours arrive tout de suite
    }
    if (cible === courant) return;
    racine.classList.add("a-navigue");
    const dir = cible > courant ? 1 : -1;
    if (cible === P10) audioEntree();
    trans = creer(courant, cible, dir);
    const d = mouvementReduit ? 280 : dureeMs || (Math.abs(cible - courant) > 1 ? 1150 : 980);
    trans.lancer(1, d, mouvementReduit ? (x) => x : easeInOut);
  }

  /* --- boutons, points, liens internes (sommaire, mini-lecteur) --- */
  nav.addEventListener("click", (e) => {
    const b = e.target.closest("[data-nav], [data-aller]");
    if (!b) return;
    if (b.dataset.nav) naviguer(courant + parseInt(b.dataset.nav, 10));
    else naviguer(parseInt(b.dataset.aller, 10) - 1);
  });
  doc.addEventListener("click", (e) => {
    const a = e.target.closest('a[href^="#p"]');
    if (!a) return;
    const n = parseInt(a.getAttribute("href").slice(2), 10);
    if (n >= 1 && n <= N) { e.preventDefault(); naviguer(n - 1); }
  });

  // ancre modifiée dans la barre d'adresse (ou lien externe vers #p5…)
  window.addEventListener("hashchange", () => {
    const h = location.hash.match(/^#p(\d+)$/);
    if (h) naviguer(parseInt(h[1], 10) - 1);
  });

  /* --- clavier --- */
  doc.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      if (!vis.hidden) fermerVisionneuse();
      else if (!lt.hidden) fermerLinktree();
      else if (!apercu.hidden) fermerApercu();
      return;
    }
    if (e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey || modalOuvert()) return;
    const cible = e.target;
    const surBouton = cible.closest && cible.closest("button, a, [role=slider]");
    switch (e.key) {
      case "ArrowRight": case "ArrowDown": case "PageDown":
        e.preventDefault(); naviguer(courant + 1); break;
      case "ArrowLeft": case "ArrowUp": case "PageUp":
        e.preventDefault(); naviguer(courant - 1); break;
      case " ":
        if (surBouton) return;
        e.preventDefault(); naviguer(courant + (e.shiftKey ? -1 : 1)); break;
      case "Home": e.preventDefault(); naviguer(0); break;
      case "End": e.preventDefault(); naviguer(N - 1); break;
      default:
    }
  });

  /* --- zoom au pincement (téléphone) : on laisse alors le doigt déplacer la vue --- */
  const zoome = () => !!window.visualViewport && window.visualViewport.scale > 1.02;
  if (window.visualViewport) {
    window.visualViewport.addEventListener("resize", () => racine.classList.toggle("zoome", zoome()));
  }

  /* --- glisser (doigt ou souris) : la transition suit le geste --- */
  let drag = null;
  let supprimerClic = false;
  scene.addEventListener("pointerdown", (e) => {
    if ((e.pointerType === "mouse" && e.button !== 0) || zoome() || modalOuvert()) return;
    if (e.target.closest(".bt, .bt-barre")) return;
    if (trans && !trans.drag) return;
    drag = { id: e.pointerId, x0: e.clientX, y0: e.clientY, actif: false, hist: [], type: e.pointerType, dx: 0, dy: 0 };
  });
  scene.addEventListener("pointermove", (e) => {
    if (!drag || e.pointerId !== drag.id) return;
    const dx = e.clientX - drag.x0;
    const dy = e.clientY - drag.y0;
    drag.dx = dx;
    drag.dy = dy;
    if (!drag.actif) {
      const seuil = drag.type === "mouse" ? 14 : 9;
      if (Math.abs(dx) < seuil || Math.abs(dx) < Math.abs(dy) * 1.1) return;
      drag.actif = true;
      drag.dir = dx < 0 ? 1 : -1;
      try { scene.setPointerCapture(e.pointerId); } catch (_) { /* ignoré */ }
      if (drag.type === "mouse") scene.classList.add("glisse-souris");
      drag.W = pages[courant].getBoundingClientRect().width;
      const cible = courant + drag.dir;
      if (cible < 0 || cible >= N) {
        drag.bord = mesurer(pages[courant]);           // première / dernière page : effet élastique
      } else {
        if (cible === P10) audioEntree();
        trans = creer(courant, cible, drag.dir);
        trans.drag = true;
        racine.classList.add("a-navigue");
      }
    }
    drag.hist.push([e.timeStamp, e.clientX]);
    if (drag.hist.length > 6) drag.hist.shift();
    if (drag.bord) {
      const r = (dx * 0.22) / (1 + Math.abs(dx) / drag.W);
      drag.bord.forEach((it) => { it.el.style.transform = "translate3d(" + (r * it.f).toFixed(1) + "px,0,0)"; });
      return;
    }
    const n = drag.hist.length;
    const dt = n > 1 ? drag.hist[n - 1][0] - drag.hist[n - 2][0] : 16;
    trans.maj(clamp((-dx * drag.dir) / drag.W, 0, 1), dt || 16);
  });
  const finDrag = (e) => {
    if (!drag || e.pointerId !== drag.id) return;
    const d = drag;
    drag = null;
    scene.classList.remove("glisse-souris");
    if (!d.actif) {
      // balayage vertical au doigt : page suivante / précédente
      if (d.type === "touch" && e.type === "pointerup" && Math.abs(d.dy) > 70 && Math.abs(d.dy) > Math.abs(d.dx) * 1.5) {
        naviguer(courant + (d.dy < 0 ? 1 : -1));
      }
      return;
    }
    supprimerClic = true;
    setTimeout(() => { supprimerClic = false; }, 0);
    if (d.bord) {
      const items = d.bord;
      items.forEach((it) => { it.el.style.transition = "transform .35s cubic-bezier(.2,.9,.3,1.2)"; it.el.style.transform = ""; });
      setTimeout(() => items.forEach((it) => { it.el.style.transition = ""; }), 400);
      return;
    }
    // vitesse du geste juste avant le lâcher (nulle si le doigt s'est arrêté)
    const h = d.hist.filter((x) => e.timeStamp - x[0] < 120);
    let v = 0;
    if (h.length > 1) v = (h[h.length - 1][1] - h[0][1]) / Math.max(1, h[h.length - 1][0] - h[0][0]);
    const vers = -v * d.dir;                         // > 0 : le geste va vers la page cible
    const t = trans;
    const commit = e.type === "pointerup" && (t.e > 0.32 || (vers > 0.3 && t.e > 0.03));
    if (commit && t.iB === P10) audioEntree();       // fin du geste = geste autorisant le son (iPhone)
    const reste = commit ? 1 - t.e : t.e;
    const dureeMs = clamp((reste * d.W) / Math.max(0.9, Math.abs(vers) * 1.6), 180, 620);
    t.drag = false;
    t.lancer(commit ? 1 : 0, dureeMs, easeOut);
  };
  scene.addEventListener("pointerup", finDrag);
  scene.addEventListener("pointercancel", finDrag);
  scene.addEventListener("click", (e) => {
    if (supprimerClic) { e.preventDefault(); e.stopPropagation(); supprimerClic = false; }
  }, true);

  /* --- molette et trackpad --- */
  const roue = { cumul: 0, verrou: false, minuterie: 0, t: null, p: 0, W: 1 };
  function finRoue() {
    roue.verrou = false;
    roue.cumul = 0;
    const t = roue.t;
    if (!t) return;
    roue.t = null;
    const commit = roue.p > 0.22;
    if (commit && t.iB === P10) audioEntree();
    t.drag = false;
    t.lancer(commit ? 1 : 0, commit ? 460 : 320, easeOut);
  }
  window.addEventListener("wheel", (e) => {
    if (e.ctrlKey || modalOuvert()) return;          // zoom du navigateur, ou défilement d'une vue ouverte
    e.preventDefault();
    if (zoome()) return;
    const k = e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? 400 : 1;
    const dx = e.deltaX * k;
    const dy = e.deltaY * k;
    clearTimeout(roue.minuterie);
    roue.minuterie = setTimeout(finRoue, 170);
    if (Math.abs(dx) > Math.abs(dy) && !roue.verrou) {
      // glissement horizontal à deux doigts : la page suit les doigts
      if (!roue.t) {
        if (trans) return;
        const dir = dx > 0 ? 1 : -1;
        const cible = courant + dir;
        if (cible < 0 || cible >= N) return;
        if (cible === P10) audioEntree();
        roue.t = trans = creer(courant, cible, dir);
        roue.t.drag = true;
        roue.p = 0;
        roue.W = pages[courant].getBoundingClientRect().width;
        racine.classList.add("a-navigue");
      }
      roue.p = clamp(roue.p + (dx * roue.t.dir * 1.25) / roue.W, 0, 1);
      roue.t.maj(roue.p, 16);
      return;
    }
    if (roue.t || roue.verrou || (trans && trans.drag)) return;
    roue.cumul += dy;
    if (Math.abs(roue.cumul) > 30) {
      roue.verrou = true;                            // une page par geste
      naviguer(courant + Math.sign(roue.cumul));
    }
  }, { passive: false });

  /* ---------------------------------------------------------------------
     6. Vue d'ensemble : toutes les pages
     --------------------------------------------------------------------- */
  const btApercu = nav.querySelector(".nav-apercu");
  const vignettes = [...apercu.querySelectorAll("[data-apercu]")];
  vignettes.forEach((b, k) => b.parentElement.style.setProperty("--k", k));
  let apercuOccupe = false;
  const DUREE_ZOOM = 500;

  // copie « volante » d'une vignette, posée par-dessus tout (la grille peut défiler)
  function volant(img) {
    const v = img.getBoundingClientRect();
    const c = img.cloneNode();
    c.removeAttribute("loading");
    c.className = "apercu-volant";
    Object.assign(c.style, { left: v.left + "px", top: v.top + "px", width: v.width + "px", height: v.height + "px" });
    apercu.append(c);
    img.style.visibility = "hidden";
    const r = pages[courant].getBoundingClientRect();
    const versPage = "translate(" + (r.left - v.left) + "px," + (r.top - v.top) + "px) scale(" + r.width / v.width + "," + r.height / v.height + ")";
    const fin = () => { c.remove(); img.style.visibility = ""; };
    return { c, versPage, fin };
  }

  function rampeVolume(de, a, ms) {
    if (!volumeReglable || audio.paused) return;
    const t0 = performance.now();
    const pas = (now) => {
      const k = clamp((now - t0) / ms, 0, 1);
      regleVolume(de + (a - de) * k);
      if (k < 1) requestAnimationFrame(pas);
    };
    requestAnimationFrame(pas);
  }

  // changement de page sans transition (la vue d'ensemble fait office de transition)
  function allerDirect(n) {
    if (trans) trans.finir(true);
    if (n === courant) return;
    arreterExtrait(true);
    const A = pages[courant];
    const B = pages[n];
    const ancien = courant;
    jetonAmorti++;
    A.classList.remove("active", "visible", "vu");
    A.inert = true;
    B.classList.add("prete", "active", "visible");
    B.inert = false;
    void B.offsetWidth;
    B.classList.add("vu");
    courant = n;
    majNav(n);
    preparer(n);
    racine.classList.add("a-navigue");
    if (ancien === P10) { audio.pause(); regleVolume(1); afficherMini(false); }
  }

  function ouvrirApercu() {
    if (apercuOccupe || !apercu.hidden) return;
    arreterExtrait();
    if (trans) trans.finir(true);
    vignettes.forEach((b, k) => (k === courant ? b.setAttribute("aria-current", "page") : b.removeAttribute("aria-current")));
    apercu.hidden = false;
    btApercu.setAttribute("aria-expanded", "true");
    const b = vignettes[courant];
    b.scrollIntoView({ block: "nearest" });
    let v = null;
    if (!mouvementReduit) {
      apercuOccupe = true;
      v = volant(b.querySelector("img"));
      v.c.style.transform = v.versPage;          // la page actuelle devient sa vignette
      void v.c.offsetWidth;
      v.c.classList.add("anime");
      setTimeout(() => { v.fin(); apercuOccupe = false; }, DUREE_ZOOM + 40);
    }
    requestAnimationFrame(() => {
      apercu.classList.add("ouvert");
      if (v) v.c.style.transform = "";
    });
    b.focus({ preventScroll: true });
  }

  function fermerApercu() {
    if (apercu.hidden || apercuOccupe) return;
    btApercu.setAttribute("aria-expanded", "false");
    if (mouvementReduit) { apercu.hidden = true; apercu.classList.remove("ouvert"); btApercu.focus({ preventScroll: true }); return; }
    apercuOccupe = true;
    const v = volant(vignettes[courant].querySelector("img"));
    v.c.classList.add("anime");
    apercu.classList.remove("ouvert");
    requestAnimationFrame(() => { v.c.style.transform = v.versPage; });   // la vignette redevient la page
    setTimeout(() => {
      apercu.hidden = true;
      v.fin();
      apercuOccupe = false;
      btApercu.focus({ preventScroll: true });
    }, DUREE_ZOOM);
  }

  function choisirPage(n) {
    if (apercuOccupe) return;
    if (n === courant) { fermerApercu(); return; }
    btApercu.setAttribute("aria-expanded", "false");
    // la musique suit le zoom : elle démarre en arrivant sur la page 10, s'efface en la quittant
    if (n === P10) { audioEntree(); rampeVolume(0, 1, DUREE_ZOOM + 300); }
    else if (courant === P10) rampeVolume(audio.volume, 0, DUREE_ZOOM);
    if (mouvementReduit) { allerDirect(n); apercu.hidden = true; apercu.classList.remove("ouvert"); return; }
    apercuOccupe = true;
    const v = volant(vignettes[n].querySelector("img"));
    v.c.classList.add("anime");
    apercu.classList.remove("ouvert");
    requestAnimationFrame(() => { v.c.style.transform = v.versPage; });   // la vignette choisie devient la page
    setTimeout(() => {
      allerDirect(n);
      requestAnimationFrame(() => {                    // la vraie page est affichée : on retire la copie
        apercu.hidden = true;
        v.fin();
        apercuOccupe = false;
        if (n === P10) regleVolume(1);
        btApercu.focus({ preventScroll: true });
      });
    }, DUREE_ZOOM);
  }

  btApercu.addEventListener("click", () => (apercu.hidden ? ouvrirApercu() : fermerApercu()));
  apercu.querySelector(".apercu-x").addEventListener("click", fermerApercu);
  apercu.addEventListener("click", (e) => {
    const b = e.target.closest("[data-apercu]");
    if (b) choisirPage(parseInt(b.dataset.apercu, 10) - 1);
    else if (!e.target.closest(".apercu-tete")) fermerApercu();
  });
  // flèches du clavier : se déplacer dans la grille
  apercu.addEventListener("keydown", (e) => {
    const i = vignettes.indexOf(doc.activeElement);
    if (i < 0) return;
    const haut0 = vignettes[0].getBoundingClientRect().top;
    const colonnes = Math.max(1, vignettes.filter((b) => Math.abs(b.getBoundingClientRect().top - haut0) < 2).length);
    const pas = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: colonnes, ArrowUp: -colonnes, Home: -99, End: 99 }[e.key];
    if (!pas) return;
    e.preventDefault();
    vignettes[clamp(i + pas, 0, vignettes.length - 1)].focus();
  });

  /* ---------------------------------------------------------------------
     7. Linktree « vivant » (page 9) : le téléphone s'agrandit et affiche
        les liens à jour (Cloudflare /api/linktree, sinon copie embarquée)
     --------------------------------------------------------------------- */
  const ltTel = lt.querySelector(".lt-tel");
  const ltVivant = lt.querySelector(".lt-vivant");
  const telP9 = doc.querySelector("#p9 .el-telephone");
  let ltDonnees = null;
  let ltRetour = null;
  let ltOccupe = false;
  const sur = (u) => typeof u === "string" && /^(https?:|mailto:|tel:)/i.test(u);
  const couleur = (c, defaut) => (typeof c === "string" && /^#[0-9a-f]{3,8}$/i.test(c) ? c : defaut);
  const SVG_SPOTIFY = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 1.5a10.5 10.5 0 1 0 0 21 10.5 10.5 0 0 0 0-21zm4.8 15.15a.66.66 0 0 1-.9.22c-2.47-1.5-5.58-1.85-9.24-1.01a.66.66 0 1 1-.3-1.28c4-.92 7.43-.52 10.22 1.17.31.19.41.6.22.9zm1.28-2.85a.82.82 0 0 1-1.13.27c-2.83-1.74-7.14-2.24-10.48-1.23a.82.82 0 1 1-.48-1.57c3.82-1.16 8.57-.6 11.82 1.4.39.24.51.75.27 1.13zm.11-2.97C14.8 8.8 9.2 8.61 5.96 9.6a.98.98 0 1 1-.57-1.88c3.72-1.13 9.9-.91 13.8 1.4a.98.98 0 1 1-1 1.7z"/></svg>';
  const SVG_LIEN = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10.6 13.4a1 1 0 0 1 0-1.4l3.4-3.4a1 1 0 1 1 1.4 1.4L12 13.4a1 1 0 0 1-1.4 0zm-2.8 5.7a4 4 0 0 1-2.9-6.8l2.1-2.1a1 1 0 1 1 1.4 1.4l-2.1 2.1a2 2 0 1 0 2.9 2.9l2.1-2.1a1 1 0 1 1 1.4 1.4l-2.1 2.1a4 4 0 0 1-2.8 1.1zm7.1-7.1a1 1 0 0 1-.7-1.7l2.1-2.1a2 2 0 1 0-2.9-2.9l-2.1 2.1a1 1 0 1 1-1.4-1.4L12 3.9a4 4 0 0 1 5.7 5.7l-2.1 2.1a1 1 0 0 1-.7.3z"/></svg>';

  async function chargerLinktree() {
    if (ltDonnees) return ltDonnees;
    for (const url of ["api/linktree", "assets/linktree.json"]) {
      try {
        const r = await fetch(url, { cache: "no-cache" });
        if (!r.ok) continue;
        const d = await r.json();
        if (d && Array.isArray(d.liens) && d.liens.length) { ltDonnees = d; return d; }
      } catch (_) { /* on essaie la source suivante */ }
    }
    return null;
  }

  function noeud(tag, cls, texte) {
    const n = doc.createElement(tag);
    if (cls) n.className = cls;
    if (texte) n.textContent = texte;
    return n;
  }

  function rendreLinktree(d) {
    ltVivant.textContent = "";
    const t = d.theme || {};
    lt.style.setProperty("--lt-fond", couleur(t.fond, "#23492e"));
    lt.style.setProperty("--lt-bouton", couleur(t.bouton, "#3d7753"));
    lt.style.setProperty("--lt-texte", couleur(t.texte, "#ffffff"));
    if (sur(d.avatar)) {
      const im = noeud("img", "lt-avatar");
      im.src = d.avatar;
      im.alt = "";
      im.referrerPolicy = "no-referrer";
      ltVivant.append(im);
    }
    ltVivant.append(noeud("h3", "lt-nom", d.titre || "VibesofRnB"));
    if (d.description) ltVivant.append(noeud("p", "lt-desc", d.description));
    const reseaux = noeud("div", "lt-reseaux");
    (d.reseaux || []).filter((r) => sur(r.url)).forEach((r) => {
      const a = noeud("a");
      a.href = r.url;
      a.target = "_blank";
      a.rel = "noopener";
      a.setAttribute("aria-label", (r.type || "Lien").toLowerCase());
      a.innerHTML = r.type === "SPOTIFY" ? SVG_SPOTIFY : SVG_LIEN;     // icônes fixes, aucune donnée injectée
      reseaux.append(a);
    });
    ltVivant.append(reseaux);
    const liens = noeud("div", "lt-liens");
    (d.liens || []).filter((l) => sur(l.url)).forEach((l, k) => {
      const a = noeud("a", "lt-lien" + (l.vedette ? " vedette" : ""));
      a.href = l.url;
      if (!/^(mailto|tel):/i.test(l.url)) { a.target = "_blank"; a.rel = "noopener"; }
      a.style.setProperty("--k", k);
      if (sur(l.image)) {
        const im = noeud("img", /\.svg(\?|$)/i.test(l.image) ? "icone" : "");
        im.src = l.image;
        im.alt = "";
        im.loading = "lazy";
        im.referrerPolicy = "no-referrer";
        a.append(im);
      }
      a.append(noeud("span", "", l.titre || l.url));
      liens.append(a);
    });
    ltVivant.append(liens);
    const quand = d.source === "direct" ? "à jour" : "copie du " + (d.maj || "").slice(0, 10).split("-").reverse().join("/");
    ltVivant.append(noeud("p", "lt-pied", "linktr.ee/" + (d.pseudo || "vibessofrnb") + " · " + quand));
    ltVivant.scrollTop = 0;
  }

  function flipDepuis(r) {
    const f = ltTel.getBoundingClientRect();
    return "translate(" + (r.left - f.left) + "px," + (r.top - f.top) + "px) scale(" + r.width / f.width + "," + r.height / f.height + ")";
  }

  async function ouvrirLinktree() {
    if (!lt.hidden || ltOccupe || trans) return;
    ltRetour = doc.activeElement;
    const origine = telP9.getBoundingClientRect();
    lt.hidden = false;
    lt.classList.remove("charge");
    ltTel.classList.remove("anime");
    if (!mouvementReduit && courant === pages.indexOf(telP9.closest(".page"))) {
      ltOccupe = true;
      ltTel.style.transform = flipDepuis(origine);   // part du téléphone de la page
      telP9.classList.add("cache-partage");
      void ltTel.offsetWidth;
      ltTel.classList.add("anime");
      setTimeout(() => { ltOccupe = false; }, 560);
    }
    requestAnimationFrame(() => {
      lt.classList.add("ouvert");
      ltTel.style.transform = "";
    });
    lt.querySelector(".lt-x").focus({ preventScroll: true });
    const d = await chargerLinktree();
    if (d && !lt.hidden) {
      rendreLinktree(d);
      setTimeout(() => lt.classList.add("charge"), mouvementReduit ? 0 : 380);
    }
  }

  function fermerLinktree() {
    if (lt.hidden || ltOccupe) return;
    lt.classList.remove("ouvert", "charge");
    const fin = () => {
      lt.hidden = true;
      ltTel.classList.remove("anime");
      ltTel.style.transform = "";
      telP9.classList.remove("cache-partage");
      if (ltRetour) ltRetour.focus({ preventScroll: true });
    };
    if (mouvementReduit) { fin(); return; }
    ltOccupe = true;
    ltTel.style.transform = flipDepuis(telP9.getBoundingClientRect());   // retourne sur la page
    setTimeout(() => { ltOccupe = false; fin(); }, 560);
  }

  lt.querySelector(".lt-x").addEventListener("click", fermerLinktree);
  lt.addEventListener("click", (e) => {
    if (!e.target.closest(".lt-tel, .lt-ouvrir")) fermerLinktree();
  });
  // les liens Linktree du portfolio (téléphone, adresse) ouvrent la vue vivante
  doc.addEventListener("click", (e) => {
    const a = e.target.closest('a[href^="https://linktr.ee/"]');
    if (!a || a.closest(".linktree") || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    ouvrirLinktree();
  });
  // préchargement discret quand on arrive près de la page 9
  function precharger() { if (Math.abs(courant - 8) <= 1) chargerLinktree(); }

  /* ---------------------------------------------------------------------
     8. Extraits musicaux des pochettes (page 3) : survol = 30 s du morceau
        (aperçus officiels Apple, lus depuis leurs serveurs)
     --------------------------------------------------------------------- */
  const pochettes = [...doc.querySelectorAll(".el[data-extrait]")];
  const extrait = new Audio();
  extrait.preload = "none";
  if (/[?&]debug\b/.test(location.search)) window.__sons = { extrait, radio: audio };   // diagnostic
  const VOL_EXTRAIT = 0.85;
  const SILENCE = "data:audio/mpeg;base64,//MgxAAAAANIAAAAAExBTUU0LjBVVVVVVVVVVVVVVVVVTEFNRTQuMFVVVVVVVVVVVVVVVf/zIsQnAAADSAAAAABVVVVVVVVVVVVVVVVVVVVVVVVVVUxBTUU0LjBVVVVVVVVVVVVVVVVV//MgxE8AAANIAAAAAFVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVf/zIMR2AAADSAAAAABVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVX/8yDEnQAAA0gAAAAAVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVV//MixMQAAANIAAAAAFVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVX/8yDE2AAAA0gAAAAAVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVV//MgxNgAAANIAAAAAFVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVQ==";
  let enCours = null;
  let attenteSurvol = 0;
  let fonduExtrait = 0;
  let deverrouille = false;

  // Safari n'accepte le son qu'après un geste : au premier clic / toucher / touche,
  // on « déverrouille » le lecteur avec un silence, le survol pourra ensuite jouer.
  function deverrouiller() {
    if (deverrouille || enCours) return;
    deverrouille = true;
    extrait.src = SILENCE;
    extrait.muted = true;
    const fini = () => { if (extrait.src === SILENCE) { extrait.pause(); extrait.muted = false; } };
    try {
      const pr = extrait.play();
      if (pr && pr.then) pr.then(fini, () => { extrait.muted = false; deverrouille = false; });
      else fini();
    } catch (_) { extrait.muted = false; deverrouille = false; }
  }
  ["click", "touchend", "keydown"].forEach((t) => doc.addEventListener(t, deverrouiller, { capture: true, passive: true }));

  function volumeExtrait(cible, ms, puis) {
    cancelAnimationFrame(fonduExtrait);
    if (!volumeReglable) { if (puis) puis(); return; }
    const v0 = extrait.volume;
    const t0 = performance.now();
    const pas = (now) => {
      const k = clamp((now - t0) / ms, 0, 1);
      extrait.volume = v0 + (cible - v0) * k;
      if (k < 1) fonduExtrait = requestAnimationFrame(pas);
      else if (puis) puis();
    };
    fonduExtrait = requestAnimationFrame(pas);
  }

  function lancerExtrait(el) {
    if (enCours === el) return;
    if (enCours) arreterExtrait(true);
    enCours = el;
    pochettes.forEach((p) => p.classList.remove("extrait-bloque"));
    el.classList.add("joue-extrait");
    extrait.muted = false;
    if (extrait.src !== el.dataset.extrait) extrait.src = el.dataset.extrait;
    else { try { extrait.currentTime = 0; } catch (_) { /* pas encore chargé */ } }
    if (volumeReglable) extrait.volume = 0;
    const pr = extrait.play();
    if (pr && pr.catch) {
      pr.catch((err) => {
        if (enCours !== el || !err || err.name !== "NotAllowedError") return;
        // aucun geste encore sur la page : un clic sur la pochette lancera l'extrait
        enCours = null;
        el.classList.remove("joue-extrait");
        el.classList.add("extrait-bloque");
      });
    }
    volumeExtrait(VOL_EXTRAIT, 450);
  }

  function arreterExtrait(immediat) {
    clearTimeout(attenteSurvol);
    if (!enCours) return;
    const el = enCours;
    enCours = null;
    el.classList.remove("joue-extrait", "en-son");
    if (immediat || !volumeReglable) { extrait.pause(); return; }
    volumeExtrait(0, 320, () => { if (!enCours) extrait.pause(); });
  }

  extrait.addEventListener("playing", () => { if (enCours) enCours.classList.add("en-son"); });
  extrait.addEventListener("ended", () => arreterExtrait(true));
  // lien d'aperçu expiré : on en redemande un neuf à Apple, une fois
  extrait.addEventListener("error", async () => {
    const el = enCours;
    if (!el || el.dataset.rafraichi || extrait.src === SILENCE) return;
    el.dataset.rafraichi = "1";
    const id = encodeURIComponent(el.dataset.extraitId);
    const sources = [
      // API Apple, appelée directement par le navigateur (elle l'autorise)
      async () => {
        const r = await fetch("https://itunes.apple.com/lookup?id=" + id + "&entity=song");
        const t = ((await r.json()).results || []).find((x) => x && x.previewUrl);
        return t && t.previewUrl;
      },
    ];
    for (const source of sources) {
      try {
        const url = await source();
        if (typeof url === "string" && /^https:\/\//.test(url) && enCours === el) {
          el.dataset.extrait = url;
          extrait.src = url;
          extrait.play().catch(() => {});
          return;
        }
      } catch (_) { /* source suivante */ }
    }
  });
  doc.addEventListener("visibilitychange", () => { if (doc.hidden) arreterExtrait(true); });
  let souris = null;
  doc.addEventListener("pointermove", (e) => { if (e.pointerType === "mouse") souris = [e.clientX, e.clientY]; }, { passive: true });
  function survolApresArrivee() {
    if (!souris || dernierPointeur !== "mouse") return;
    const n = doc.elementFromPoint(souris[0], souris[1]);
    const el = n && n.classList.contains("hit") && n.closest(".el[data-extrait]");
    if (el && pages[courant].contains(el)) lancerExtrait(el);
  }

  for (const el of pochettes) {
    const hit = el.querySelector(".hit");
    // souris : l'extrait démarre après un court survol, s'arrête en sortant
    // (si une transition est en cours, on attend qu'elle se termine)
    const essayer = () => {
      if (!hit.matches(":hover")) return;
      if (trans) { attenteSurvol = setTimeout(essayer, 120); return; }
      lancerExtrait(el);
    };
    hit.addEventListener("pointerenter", (e) => {
      if (e.pointerType !== "mouse") return;
      clearTimeout(attenteSurvol);
      attenteSurvol = setTimeout(essayer, 160);
    });
    hit.addEventListener("pointerleave", (e) => {
      if (e.pointerType !== "mouse") return;
      if (enCours === el) arreterExtrait();
      else clearTimeout(attenteSurvol);
      el.classList.remove("extrait-bloque");
    });
    // clic / toucher : lance l'extrait (au doigt, un second toucher l'arrête)
    hit.addEventListener("click", () => {
      if (dernierPointeur === "touch" && enCours === el) arreterExtrait();
      else lancerExtrait(el);
    });
  }

  /* --- démarrage --- */
  const m = location.hash.match(/^#p(\d+)$/);
  courant = m ? clamp(parseInt(m[1], 10) - 1, 0, N - 1) : 0;
  pages.forEach((p, i) => { p.inert = i !== courant; });
  preparer(courant);
  majNav(courant);
  placerCurseur(null);
  majProgression();

  function attendreImages(page, maxMs) {
    const imgs = [...page.querySelectorAll("img")].filter((i) => !i.complete);
    if (!imgs.length) return Promise.resolve();
    return Promise.race([
      Promise.all(imgs.map((i) => new Promise((ok) => { i.addEventListener("load", ok, { once: true }); i.addEventListener("error", ok, { once: true }); }))),
      new Promise((ok) => setTimeout(ok, maxMs)),
    ]);
  }
  const depart = pages[courant];
  depart.classList.add("prete", "active", "visible", "avant-intro");
  attendreImages(depart, 1800).then(() => {
    depart.classList.remove("avant-intro");
    // arrivée directe sur la page 10 : on tente la lecture (refusée sans clic préalable
    // dans la plupart des navigateurs : le QR code invite alors à cliquer)
    if (courant === P10) audioEntree();
    if (mouvementReduit) { depart.classList.add("vu"); regleVolume(1); return; }
    trans = creer(null, courant, 1, { intro: true });
    trans.lancer(1, 1500, (x) => x);
  });
  // les autres pages se préparent en arrière-plan (images prêtes avant d'y aller)
  window.addEventListener("load", () => setTimeout(() => pages.forEach((p) => p.classList.add("prete")), 1200));

  racine.classList.add("pret");
})();
