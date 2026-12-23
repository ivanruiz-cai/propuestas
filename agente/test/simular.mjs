// Simulador: corre el agente completo en la compu, sin WhatsApp ni Claude reales.
// Base de datos SQLite en memoria (igual a D1), WhatsApp y Claude simulados.
import { DatabaseSync } from "node:sqlite";
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
import worker from "../src/index.js";
import { cron } from "../src/reportes.js";
import { avisarIvan, responder } from "../src/agente.js";
import { tarjeta, sistema } from "../src/prompt.js";

// --- D1 sobre SQLite ---
const sql = new DatabaseSync(":memory:");
sql.exec(readFileSync(new URL("../schema.sql", import.meta.url), "utf8"));
const DB = {
  prepare(q) {
    let args = [];
    const st = sql.prepare(q);
    const api = {
      bind(...a) { args = a.map((x) => (x === undefined ? null : x)); return api; },
      async first() { return st.get(...args) ?? null; },
      async all() { return { results: st.all(...args) }; },
      async run() { return st.run(...args); },
    };
    return api;
  },
};

// --- Reloj fijo: miércoles a las 10 de Buenos Aires, avanza 1 segundo por consulta ---
const BASE = Date.parse("2026-12-23T13:00:00Z");
let reloj = BASE;
Date.now = () => (reloj += 1000);
const irA = (ms) => { reloj = ms; };

// --- WhatsApp simulado ---
const enviados = [];
globalThis.fetch = async (url, opt) => {
  const b = JSON.parse(opt.body);
  if (b.status === "read") return new Response("{}", { status: 200 });
  if (String(url).includes("api.manychat.com")) {
    const ruta = String(url).split("/fb")[1];
    enviados.push({ url: String(url), to: "mc:" + b.subscriber_id, tipo: ruta, texto: b.data?.content?.messages?.[0]?.text || b.field_value || b.flow_ns || "" });
    return new Response(JSON.stringify({ status: "success" }), { status: 200 });
  }
  enviados.push({ url: String(url), to: b.to, tipo: b.type, texto: b.text?.body || `[plantilla ${b.template?.name}] ${b.template?.components?.[0]?.parameters?.[0]?.text || ""}` });
  return new Response(JSON.stringify({ messages: [{ id: "wamid.out" + enviados.length }] }), { status: 200 });
};

// --- Claude simulado: decide por palabras clave del último mensaje ---
const llamadasClaude = [];
const claude = async (body) => {
  llamadasClaude.push(body);
  const u = body.messages[0].content;
  const ultimo = u.split("\n").filter((l) => l.startsWith("NEGOCIO:")).at(-1) || "";
  let r = { mensajes: ["Gracias por responder. ¿Pudieron ver la web en el link de la propuesta?"], etapa: "respondio", avisar_a_ivan: false, bajar_vista_previa: false, resumen: "Respondió, falta que vea la propuesta" };
  if (/cuánto|precio/i.test(ultimo)) r = { mensajes: ["La web publicada sale ARS 290.000.", "¿Quieren que avancemos?"], etapa: "oferta", avisar_a_ivan: false, bajar_vista_previa: false, resumen: "Preguntó el precio, se lo dimos" };
  if (/avancemos|dale/i.test(ultimo)) r = { mensajes: ["Genial. Iván les manda hoy los datos para la seña."], etapa: "listo", avisar_a_ivan: true, motivo_aviso: "Acepta el precio", bajar_vista_previa: false, resumen: "Quiere avanzar" };
  if (/no me escriban/i.test(ultimo)) r = { mensajes: ["Disculpen la molestia, no les escribimos más y bajamos la vista previa hoy."], etapa: "no_contactar", avisar_a_ivan: true, motivo_aviso: "Pidió no ser contactado", bajar_vista_previa: true, resumen: "No quiere contacto" };
  return { content: [{ type: "tool_use", name: "responder", input: r }], usage: { input_tokens: 420, output_tokens: 90, cache_read_input_tokens: 2600 } };
};

