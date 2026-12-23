import { PAUSA_SI_ESCRIBE_IVAN_HORAS, HORARIO } from "./config.js";
import { ahora, clave, lead, leadPorSlug, actualizar, cambiarEtapa, guardarMensaje, evento, getEstado, setEstado, historial } from "./db.js";
import { enviarTexto, enviarPlantilla, leidoYEscribiendo, lineaPorDefecto, linkWa, recordarContactoMc } from "./whatsapp.js";
import { decidir } from "./claude.js";
import { reporteDia, listaRecontactos, ayuda, fichaLead } from "./reportes.js";
import { HORA, partes } from "./tiempo.js";

export const enHorario = (ms = Date.now()) => { const h = partes(ms).hora; return h >= HORARIO.desde && h < HORARIO.hasta; };

const dormir = (ms) => new Promise((r) => setTimeout(r, ms));
const esIvan = (env, phone) => env.IVAN_PHONE && clave(phone) === clave(env.IVAN_PHONE);

export async function procesar(env, ev) {
  if (ev.tipo === "estado") {
    if (ev.estado === "failed") await evento(env, clave(ev.para), "envio_fallido", ev.wamid);
    return;
  }
  if (ev.tipo === "eco") return eco(env, ev);
  if (ev.tipo === "entrante") {
    if (ev.sub) await recordarContactoMc(env, ev.lineaId, ev.de, ev.sub);
    if (esIvan(env, ev.de)) return comandoIvan(env, ev);
    return entrante(env, ev);
  }
}

// Iván escribió desde la app del celular (coexistencia).
async function eco(env, ev) {
  const l = await lead(env, ev.para);
  if (!l) return;
  const nuevo = await guardarMensaje(env, l.clave, "ivan", ev.texto, ev.ts, ev.wamid);
  if (!nuevo) return;
  const campos = { ultimo_out: ev.ts, linea: l.linea || ev.lineaId };
  if (["sin_contactar", "frio"].includes(l.etapa) || (l.etapa === "contactado" && !l.ultimo_in)) {
    if (l.etapa !== "contactado") await cambiarEtapa(env, l, "contactado", { contactado_at: ev.ts });
    else if (!l.contactado_at) campos.contactado_at = ev.ts;
  } else {
    // Ya hay conversación: Iván tomó la palabra, el agente se calla un rato.
    campos.humano_hasta = ev.ts + PAUSA_SI_ESCRIBE_IVAN_HORAS * HORA;
  }
  await actualizar(env, l.clave, campos);
}

async function entrante(env, ev) {
  let l = await lead(env, ev.de);
  if (!l) return; // no es un lead: puede ser cualquier contacto de la línea, no se toca
  const nuevo = await guardarMensaje(env, l.clave, "in", ev.texto, ev.ts, ev.wamid);
  if (!nuevo) return;
  await actualizar(env, l.clave, { ultimo_in: ev.ts, linea: l.linea || ev.lineaId, empujon_at: null });
  if (["sin_contactar", "contactado", "frio"].includes(l.etapa)) await cambiarEtapa(env, l, "respondio");
  l = await lead(env, ev.de);

  if (l.etapa === "no_contactar") return;
  if (["listo", "pagado", "publicada"].includes(l.etapa) || (l.humano_hasta && l.humano_hasta > ahora())) {
    await avisarIvan(env, `${l.nombre} escribió: "${recortar(ev.texto, 160)}". Lo estás llevando vos. ${linkWa(l.phone, "")}`);
    return;
  }
  if ((await getEstado(env, "pausa")) === "1") {
    await evento(env, l.clave, "sin_responder_pausa", "");
    return;
  }

  // Fuera de horario no se responde: el cron lo contesta apenas abre, dentro de la ventana gratis.
  if (!enHorario(ev.ts)) {
    await evento(env, l.clave, "fuera_de_horario", recortar(ev.texto, 80));
    return;
  }

  const linea = l.linea || ev.lineaId || lineaPorDefecto(env);
  await leidoYEscribiendo(env, linea, ev.wamid);

  // Si mandan varios mensajes seguidos, se responde una sola vez, al último.
  await dormir(Number(env.ESPERA_MS ?? 8000));
  const ult = await env.DB.prepare("SELECT wamid FROM mensajes WHERE clave = ? AND dir = 'in' ORDER BY ts DESC, id DESC LIMIT 1").bind(l.clave).first();
  if (ult && ult.wamid !== ev.wamid) return;

  await responder(env, await lead(env, ev.de), linea);
}

