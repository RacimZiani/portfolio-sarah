/**
 * Cloudflare Pages Function — GET /api/linktree
 * Renvoie le contenu à jour du Linktree de VibesofRnB (liens, description, thème),
 * mis en cache 10 minutes. Le site retombe sur assets/linktree.json en cas d'échec.
 * Même logique que _outils/linktree.py.
 */
const PSEUDO = "vibessofrnb";
const ADRESSE = `https://linktr.ee/${PSEUDO}`;
const DUREE_CACHE = 600;
const UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36";

const sur = (u) => typeof u === "string" && /^(https?:|mailto:|tel:)/i.test(u);

function extraire(html) {
  const m = html.match(/<script id="__NEXT_DATA__"[^>]*>([\s\S]*?)<\/script>/);
  if (!m) throw new Error("données Linktree introuvables");
  const pp = JSON.parse(m[1]).props.pageProps;
  const a = pp.account || {};
  const th = a.theme || pp.theme || {};
  const bouton = th.buttonStyle || {};
  // Linktree a déplacé la liste : pageProps.links (avant : account.links)
  const liens = (pp.links || a.links || [])
    .filter((l) => l && sur(l.url) && !l.locked)
    .sort((x, y) => (parseInt(x.position, 10) || 0) - (parseInt(y.position, 10) || 0))
    .map((l) => {
      const mod = l.modifiers || {};
      return {
        titre: String(l.title || "").slice(0, 120),
        url: l.url,
        type: l.type || "CLASSIC",
        image: sur(mod.thumbnailUrl) ? mod.thumbnailUrl : null,
        vedette: mod.layoutOption === "featured",
      };
    });
  const avatar = a.profilePictureUrl || a.customAvatar;
  return {
    pseudo: a.username || PSEUDO,
    titre: a.pageTitle || a.username || PSEUDO,
    description: a.description || "",
    avatar: sur(avatar) ? avatar : null,
    theme: {
      fond: (th.background && th.background.color) || "#23492E",
      bouton: (bouton.backgroundStyle && bouton.backgroundStyle.color) || "#3D7753",
      texte: (bouton.textStyle && bouton.textStyle.color) || "#ffffff",
      police: (th.typeface && th.typeface.color) || "#ffffff",
    },
    liens,
    reseaux: (a.socialLinks || []).filter((s) => sur(s.url)).map((s) => ({ type: s.type, url: s.url })),
    adresse: ADRESSE,
  };
}

const json = (corps, statut, cache) => new Response(JSON.stringify(corps), {
  status: statut,
  headers: {
    "content-type": "application/json; charset=utf-8",
    "cache-control": cache,
    "x-content-type-options": "nosniff",
  },
});

export async function onRequestGet(context) {
  const cache = caches.default;
  const cle = new Request(`https://cache.interne/linktree/v2/${PSEUDO}`);
  const enCache = await cache.match(cle);
  if (enCache) return enCache;
  try {
    const r = await fetch(ADRESSE, { headers: { "user-agent": UA, accept: "text/html" } });
    if (!r.ok) throw new Error(`Linktree a répondu ${r.status}`);
    const donnees = extraire(await r.text());
    if (!donnees.liens.length) throw new Error("aucun lien trouvé (structure Linktree modifiée ?)");
    donnees.source = "direct";
    donnees.maj = new Date().toISOString();
    const rep = json(donnees, 200, `public, max-age=${DUREE_CACHE}`);
    context.waitUntil(cache.put(cle, rep.clone()));
    return rep;
  } catch (e) {
    return json({ erreur: String((e && e.message) || e) }, 502, "no-store");
  }
}