const IVAN = "5491100000001";
const env = {
  DB, __claude: claude, ESPERA_MS: "30", ENTRE_MENSAJES_MS: "0",
  LINEAS: JSON.stringify({ "111": { nombre: "Línea A", proveedor: "meta", secreto: "WA_A" }, "222": { nombre: "Línea B", proveedor: "360dialog", secreto: "WA_B" }, "mc": { nombre: "Línea ManyChat", proveedor: "manychat", secreto: "MC_TOKEN", flujo_aviso: "content20261223" } }),
  WA_A: "x", WA_B: "y", MC_TOKEN: "m", IVAN_PHONE: IVAN, WEBHOOK_CLAVE: "secreta", VERIFY_TOKEN: "vt", AGENTE_TOKEN: "tok", PANEL_CLAVE: "clave-panel",
  PLANTILLA_AVISO: "aviso_agente", PANEL_URL: "https://x/panel",
};
const pendientes = [];
const ctx = { waitUntil: (p) => pendientes.push(p) };
const esperar = async () => { while (pendientes.length) await pendientes.shift(); };

let n = 0;
const wh = (value) => ({ entry: [{ changes: [{ value: { metadata: { phone_number_id: value.linea || "111" }, ...value } }] }] });
async function post(cuerpo) {
  const r = await worker.fetch(new Request("https://agente/webhook/secreta", { method: "POST", body: JSON.stringify(cuerpo) }), env, ctx);
  assert.equal(r.status, 200);
  await esperar();
}
const ts = () => Math.floor(Date.now() / 1000) + n++;
const entrante = (de, texto, linea) => post(wh({ linea, messages: [{ from: de, id: "in" + n, timestamp: String(ts()), type: "text", text: { body: texto } }] }));
const eco = (para, texto, linea) => post(wh({ linea, message_echoes: [{ from: "x", to: para, id: "eco" + n, timestamp: String(ts()), type: "text", text: { body: texto } }] }));
const lead = (slug) => sql.prepare("SELECT * FROM leads WHERE slug = ?").get(slug);
const ok = (m) => console.log("  ok  " + m);

// 0. Verificación del webhook
{
  const r = await worker.fetch(new Request("https://agente/webhook/secreta?hub.mode=subscribe&hub.verify_token=vt&hub.challenge=123"), env, ctx);
  assert.equal(await r.text(), "123"); ok("verificación del webhook");
  const r2 = await worker.fetch(new Request("https://agente/webhook/otra", { method: "POST", body: "{}" }), env, ctx);
  assert.equal(r2.status, 404); ok("ruta del webhook sin la clave → 404");
}

// 1. Carga de leads desde la fábrica
const leads = JSON.parse(readFileSync(new URL("../../salida/leads.json", import.meta.url), "utf8"));
{
  const r = await worker.fetch(new Request("https://agente/api/leads", { method: "POST", headers: { Authorization: "Bearer tok" }, body: JSON.stringify(leads) }), env, ctx);
  const j = await r.json();
  assert.ok(j.cargados >= 40, "cargó los leads"); ok(`cargó ${j.cargados} leads`);
  const sinTok = await worker.fetch(new Request("https://agente/api/leads", { method: "POST", body: "[]" }), env, ctx);
  assert.equal(sinTok.status, 401); ok("la carga sin token se rechaza");
}
const A = leads.find((x) => x.slug === "chudnovsky");
const B = leads.find((x) => x.slug === "soluciondental");
const C = leads.find((x) => x.slug === "carolinafernandez");
console.log("\nTarjeta que ve el modelo:\n" + tarjeta({ ...lead("chudnovsky"), etapa: "respondio" }) + "\n");
console.log(`Prompt fijo: ${sistema().length} caracteres (se cachea)\n`);

// 2. Iván manda el primer mensaje desde la app → queda contactado
await eco(A.whatsapp, A.mensaje);
assert.equal(lead("chudnovsky").etapa, "contactado"); ok("eco del primer mensaje → contactado");
assert.equal(enviados.length, 0); ok("el agente no manda nada por un eco");

