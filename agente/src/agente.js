import { PAUSA_SI_ESCRIBE_IVAN_HORAS } from "./config.js";
import { ahora, clave, lead, leadPorSlug, actualizar, cambiarEtapa, guardarMensaje, evento, getEstado, setEstado, historial } from "./db.js";
import { enviarTexto, enviarPlantilla, leidoYEscribiendo, lineaPorDefecto, linkWa } from "./whatsapp.js";
import { decidir } from "./claude.js";
import { reporteDia, listaRecontactos, ayuda, fichaLead } from "./reportes.js";
import { HORA } from "./tiempo.js";

const dormir = (ms) => new Promise((r) => setTimeout(r, ms));
const esIvan = (env, phone) => env.IVAN_PHONE && clave(phone) === clave(env.IVAN_PHONE);

export async function procesar(env, ev) {
  if (ev.tipo === "estado") {
    if (ev.estado === "failed") await evento(env, clave(ev.para), "envio_fallido", ev.wamid);
    return;
  }
  if (ev.tipo === "eco") return eco(env, ev);
  if (ev.tipo === "entrante") {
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

  const linea = l.linea || ev.lineaId || lineaPorDefecto(env);
  await leidoYEscribiendo(env, linea, ev.wamid);

  // Si mandan varios mensajes seguidos, se responde una sola vez, al último.
  await dormir(Number(env.ESPERA_MS ?? 8000));
  const ult = await env.DB.prepare("SELECT wamid FROM mensajes WHERE clave = ? AND dir = 'in' ORDER BY ts DESC, id DESC LIMIT 1").bind(l.clave).first();
  if (ult && ult.wamid !== ev.wamid) return;

  let d;
  try {
    d = await decidir(env, l);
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
  if (avisos.length) await avisarIvan(env, `${[...new Set(avisos)].join(" ")} Chat: ${linkWa(l.phone, "")}`);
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

export async function avisarIvan(env, texto) {
  await evento(env, null, "aviso", texto);
  if (!env.IVAN_PHONE) return;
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
