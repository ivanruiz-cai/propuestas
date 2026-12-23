// Envío por WhatsApp con tres proveedores posibles:
// - "manychat": la línea está conectada a ManyChat (coexistencia). Se responde con la API de ManyChat.
// - "360dialog" o "meta": la API oficial de WhatsApp (Cloud API), con el mismo formato de mensaje.
//
// env.LINEAS (texto JSON), una entrada por línea:
// {"a": {"nombre": "Línea A", "proveedor": "manychat", "secreto": "MC_TOKEN_A", "flujo_aviso": "content2026..."}}
// {"<phone_number_id>": {"nombre": "Línea A", "proveedor": "360dialog", "secreto": "WA_CLAVE_A"}}
// "secreto" es el nombre de la variable secreta de Cloudflare que tiene la clave de esa línea.
import { getEstado, setEstado, clave } from "./db.js";

const MC = "https://api.manychat.com/fb";
const claveMc = (lineaId, phone) => `mc:${lineaId}:${clave(phone)}`;

// ManyChat no responde por número sino por id de contacto: se guarda la primera vez que el contacto escribe.
export async function recordarContactoMc(env, lineaId, phone, subscriberId) {
  if (phone && subscriberId) await setEstado(env, claveMc(lineaId, phone), subscriberId);
}

async function manychat(env, l, ruta, cuerpo) {
  const token = env[l.secreto];
  if (!token) throw new Error(`Falta el secreto ${l.secreto}`);
  const r = await fetch(`${MC}${ruta}`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
    body: JSON.stringify(cuerpo),
  });
  const j = await r.json().catch(() => ({}));
  if (!r.ok || j.status === "error") throw new Error(`ManyChat ${r.status}: ${JSON.stringify(j).slice(0, 300)}`);
  return j;
}

async function idMc(env, lineaId, to) {
  const id = await getEstado(env, claveMc(lineaId, to));
  if (!id) throw new Error(`ManyChat todavía no conoce a ${to} en ${lineaId}: tiene que escribir primero`);
  return /^\d+$/.test(id) ? Number(id) : id;
}

export function lineas(env) {
  try { return JSON.parse(env.LINEAS || "{}"); } catch { return {}; }
}

export function lineaPorDefecto(env) {
  const ids = Object.keys(lineas(env));
  return env.LINEA_REPORTES || ids[0] || null;
}

async function llamar(env, lineaId, cuerpo) {
  const l = lineas(env)[lineaId];
  if (!l) throw new Error(`Línea desconocida: ${lineaId}`);
  const clave = env[l.secreto];
  if (!clave) throw new Error(`Falta el secreto ${l.secreto}`);
  const v = env.GRAPH_VERSION || "v23.0";
  const [url, headers] = l.proveedor === "360dialog"
    ? ["https://waba-v2.360dialog.io/messages", { "D360-API-KEY": clave }]
    : [`https://graph.facebook.com/${v}/${lineaId}/messages`, { Authorization: `Bearer ${clave}` }];
  const r = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...headers },
    body: JSON.stringify({ messaging_product: "whatsapp", ...cuerpo }),
  });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(`WhatsApp ${r.status}: ${JSON.stringify(j).slice(0, 300)}`);
  return j;
}

export async function enviarTexto(env, lineaId, to, texto) {
  const l = lineas(env)[lineaId];
  if (l?.proveedor === "manychat") {
    const subscriber_id = await idMc(env, lineaId, to);
    await manychat(env, l, "/sending/sendContent", {
      subscriber_id, data: { version: "v2", content: { type: "whatsapp", messages: [{ type: "text", text: texto }] } },
    });
    return null;
  }
  const j = await llamar(env, lineaId, { recipient_type: "individual", to, type: "text", text: { preview_url: true, body: texto } });
  return j.messages?.[0]?.id || null;
}

