// Agente de setteo de CAI Launch: escucha las 2 líneas de WhatsApp, responde a los leads,
// sigue el embudo y le reporta a Iván por WhatsApp y en /panel.
import { leerWebhook, leerManychat, lineas } from "./whatsapp.js";
import { procesar, avisarIvan, responder } from "./agente.js";
import { cargarLeads } from "./db.js";
import { cron, embudo } from "./reportes.js";
import { autorizado, login, pantallaLogin, panel, panelLead } from "./panel.js";

const json = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { "Content-Type": "application/json" } });
const conToken = (req, env) => env.AGENTE_TOKEN && req.headers.get("Authorization") === `Bearer ${env.AGENTE_TOKEN}`;

async function firmaValida(req, env, cuerpo) {
  if (!env.APP_SECRET) return true; // 360dialog no firma; la ruta secreta del webhook cumple esa función
  const firma = req.headers.get("X-Hub-Signature-256") || "";
  const k = await crypto.subtle.importKey("raw", new TextEncoder().encode(env.APP_SECRET), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const mac = await crypto.subtle.sign("HMAC", k, new TextEncoder().encode(cuerpo));
  const hex = [...new Uint8Array(mac)].map((b) => b.toString(16).padStart(2, "0")).join("");
  return firma === `sha256=${hex}`;
}

export default {
  async fetch(req, env, ctx) {
    const url = new URL(req.url);
    const ruta = url.pathname;
    const webhook = `/webhook/${env.WEBHOOK_CLAVE || "sin-configurar"}`;

    if (ruta === webhook && req.method === "GET") {
      const ok = url.searchParams.get("hub.mode") === "subscribe" && url.searchParams.get("hub.verify_token") === env.VERIFY_TOKEN;
      return new Response(ok ? url.searchParams.get("hub.challenge") : "no", { status: ok ? 200 : 403 });
    }
    if (ruta === webhook && req.method === "POST") {
      const cuerpo = await req.text();
      if (!(await firmaValida(req, env, cuerpo))) return new Response("firma", { status: 401 });
      let body;
      try { body = JSON.parse(cuerpo); } catch { return new Response("json", { status: 400 }); }
      const eventos = leerWebhook(body);
      // Se contesta 200 enseguida; el trabajo sigue en segundo plano.
      // En paralelo: si llegan varios mensajes juntos, todos se guardan antes de decidir a cuál responder.
      ctx.waitUntil(Promise.all(eventos.map((ev) => procesar(env, ev).catch((e) => console.error(e)))));
      return new Response("ok");
    }

    // ManyChat: la automatización "Respuesta por defecto" de WhatsApp hace una Solicitud externa a
    // /manychat/<WEBHOOK_CLAVE>/<línea> con el contacto y su último mensaje. Se contesta al instante
    // (ManyChat espera 10 segundos como mucho) y la respuesta sale después por la API de ManyChat.
    const mc = ruta.match(/^\/manychat\/([^/]+)\/([a-z0-9_-]+)$/i);
    if (mc && req.method === "POST") {
      if (mc[1] !== env.WEBHOOK_CLAVE) return new Response("No encontrado", { status: 404 });
      if (lineas(env)[mc[2]]?.proveedor !== "manychat") return json({ error: "línea" }, 400);
      let body;
      try { body = await req.json(); } catch { return json({ error: "json" }, 400); }
      const ev = leerManychat(body, mc[2]);
      if (!ev) return json({ error: "faltan subscriber_id o telefono" }, 400);
      ctx.waitUntil(procesar(env, ev).catch((e) => console.error(e)));
      return json({ ok: true });
    }

    if (ruta === "/api/leads" && req.method === "POST") {
      if (!conToken(req, env)) return json({ error: "token" }, 401);
      const lista = await req.json();
      return json({ cargados: await cargarLeads(env, Array.isArray(lista) ? lista : []) });
    }
    if (ruta === "/api/estado") {
      if (!conToken(req, env)) return json({ error: "token" }, 401);
      const { results } = await env.DB.prepare("SELECT slug, nombre, etapa, llego, resumen, ultimo_in, ultimo_out, contactado_at FROM leads WHERE etapa != 'sin_contactar'").all();
      return json({ embudo: await embudo(env), leads: results || [] });
    }

    if (ruta === "/login" && req.method === "POST") return login(req, env);
    if (ruta === "/" ) return Response.redirect(`${url.origin}/panel`, 302);
    if (ruta.startsWith("/panel")) {
      if (!(await autorizado(req, env))) return pantallaLogin();
      const m = ruta.match(/^\/panel\/lead\/([a-z0-9-]+)$/);
      return m ? panelLead(env, m[1]) : panel(env);
    }
    return new Response("No encontrado", { status: 404 });
  },

  async scheduled(evento, env, ctx) {
    ctx.waitUntil(cron(env, (texto) => avisarIvan(env, texto), Date.now(), responder));
  },
};
