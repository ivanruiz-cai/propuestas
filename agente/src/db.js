import { ETAPAS } from "./config.js";

export const ahora = () => Date.now();
export const clave = (phone) => String(phone || "").replace(/\D/g, "").slice(-10);

export async function getEstado(env, k, def = null) {
  const r = await env.DB.prepare("SELECT v FROM estado WHERE k = ?").bind(k).first();
  return r ? r.v : def;
}
export async function setEstado(env, k, v) {
  await env.DB.prepare("INSERT INTO estado (k, v) VALUES (?, ?) ON CONFLICT(k) DO UPDATE SET v = excluded.v")
    .bind(k, v == null ? null : String(v)).run();
}

export async function lead(env, phone) {
  return env.DB.prepare("SELECT * FROM leads WHERE clave = ?").bind(clave(phone)).first();
}
export async function leadPorSlug(env, slug) {
  return env.DB.prepare("SELECT * FROM leads WHERE slug = ?").bind(slug).first();
}

export async function actualizar(env, k, campos) {
  const keys = Object.keys(campos);
  if (!keys.length) return;
  const set = keys.map((c) => `${c} = ?`).join(", ");
  await env.DB.prepare(`UPDATE leads SET ${set}, actualizado = ? WHERE clave = ?`)
    .bind(...keys.map((c) => campos[c]), ahora(), k).run();
}

// Cambia de etapa y guarda la más alta alcanzada (para el embudo).
export async function cambiarEtapa(env, l, etapa, extra = {}) {
  const campos = { etapa, ...extra };
  const i = ETAPAS.indexOf(etapa), j = ETAPAS.indexOf(l.llego || "sin_contactar");
  if (i > j) campos.llego = etapa;
  await actualizar(env, l.clave, campos);
  if (etapa !== l.etapa) await evento(env, l.clave, "etapa", `${l.etapa || "-"} → ${etapa}`);
}

export async function guardarMensaje(env, k, dir, texto, ts, wamid = null) {
  try {
    await env.DB.prepare("INSERT INTO mensajes (clave, dir, texto, ts, wamid) VALUES (?, ?, ?, ?, ?)")
      .bind(k, dir, texto, ts, wamid).run();
    return true;
  } catch (e) {
    if (String(e).includes("UNIQUE")) return false; // mensaje repetido por el webhook
    throw e;
  }
}

export async function historial(env, k, max) {
  const { results } = await env.DB.prepare("SELECT dir, texto, ts FROM mensajes WHERE clave = ? ORDER BY ts DESC, id DESC LIMIT ?")
    .bind(k, max).all();
  return (results || []).reverse();
}

export async function evento(env, k, tipo, detalle) {
  await env.DB.prepare("INSERT INTO eventos (clave, tipo, detalle, ts) VALUES (?, ?, ?, ?)").bind(k, tipo, detalle || "", ahora()).run();
}

// Carga o actualiza los leads que vienen de la fábrica (salida/leads.json), sin pisar la conversación.
export async function cargarLeads(env, lista) {
  let n = 0;
  for (const x of lista) {
    if (!x.whatsapp) continue;
    const k = clave(x.whatsapp);
    await env.DB.prepare(`INSERT INTO leads (clave, phone, slug, nombre, rubro, barrio, propuesta, web_nueva, cel_antes_s, cel_antes_nota, cel_despues_s, sin_web, puntaje, mensaje1, actualizado)
      VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
      ON CONFLICT(clave) DO UPDATE SET phone = excluded.phone, slug = excluded.slug, nombre = excluded.nombre, rubro = excluded.rubro,
        barrio = excluded.barrio, propuesta = excluded.propuesta, web_nueva = excluded.web_nueva, cel_antes_s = excluded.cel_antes_s,
        cel_antes_nota = excluded.cel_antes_nota, cel_despues_s = excluded.cel_despues_s, sin_web = excluded.sin_web,
        puntaje = excluded.puntaje, mensaje1 = excluded.mensaje1, actualizado = excluded.actualizado`)
      .bind(k, String(x.whatsapp).replace(/\D/g, ""), x.slug, x.nombre, x.rubro_id || "escribania", x.barrio || "", x.propuesta || "", x.web_nueva || "",
        x.cel_antes_s ?? null, x.cel_antes_nota ?? null, x.cel_despues_s ?? null, x.sin_web ? 1 : 0, x.puntaje ?? null, x.mensaje || "", ahora())
      .run();
    n++;
  }
  return n;
}

export async function registrarUso(env, fecha, u, usd) {
  await env.DB.prepare(`INSERT INTO uso (fecha, llamadas, tokens_in, tokens_out, cache_leidos, usd) VALUES (?, 1, ?, ?, ?, ?)
    ON CONFLICT(fecha) DO UPDATE SET llamadas = llamadas + 1, tokens_in = tokens_in + excluded.tokens_in,
    tokens_out = tokens_out + excluded.tokens_out, cache_leidos = cache_leidos + excluded.cache_leidos, usd = usd + excluded.usd`)
    .bind(fecha, u.input_tokens || 0, u.output_tokens || 0, u.cache_read_input_tokens || 0, usd).run();
}