// 3. Responde y pregunta el precio
await entrante(A.whatsapp, "Hola, la vi. ¿Cuánto sale?");
assert.equal(lead("chudnovsky").etapa, "oferta"); ok("pregunta precio → oferta");
assert.equal(enviados.length, 2); assert.equal(enviados[0].to, String(A.whatsapp)); ok("mandó 2 mensajes al lead por la línea A");
assert.ok(enviados[0].url.includes("graph.facebook.com/v23.0/111/messages")); ok("usa la API de Meta para la línea A");
assert.equal(lead("chudnovsky").llego, "oferta"); ok("el embudo guarda la etapa más alta");

// 4. Dos mensajes seguidos → una sola respuesta
const antes = enviados.length, llamadas = llamadasClaude.length;
await post(wh({ messages: [
  { from: A.whatsapp, id: "r1", timestamp: String(ts()), type: "text", text: { body: "Perdón" } },
  { from: A.whatsapp, id: "r2", timestamp: String(ts()), type: "text", text: { body: "¿El precio incluye el dominio?" } },
] }));
assert.equal(llamadasClaude.length - llamadas, 1); ok("dos mensajes seguidos → una sola llamada a Claude");
assert.ok(enviados.length > antes);

// 5. Mensaje repetido por el webhook → se ignora
const l1 = llamadasClaude.length;
await post(wh({ messages: [{ from: A.whatsapp, id: "r2", timestamp: String(ts()), type: "text", text: { body: "¿El precio incluye el dominio?" } }] }));
assert.equal(llamadasClaude.length, l1); ok("mensaje duplicado → no responde dos veces");

// 6. Quiere avanzar → listo y aviso a Iván (ventana cerrada → plantilla + pendiente)
const e6 = enviados.length;
await entrante(A.whatsapp, "Dale, avancemos");
assert.equal(lead("chudnovsky").etapa, "listo"); ok("acepta → listo");
const aviso = enviados.slice(e6).find((x) => x.to === IVAN);
assert.ok(aviso && aviso.tipo === "template"); ok("aviso a Iván con plantilla (ventana cerrada): " + aviso.texto.slice(0, 70));

// 7. Iván escribe "estado" → recibe lo pendiente y el reporte, gratis
const e7 = enviados.length;
await entrante(IVAN, "estado");
const resp = enviados.slice(e7).map((x) => x.texto).join("\n");
assert.ok(resp.includes("Avisos que quedaron pendientes") && resp.includes("Reporte del")); ok("Iván pide estado → avisos pendientes + reporte");
console.log("\n" + resp.split("\n").slice(0, 14).join("\n") + "\n");

// 8. Un contacto que no es lead → se ignora
const e8 = enviados.length, l8 = llamadasClaude.length;
await entrante("5491199999999", "Hola Iván, ¿mañana nos vemos?");
assert.equal(enviados.length, e8); assert.equal(llamadasClaude.length, l8); ok("otro contacto de la línea → el agente no responde");

// 9. Lead que ya está en "listo" escribe → no responde el agente, avisa a Iván (ventana abierta → texto)
const e9 = enviados.length;
await entrante(A.whatsapp, "¿A qué CBU transfiero?");
assert.ok(enviados.slice(e9).every((x) => x.to === IVAN)); ok("lead en manos de Iván → solo aviso a Iván, por texto");

// 10. Iván responde a mano en una conversación → el agente se calla
await eco(B.whatsapp, B.mensaje, "222");
await entrante(B.whatsapp, "Hola, ¿quién sos?", "222");
assert.ok(enviados.at(-1).url.includes("360dialog")); ok("la línea B responde por 360dialog");
await eco(B.whatsapp, "Soy Iván, te llamo en un rato", "222");
const e10 = enviados.length;
await entrante(B.whatsapp, "Dale, gracias", "222");
assert.ok(enviados.slice(e10).every((x) => x.to === IVAN)); ok("Iván habló a mano → el agente no contesta por 12 h");

// 11. Pide que no le escriban
await eco(C.whatsapp, C.mensaje);
await entrante(C.whatsapp, "No me escriban más por favor");
assert.equal(lead("carolinafernandez").etapa, "no_contactar"); assert.equal(lead("carolinafernandez").vista_bajada, 1); ok("pide no ser contactado → no_contactar + bajar vista previa");
const e11 = enviados.length;
await entrante(C.whatsapp, "Gracias");
assert.ok(enviados.slice(e11).every((x) => x.to === IVAN) && enviados.length === e11); ok("después de eso, silencio total");

