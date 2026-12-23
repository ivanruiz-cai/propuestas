import { RECONTACTO_DIAS, EMPUJON_HORAS, HORA_LISTA_MANANA, HORA_REPORTE_NOCHE, ETAPAS, HORARIO } from "./config.js";
import { ahora, getEstado, setEstado, actualizar, cambiarEtapa, guardarMensaje, evento, historial } from "./db.js";
import { enviarTexto, linkWa } from "./whatsapp.js";
import { partes, hoy, dias, HORA, cuando } from "./tiempo.js";

const NOMBRE_ETAPA = {
  sin_contactar: "Sin contactar", contactado: "Contactados", respondio: "Respondieron", interesado: "Interesados",
  oferta: "Con precio", negociando: "Negociando", listo: "Quieren avanzar", pagado: "Pagaron", publicada: "Publicadas",
  perdido: "No les interesa", no_contactar: "No contactar", frio: "Sin respuesta",
};
export const nombreEtapa = (e) => NOMBRE_ETAPA[e] || e;

// Textos de recontacto (los manda Iván desde la app, con un toque).
export function textoRecontacto(l, n) {
  if (n === 1) return `Hola de nuevo, ¿pudieron ver la web que les armé? Les dejo otra vez el link: ${l.propuesta}`;
  return `Último mensaje así no los molesto: la web queda guardada a su nombre por si la quieren más adelante. Si prefieren que la baje, me avisan. ${l.propuesta}`;
}
export function textoRetomar(l) {
  return `Hola, ¿cómo vienen? Retomo lo de la web nueva de ${l.nombre}: si quieren, la dejamos lista esta semana. ${l.propuesta}`;
}

export async function embudo(env) {
  const { results } = await env.DB.prepare("SELECT etapa, llego, COUNT(*) AS n FROM leads GROUP BY etapa, llego").all();
  const llegaron = Object.fromEntries(ETAPAS.map((e) => [e, 0]));
  const actual = {};
  for (const r of results || []) {
    actual[r.etapa] = (actual[r.etapa] || 0) + r.n;
    const i = ETAPAS.indexOf(r.llego || "sin_contactar");
    for (let k = 0; k <= i; k++) llegaron[ETAPAS.at(k)] += r.n;
  }
  return { llegaron, actual };
}

export async function reporteDia(env, fecha = hoy()) {
  const desde = Date.parse(`${fecha}T00:00:00-03:00`);
  const cuenta = async (sql, ...b) => (await env.DB.prepare(sql).bind(...b).first())?.n || 0;
  const contactados = await cuenta("SELECT COUNT(DISTINCT clave) AS n FROM leads WHERE contactado_at >= ?", desde);
  const respondieron = await cuenta("SELECT COUNT(DISTINCT clave) AS n FROM mensajes WHERE dir = 'in' AND ts >= ?", desde);
  const respuestas = await cuenta("SELECT COUNT(*) AS n FROM mensajes WHERE dir = 'agente' AND ts >= ?", desde);
  const uso = await env.DB.prepare("SELECT llamadas, usd FROM uso WHERE fecha = ?").bind(fecha).first();
  const { results: calientes } = await env.DB.prepare("SELECT nombre, etapa, resumen FROM leads WHERE etapa IN ('listo','negociando','oferta') ORDER BY actualizado DESC LIMIT 8").all();
  const { llegaron } = await embudo(env);
  const lineas = [
    `Reporte del ${fecha.slice(8)}/${fecha.slice(5, 7)}`,
    `Contactaste: ${contactados} · Respondieron: ${respondieron} · Respuestas del agente: ${respuestas}`,
    `Costo del agente hoy: US$ ${(uso?.usd || 0).toFixed(3)} (${uso?.llamadas || 0} llamadas)`,
    "",
    "Embudo total:",
    `${llegaron.contactado} contactados → ${llegaron.respondio} respondieron → ${llegaron.interesado} interesados → ${llegaron.oferta} con precio → ${llegaron.listo} quieren avanzar → ${llegaron.pagado} pagaron`,
  ];
  if ((calientes || []).length) {
    lineas.push("", "Para mirar:");
    for (const c of calientes) lineas.push(`- ${c.nombre} (${nombreEtapa(c.etapa)}): ${c.resumen || ""}`);
  }
  if (env.PANEL_URL) lineas.push("", `Panel: ${env.PANEL_URL}`);
  return lineas.join("\n");
}