// Decide y manda la respuesta a un lead. La usan el webhook (en el momento) y el cron (lo que llegó de noche).
export async function responder(env, l, linea, opciones = {}) {
  await actualizar(env, l.clave, { atendido_in: l.ultimo_in });
  let d;
  try {
    d = await decidir(env, opciones.fueraDeHorario ? { ...l, _fuera_de_horario: l.ultimo_in } : l);
  } catch (e) {
    await evento(env, l.clave, "error", String(e).slice(0, 300));
    await avisarIvan(env, `No pude responderle a ${l.nombre} (${String(e).slice(0, 80)}). Respondé vos: ${linkWa(l.phone, "")}`);
    return;
  }

  for (const [i, texto] of d.mensajes.entries()) {
    if (i) await dormir(Number(env.ENTRE_MENSAJES_MS ?? 1500));
    const wamid = await enviarTexto(env, linea, l.phone, texto);
    await guardarMensaje(env, l.clave, "agente", texto, ahora(), wamid);
  }
  const campos = { resumen: d.resumen || l.resumen };
  if (d.mensajes.length) campos.ultimo_out = ahora();
  if (d.volver_a_escribir) campos.volver_a = d.volver_a_escribir;
  if (d.bajar_vista_previa) campos.vista_bajada = 1;
  await cambiarEtapa(env, l, d.etapa || l.etapa, campos);
  await evento(env, l.clave, "respuesta", `${d.modelo} · US$ ${d.usd.toFixed(5)}`);

  const avisos = [];
  if (d.etapa === "listo") avisos.push(`URGENTE: ${l.nombre} quiere avanzar. Mandale los datos de pago.`);
  if (d.bajar_vista_previa) avisos.push(`Bajar la vista previa de ${l.nombre} (${l.slug}).`);
  if (d.etapa === "no_contactar") avisos.push(`${l.nombre} pidió que no le escribamos más.`);
  if (d.avisar_a_ivan && d.motivo_aviso && d.etapa !== "listo") avisos.push(`${l.nombre}: ${d.motivo_aviso}`);
  if (avisos.length) await avisarIvan(env, `${[...new Set(avisos)].join(" ")} Chat: ${linkWa(l.phone, "")}`, { urgente: d.etapa === "listo" });
}

// Iván le escribe al agente desde su número personal. Abrir la charla deja la ventana de 24 h abierta: los avisos salen gratis.
async function comandoIvan(env, ev) {
  await setEstado(env, "ivan_ultimo_in", ev.ts);
  const linea = ev.lineaId || lineaPorDefecto(env);
  const t = (ev.texto || "").trim();
  const [cmd, ...resto] = t.split(/\s+/);
  const arg = resto.join(" ");
  const c = (cmd || "").toLowerCase();
  let r;
  const conLead = async (fn) => {
    const slug = arg.split(":")[0].trim().toLowerCase();
    const l = slug && (await leadPorSlug(env, slug));
    return l ? fn(l) : `No encuentro el lead "${slug}". Escribí "ayuda" para ver los comandos.`;
  };
  if (["estado", "reporte", "resumen"].includes(c)) r = await reporteDia(env);
  else if (c === "hoy") r = await listaRecontactos(env);
  else if (c === "lead") r = await conLead((l) => fichaLead(env, l));
  else if (c === "tomo") r = await conLead(async (l) => { await actualizar(env, l.clave, { humano_hasta: ahora() + 30 * 24 * HORA }); return `Listo: ${l.nombre} queda en tus manos. El agente no le responde hasta que escribas "suelto ${l.slug}".`; });
  else if (c === "suelto") r = await conLead(async (l) => { await actualizar(env, l.clave, { humano_hasta: null }); return `El agente vuelve a responderle a ${l.nombre}.`; });
  else if (["pagado", "publicada", "perdido", "listo"].includes(c)) r = await conLead(async (l) => { await cambiarEtapa(env, l, c); return `${l.nombre}: etapa ${c}.`; });
  else if (c === "nota") r = await conLead(async (l) => { const n = arg.split(":").slice(1).join(":").trim(); await actualizar(env, l.clave, { notas: n }); return `Nota guardada para ${l.nombre}. El agente la va a tener en cuenta.`; });
  else if (["envie", "envié", "enviados"].includes(c)) r = await marcarEnviados(env, arg);
  else if (c === "pausa") { await setEstado(env, "pausa", "1"); r = "Agente en pausa: no responde a nadie hasta que escribas \"seguir\"."; }
  else if (c === "seguir") { await setEstado(env, "pausa", "0"); r = "El agente vuelve a responder."; }
  else r = ayuda();

  const pendientes = await getEstado(env, "avisos_pendientes", "");
  if (pendientes) {
    r = `Avisos que quedaron pendientes:\n${pendientes}\n\n${r}`;
    await setEstado(env, "avisos_pendientes", "");
  }
  for (const parte of partir(r)) await enviarTexto(env, linea, ev.de, parte);
}