// 12. Comandos de Iván
for (const [cmd, espera] of [["tomo soluciondental", "queda en tus manos"], ["suelto soluciondental", "vuelve a responderle"], ["nota chudnovsky: prefiere que lo llamen", "Nota guardada"], ["pagado chudnovsky", "etapa pagado"], ["pausa", "en pausa"], ["seguir", "vuelve a responder"], ["cualquier cosa", "Comandos:"]]) {
  const e = enviados.length;
  await entrante(IVAN, cmd);
  assert.ok(enviados.slice(e).some((x) => x.texto.includes(espera)), cmd); ok(`comando "${cmd}"`);
}

// 13. Cron: recontactos del día 2 y empujón dentro de la ventana
const diezAM = Date.parse(new Date().toISOString().slice(0, 10) + "T13:00:00Z"); // 10 hs de Buenos Aires
const T = Math.max(diezAM, Date.now());
const D = leads.find((x) => x.slug === "odontosalud");
await eco(D.whatsapp, D.mensaje);
sql.prepare("UPDATE leads SET contactado_at = ? WHERE slug = 'odontosalud'").run(T - 2 * 864e5 - 3600e3);
const E = leads.find((x) => x.slug === "nkdental");
await eco(E.whatsapp, E.mensaje);
await entrante(E.whatsapp, "Hola, sí");
sql.prepare("UPDATE leads SET ultimo_in = ?, ultimo_out = ? WHERE slug = 'nkdental'").run(T - 21 * 3600e3, T - 20.9 * 3600e3);
sql.prepare("DELETE FROM estado WHERE k IN ('lista_fecha','reporte_fecha')").run();
const e13 = enviados.length;
await cron(env, (t) => avisarIvan(env, t), T);
const nuevos = enviados.slice(e13);
assert.ok(nuevos.some((x) => x.to === String(E.whatsapp) && x.texto.includes("Pudieron ver"))); ok("empujón a las 21 h, dentro de la ventana gratis");
const lista = nuevos.find((x) => x.to === IVAN && x.texto.includes("Recontactos de hoy"));
assert.ok(lista && lista.texto.includes("Odonto Salud") && lista.texto.includes("wa.me")); ok("lista de la mañana con el recontacto del día 2 y su link");
console.log("\n" + lista.texto.split("\n").slice(0, 3).join("\n").slice(0, 400) + "…\n");
const e14 = enviados.length;
await cron(env, (t) => avisarIvan(env, t), T + 60e3);
assert.equal(enviados.length, e14); ok("el cron no repite empujón ni lista");

// 14. Panel
{
  const sin = await worker.fetch(new Request("https://agente/panel"), env, ctx);
  assert.ok((await sin.text()).includes("Clave del panel")); ok("panel sin clave → pide clave");
  const fd = new FormData(); fd.set("clave", "clave-panel");
  const lg = await worker.fetch(new Request("https://agente/login", { method: "POST", body: fd }), env, ctx);
  const cookie = lg.headers.get("Set-Cookie").split(";")[0];
  const p = await (await worker.fetch(new Request("https://agente/panel", { headers: { Cookie: cookie } }), env, ctx)).text();
  assert.ok(p.includes("Embudo") && p.includes("Centro Odontológico")); ok("panel con clave → embudo y conversaciones");
  const pl = await (await worker.fetch(new Request("https://agente/panel/lead/chudnovsky", { headers: { Cookie: cookie } }), env, ctx)).text();
  assert.ok(pl.includes("Conversación") && pl.includes("avancemos")); ok("panel de un lead → conversación completa");
}