// Lista de la mañana: a quién recontactar hoy, con el link listo para mandar desde la app.
export async function listaRecontactos(env, ms = ahora()) {
  const { results } = await env.DB.prepare("SELECT * FROM leads WHERE etapa NOT IN ('no_contactar','perdido','pagado','publicada','listo')").all();
  const f = hoy(ms);
  const items = [];
  for (const l of results || []) {
    if (l.volver_a && l.volver_a <= f) {
      items.push(`- ${l.nombre}: pidieron que les escribas hoy. ${linkWa(l.phone, textoRetomar(l))}`);
      continue;
    }
    if (l.etapa === "contactado" && l.contactado_at && !l.ultimo_in) {
      const d = dias(l.contactado_at, ms);
      const n = RECONTACTO_DIAS.indexOf(d);
      if (n >= 0) items.push(`- ${l.nombre} (${n === 0 ? "2.º mensaje" : "3.º y último"}): ${linkWa(l.phone, textoRecontacto(l, n + 1))}`);
      continue;
    }
    if (["interesado", "oferta", "negociando"].includes(l.etapa) && l.ultimo_in && ms - l.ultimo_in > 24 * HORA && l.ultimo_out > l.ultimo_in && dias(l.ultimo_out, ms) === 3) {
      items.push(`- ${l.nombre} (${nombreEtapa(l.etapa)}, se enfrió): ${linkWa(l.phone, textoRetomar(l))}`);
    }
  }
  const sin = (await env.DB.prepare("SELECT COUNT(*) AS n FROM leads WHERE etapa = 'sin_contactar'").first())?.n || 0;
  const cab = items.length ? `Recontactos de hoy (${items.length}). Tocá cada link y mandá el mensaje desde la app:` : "Hoy no hay recontactos.";
  return `${cab}\n${items.join("\n")}\n\nQuedan ${sin} leads sin contactar en el dashboard.`.trim();
}

export async function fichaLead(env, l) {
  const msgs = await historial(env, l.clave, 6);
  return [
    `${l.nombre} · ${nombreEtapa(l.etapa)}${l.humano_hasta && l.humano_hasta > ahora() ? " · lo llevás vos" : ""}`,
    l.resumen ? `Resumen: ${l.resumen}` : "",
    `Propuesta: ${l.propuesta}`,
    `Último mensaje de ellos: ${cuando(l.ultimo_in)}`,
    "",
    ...msgs.map((m) => `${m.dir === "in" ? "Ellos" : m.dir === "agente" ? "Agente" : "Vos"}: ${m.texto}`),
    "",
    `Chat: ${linkWa(l.phone, "")}`,
  ].filter((x) => x !== "").join("\n");
}

export const ayuda = () => [
  "Comandos:",
  "estado → reporte del día y embudo",
  "hoy → a quién recontactar hoy",
  "envie 10 → marca como contactados los 10 primeros de la lista (o envie slug1 slug2)",
  "lead <slug> → cómo va un lead",
  "tomo <slug> → lo llevás vos; suelto <slug> → vuelve el agente",
  "pagado <slug> · publicada <slug> · perdido <slug>",
  "nota <slug>: texto → algo que el agente tiene que saber",
  "pausa · seguir → apaga o prende el agente",
].join("\n");

const EMPUJON = {
  respondio: "¿Pudieron ver la propuesta? Cualquier duda me escriben por acá.",
  interesado: "Quedo atento por si tienen alguna pregunta sobre la web.",
  oferta: "¿Les quedó alguna duda sobre el precio o lo que incluye?",
  negociando: "Cualquier cosa que necesiten para decidir, me escriben por acá.",
};