// "envie 10" marca como contactados los 10 primeros sin contactar (mismo orden que el dashboard, por puntaje).
// "envie chudnovsky picasso" marca esos. Sirve cuando la línea no avisa sola lo que mandaste desde la app.
async function marcarEnviados(env, arg) {
  const t = (arg || "").trim().toLowerCase();
  let lista = [];
  if (/^\d+$/.test(t)) {
    const { results } = await env.DB.prepare("SELECT * FROM leads WHERE etapa = 'sin_contactar' ORDER BY puntaje DESC, nombre LIMIT ?").bind(Number(t)).all();
    lista = results || [];
  } else {
    for (const slug of t.split(/[\s,]+/).filter(Boolean)) { const l = await leadPorSlug(env, slug); if (l) lista.push(l); }
  }
  for (const l of lista) if (l.etapa === "sin_contactar") await cambiarEtapa(env, l, "contactado", { contactado_at: ahora() });
  return lista.length ? `Marqué ${lista.length} como contactados: ${lista.map((l) => l.slug).join(", ")}. Los recontactos te aparecen en la lista de las 9.` : 'No encontré a quién marcar. Escribí "envie 10" o "envie slug1 slug2".';
}

export async function avisarIvan(env, texto, opciones = {}) {
  await evento(env, null, "aviso", texto);
  if (!env.IVAN_PHONE) return;
  // De noche no se le escribe a Iván salvo que sea urgente: queda para la lista de las 9.
  if (!opciones.urgente && !enHorario()) {
    const prev = await getEstado(env, "avisos_pendientes", "");
    await setEstado(env, "avisos_pendientes", `${prev ? prev + "\n" : ""}- ${texto}`.slice(-3500));
    return;
  }
  const linea = lineaPorDefecto(env);
  const ultimo = Number(await getEstado(env, "ivan_ultimo_in", 0));
  try {
    if (ahora() - ultimo < 23.5 * HORA) {
      await enviarTexto(env, linea, env.IVAN_PHONE, texto);
      return;
    }
  } catch (e) {
    await evento(env, null, "error_aviso", String(e).slice(0, 300));
  }
  // Ventana cerrada: se guarda el aviso completo y se manda una plantilla corta (unos US$ 0,03).
  // Cuando Iván contesta cualquier cosa, recibe todo lo pendiente gratis.
  const prev = await getEstado(env, "avisos_pendientes", "");
  await setEstado(env, "avisos_pendientes", `${prev ? prev + "\n" : ""}- ${texto}`.slice(-3500));
  if (env.PLANTILLA_AVISO && !prev) {
    try {
      await enviarPlantilla(env, linea, env.IVAN_PHONE, env.PLANTILLA_AVISO, [recortar(unaLinea(texto), 180)]);
    } catch (e) {
      await evento(env, null, "error_aviso", String(e).slice(0, 300));
    }
  }
}

const recortar = (s, n) => (s || "").length > n ? s.slice(0, n - 1) + "…" : s || "";
const unaLinea = (s) => recortar(String(s).replace(/\s+/g, " "), 900);
function partir(t, n = 3500) {
  const out = [];
  let s = String(t);
  while (s.length > n) { const i = s.lastIndexOf("\n", n); out.push(s.slice(0, i > 0 ? i : n)); s = s.slice(i > 0 ? i + 1 : n); }
  out.push(s);
  return out;
}

export { historial };