// Plantilla aprobada por Meta (para escribirle a Iván fuera de la ventana de 24 h).
export async function enviarPlantilla(env, lineaId, to, nombre, parametros = []) {
  const l = lineas(env)[lineaId];
  if (l?.proveedor === "manychat") {
    // En ManyChat la plantilla vive en un flujo: se carga el texto en un campo y se dispara el flujo.
    if (!l.flujo_aviso) throw new Error("Falta flujo_aviso en la línea de ManyChat");
    const subscriber_id = await idMc(env, lineaId, to);
    if (parametros.length) await manychat(env, l, "/subscriber/setCustomFieldByName", { subscriber_id, field_name: l.campo_aviso || "aviso_agente", field_value: parametros[0] });
    await manychat(env, l, "/sending/sendFlow", { subscriber_id, flow_ns: l.flujo_aviso });
    return null;
  }
  const j = await llamar(env, lineaId, {
    to, type: "template",
    template: {
      name: nombre, language: { code: env.PLANTILLA_IDIOMA || "es_AR" },
      components: parametros.length ? [{ type: "body", parameters: parametros.map((t) => ({ type: "text", text: t })) }] : [],
    },
  });
  return j.messages?.[0]?.id || null;
}

// Marca como leído y muestra "escribiendo…" mientras el agente piensa.
export async function leidoYEscribiendo(env, lineaId, wamid) {
  if (lineas(env)[lineaId]?.proveedor === "manychat") return; // ManyChat no lo permite por API
  try {
    await llamar(env, lineaId, { status: "read", message_id: wamid, typing_indicator: { type: "text" } });
  } catch { /* no es grave */ }
}

// Lee el webhook de Meta o 360dialog y devuelve eventos simples.
export function leerWebhook(body) {
  const out = [];
  const entradas = body?.entry || [];
  for (const e of entradas) {
    for (const ch of e.changes || []) {
      const v = ch.value || {};
      const lineaId = v.metadata?.phone_number_id || null;
      for (const m of v.messages || []) {
        out.push({ tipo: "entrante", lineaId, de: m.from, wamid: m.id, ts: Number(m.timestamp) * 1000 || Date.now(), texto: textoDe(m) });
      }
      // Coexistencia: lo que Iván manda desde la app del celular llega como "eco".
      for (const m of v.message_echoes || []) {
        out.push({ tipo: "eco", lineaId, para: m.to, wamid: m.id, ts: Number(m.timestamp) * 1000 || Date.now(), texto: textoDe(m) });
      }
      for (const s of v.statuses || []) {
        out.push({ tipo: "estado", lineaId, para: s.recipient_id, wamid: s.id, estado: s.status, ts: Number(s.timestamp) * 1000 || Date.now() });
      }
    }
  }
  return out;
}

function textoDe(m) {
  switch (m.type) {
    case "text": return m.text?.body || "";
    case "button": return m.button?.text || "";
    case "interactive": return m.interactive?.button_reply?.title || m.interactive?.list_reply?.title || "";
    case "image": return `[imagen] ${m.image?.caption || ""}`.trim();
    case "document": return `[documento] ${m.document?.filename || ""}`.trim();
    case "audio": return "[audio]";
    case "video": return "[video]";
    case "sticker": return "[sticker]";
    case "location": return "[ubicación]";
    case "reaction": return `[reacción ${m.reaction?.emoji || ""}]`;
    default: return `[${m.type}]`;
  }
}

export const linkWa = (phone, texto) => `https://wa.me/${String(phone).replace(/\D/g, "")}?text=${encodeURIComponent(texto)}`;

// Lo que manda la "Solicitud externa" de ManyChat. Acepta los campos propios o los "datos completos del contacto".
export function leerManychat(body, lineaId) {
  const b = body || {};
  const c = b.contact || b.contacto || b;
  const sub = b.subscriber_id ?? c.id ?? null;
  const de = String(b.telefono || c.whatsapp_phone || c.phone || "").replace(/\D/g, "");
  const texto = String(b.texto ?? c.last_input_text ?? b.text ?? "").trim();
  if (!sub || !de) return null;
  const ts = Date.now();
  return { tipo: "entrante", lineaId, de, sub: String(sub), texto, ts, wamid: `mc-${sub}-${ts}-${Math.random().toString(36).slice(2, 7)}` };
}
