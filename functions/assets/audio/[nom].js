/**
 * Cloudflare Pages Function — GET /assets/audio/:nom
 * Sert les fichiers audio avec prise en charge des requêtes partielles (Range → 206).
 * Les fichiers statiques de Pages répondent toujours en entier (200), ce que Safari
 * (iPhone, iPad, Mac) refuse pour lire un MP3 et se déplacer dans la piste.
 */
export async function onRequestGet({ request, env }) {
  const rep = await env.ASSETS.fetch(new Request(new URL(request.url).toString(), { method: "GET" }));
  const plage = request.headers.get("range");
  if (!rep.ok || !plage) return rep;

  const donnees = await rep.arrayBuffer();
  const total = donnees.byteLength;
  const entetes = {
    "accept-ranges": "bytes",
    "content-type": rep.headers.get("content-type") || "audio/mpeg",
    "cache-control": "public, max-age=86400",
    "x-content-type-options": "nosniff",
  };
  const m = /^bytes=(\d*)-(\d*)$/.exec(plage.trim());
  let debut;
  let fin;
  if (m && m[1] === "" && m[2] !== "") {          // « bytes=-500 » : les 500 derniers octets
    debut = Math.max(0, total - parseInt(m[2], 10));
    fin = total - 1;
  } else if (m && m[1] !== "") {
    debut = parseInt(m[1], 10);
    fin = m[2] !== "" ? Math.min(parseInt(m[2], 10), total - 1) : total - 1;
  }
  if (debut === undefined || debut > fin || debut >= total) {
    return new Response(null, { status: 416, headers: { ...entetes, "content-range": `bytes */${total}` } });
  }
  return new Response(donnees.slice(debut, fin + 1), {
    status: 206,
    headers: { ...entetes, "content-range": `bytes ${debut}-${fin}/${total}`, "content-length": String(fin - debut + 1) },
  });
}

export async function onRequestHead(contexte) {
  const rep = await onRequestGet(contexte);
  return new Response(null, { status: rep.status, headers: rep.headers });
}
