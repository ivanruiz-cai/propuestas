import { sistema, tarjeta, HERRAMIENTA } from "./prompt.js";
import { MODELO_RAPIDO, MODELO_CIERRE, ETAPAS_MODELO_CIERRE, HISTORIAL_MAX } from "./config.js";
import { historial, registrarUso } from "./db.js";
import { hoy } from "./tiempo.js";

// Precio por millón de tokens (USD): entrada, salida. Lectura de caché = 10 % de la entrada; escritura = 125 %.
const PRECIO = {
  "claude-haiku-5-5": [0.10, 0.50],
  "claude-sonnet-5-5": [2, 10],
};

export function costoUsd(modelo, u) {
  const [pin, pout] = PRECIO[modelo] || PRECIO["claude-sonnet-5-5"];
  const m = 1e6;
  return ((u.input_tokens || 0) * pin + (u.cache_read_input_tokens || 0) * pin * 0.1 +
    (u.cache_creation_input_tokens || 0) * pin * 1.25 + (u.output_tokens || 0) * pout) / m;
}

export function elegirModelo(env, lead) {
  if (env.MODELO_UNICO) return env.MODELO_UNICO;
  return ETAPAS_MODELO_CIERRE.includes(lead.etapa) ? (env.MODELO_CIERRE || MODELO_CIERRE) : (env.MODELO_RAPIDO || MODELO_RAPIDO);
}

function conversacion(msgs) {
  const quien = { in: "NEGOCIO", agente: "NOSOTROS (asistente)", ivan: "NOSOTROS (Iván)", sistema: "NOTA" };
  return msgs.map((m) => `${quien[m.dir] || m.dir}: ${m.texto}`).join("\n");
}

// Decide la respuesta. Devuelve el objeto de la herramienta "responder".
export async function decidir(env, lead) {
  const msgs = await historial(env, lead.clave, HISTORIAL_MAX);
  const modelo = elegirModelo(env, lead);
  const usuario = `${tarjeta(lead)}\n\nCONVERSACIÓN (la más vieja arriba):\n${conversacion(msgs)}\n\nRespondé al último mensaje del NEGOCIO.`;
  const cuerpo = {
    model: modelo,
    max_tokens: 700,
    system: [{ type: "text", text: sistema(), cache_control: { type: "ephemeral" } }],
    tools: [HERRAMIENTA],
    tool_choice: { type: "tool", name: "responder" },
    messages: [{ role: "user", content: usuario }],
  };
  const llamarApi = env.__claude || (async (b) => {
    const r = await fetch("https://api.anthropic.com/v1/messages", {
      method: "POST",
      headers: { "content-type": "application/json", "x-api-key": env.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01" },
      body: JSON.stringify(b),
    });
    const j = await r.json();
    if (!r.ok) throw new Error(`Claude ${r.status}: ${JSON.stringify(j).slice(0, 300)}`);
    return j;
  });
  const j = await llamarApi(cuerpo);
  const usd = costoUsd(modelo, j.usage || {});
  await registrarUso(env, hoy(), j.usage || {}, usd);
  const uso = (j.content || []).find((c) => c.type === "tool_use" && c.name === "responder");
  if (!uso) throw new Error("El modelo no llamó a responder");
  const d = uso.input || {};
  d.mensajes = (d.mensajes || []).map((t) => String(t).trim()).filter(Boolean).slice(0, 2);
  return { ...d, modelo, usd };
}