// 15. ManyChat: la Solicitud externa entra, se contesta 200 al instante y la respuesta sale por la API de ManyChat
const M = leads.find((x) => x.slug === "picasso");
const mcPost = async (cuerpo, clave = "secreta", linea = "mc") => {
  const r = await worker.fetch(new Request(`https://agente/manychat/${clave}/${linea}`, { method: "POST", body: JSON.stringify(cuerpo) }), env, ctx);
  await esperar();
  return r;
};
{
  irA(BASE + 3600e3);
  assert.equal((await mcPost({}, "otra")).status, 404); ok("ManyChat con clave equivocada → 404");
  assert.equal((await mcPost({ subscriber_id: 1 })).status, 400); ok("ManyChat sin teléfono → 400");
  const e = enviados.length;
  const r = await mcPost({ id: 987654, whatsapp_phone: "+" + M.whatsapp, first_name: "Picasso", last_input_text: "Hola, ¿cuánto sale?" });
  assert.equal(r.status, 200);
  const salida = enviados.slice(e);
  assert.ok(salida.length === 2 && salida.every((x) => x.to === "mc:987654" && x.tipo === "/sending/sendContent")); ok("ManyChat (datos completos del contacto) → responde por sendContent al id del contacto");
  assert.equal(lead("picasso").etapa, "oferta"); ok("la conversación de ManyChat sigue el mismo embudo");
}

// 16. Fuera de horario: a las 23:30 no responde; a las 9:05 el cron contesta con saludo de buen día
{
  irA(Date.parse("2026-12-24T02:30:00Z")); // 23:30 de Buenos Aires
  const e = enviados.length, l0 = llamadasClaude.length;
  await mcPost({ subscriber_id: "987654", telefono: M.whatsapp, texto: "Dale, avancemos" });
  assert.equal(llamadasClaude.length, l0); assert.equal(enviados.length, e); ok("23:30 → no responde ni llama a Claude");
  await entrante(IVAN, "hola"); // de noche Iván igual puede usar comandos
  irA(Date.parse("2026-12-24T12:05:00Z")); // 9:05
  sql.prepare("DELETE FROM estado WHERE k IN ('lista_fecha','reporte_fecha')").run();
  const e2 = enviados.length;
  await cron(env, (t) => avisarIvan(env, t), Date.now(), responder);
  const nuevos = enviados.slice(e2);
  assert.ok(nuevos.some((x) => x.to === "mc:987654" && x.texto.includes("seña"))); ok("9:05 → el cron le responde lo que escribió de noche");
  assert.ok(llamadasClaude.at(-1).messages[0].content.includes("fuera de horario")); ok("el modelo sabe que respondió a la mañana (saludo de buen día)");
  assert.equal(lead("picasso").etapa, "listo"); ok("lead de la noche → listo y aviso urgente");
  const l1 = llamadasClaude.length;
  await cron(env, (t) => avisarIvan(env, t), Date.now() + 15 * 60e3, responder);
  assert.equal(llamadasClaude.length, l1); ok("el cron no vuelve a responder lo ya atendido");
}

// 17. Aviso no urgente de noche → queda para las 9; comando envie
{
  irA(Date.parse("2026-12-25T03:00:00Z")); // 00:00
  const e = enviados.length;
  await avisarIvan(env, "Prueba de aviso nocturno");
  assert.equal(enviados.length, e); ok("aviso no urgente de noche → no despierta a Iván");
  irA(Date.parse("2026-12-25T12:01:00Z"));
  sql.prepare("DELETE FROM estado WHERE k IN ('lista_fecha')").run();
  const e2 = enviados.length;
  await cron(env, (t) => avisarIvan(env, t), Date.now(), responder);
  assert.ok(enviados.slice(e2).some((x) => x.to === IVAN && x.texto.includes("Mientras dormías") && x.texto.includes("Prueba de aviso nocturno"))); ok("a las 9 le llega con la lista del día");
  const e3 = enviados.length;
  await entrante(IVAN, "envie 5");
  assert.ok(enviados.slice(e3).some((x) => x.texto.includes("Marqué 5 como contactados"))); ok('comando "envie 5" → 5 contactados por puntaje');
}

const uso = sql.prepare("SELECT SUM(llamadas) n, SUM(usd) usd FROM uso").get();
console.log(`\nLlamadas a Claude: ${uso.n} · costo simulado con Haiku 5.5: US$ ${uso.usd.toFixed(4)} (US$ ${(uso.usd / uso.n).toFixed(5)} por respuesta)`);
console.log("\nTodo OK");