// Corre cada 15 minutos.
// avisarIvan(texto): función que le manda un aviso a Iván.
export async function cron(env, avisarIvan, ms = ahora(), responder = null) {
  const { fecha, hora } = partes(ms);

  // 0. Lo que escribieron fuera de horario (o quedó sin responder por un error): se contesta apenas abre,
  //    mientras la ventana gratis de 24 h sigue abierta. Solo mensajes de hace más de 2 minutos, para no pisar al webhook.
  if (responder && hora >= HORARIO.desde && hora < HORARIO.hasta && (await getEstado(env, "pausa")) !== "1") {
    const { results } = await env.DB.prepare(`SELECT * FROM leads WHERE etapa IN ('respondio','interesado','oferta','negociando')
      AND ultimo_in IS NOT NULL AND ultimo_in > COALESCE(atendido_in, 0) AND (humano_hasta IS NULL OR humano_hasta < ?)
      AND ? - ultimo_in BETWEEN ? AND ? AND linea IS NOT NULL ORDER BY ultimo_in LIMIT 20`).bind(ms, ms, 2 * 60e3, 23 * HORA).all();
    for (const l of results || []) {
      try { await responder(env, l, l.linea, { fueraDeHorario: !enHorarioEn(l.ultimo_in) }); }
      catch (e) { await evento(env, l.clave, "error", String(e).slice(0, 300)); }
    }
  }

  // 1. Un único empujón dentro de la ventana gratis de 24 h, de 9 a 21.
  if (hora >= 9 && hora < 21) {
    const { results } = await env.DB.prepare(`SELECT * FROM leads WHERE etapa IN ('respondio','interesado','oferta','negociando')
      AND ultimo_in IS NOT NULL AND ultimo_out > ultimo_in AND empujon_at IS NULL AND (humano_hasta IS NULL OR humano_hasta < ?)
      AND ? - ultimo_in BETWEEN ? AND ?`).bind(ms, ms, EMPUJON_HORAS * HORA, 23.5 * HORA).all();
    for (const l of results || []) {
      const t = EMPUJON[l.etapa];
      if (!t || !l.linea) continue;
      try {
        const wamid = await enviarTexto(env, l.linea, l.phone, t);
        await guardarMensaje(env, l.clave, "agente", t, ms, wamid);
        await actualizar(env, l.clave, { empujon_at: ms, ultimo_out: ms });
        await evento(env, l.clave, "empujon", l.etapa);
      } catch (e) { await evento(env, l.clave, "error", String(e).slice(0, 300)); }
    }
  }

  // 2. Sin respuesta después del último recontacto: pasa a "Sin respuesta".
  const limite = ms - (Math.max(...RECONTACTO_DIAS) + 3) * 24 * HORA;
  const { results: frios } = await env.DB.prepare("SELECT * FROM leads WHERE etapa = 'contactado' AND ultimo_in IS NULL AND contactado_at < ?").bind(limite).all();
  for (const l of frios || []) await cambiarEtapa(env, l, "frio");

  // 3. Lista de la mañana y reporte de la noche, una vez por día.
  if (hora >= HORA_LISTA_MANANA && (await getEstado(env, "lista_fecha")) !== fecha) {
    await setEstado(env, "lista_fecha", fecha);
    const noche = await getEstado(env, "avisos_pendientes", "");
    if (noche) await setEstado(env, "avisos_pendientes", "");
    await avisarIvan(`${noche ? `Mientras dormías:\n${noche}\n\n` : ""}${await listaRecontactos(env, ms)}`);
  }
  if (hora >= HORA_REPORTE_NOCHE && (await getEstado(env, "reporte_fecha")) !== fecha) {
    await setEstado(env, "reporte_fecha", fecha);
    await avisarIvan(await reporteDia(env, fecha));
  }
}

function enHorarioEn(ms) { const h = partes(ms).hora; return h >= HORARIO.desde && h < HORARIO.hasta; }
