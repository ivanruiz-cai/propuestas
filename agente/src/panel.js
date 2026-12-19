import { embudo, nombreEtapa, reporteDia } from "./reportes.js";
import { getEstado, historial, leadPorSlug } from "./db.js";
import { linkWa } from "./whatsapp.js";
import { cuando, hoy } from "./tiempo.js";
import { ETAPAS } from "./config.js";

const E = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

async function sha(t) {
  const b = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(t));
  return [...new Uint8Array(b)].map((x) => x.toString(16).padStart(2, "0")).join("");
}
export async function autorizado(req, env) {
  const c = req.headers.get("Cookie") || "";
  const m = c.match(/panel=([a-f0-9]{64})/);
  return !!(env.PANEL_CLAVE && m && m[1] === (await sha(env.PANEL_CLAVE)));
}
export async function login(req, env) {
  const f = await req.formData();
  if (env.PANEL_CLAVE && f.get("clave") === env.PANEL_CLAVE) {
    return new Response(null, { status: 303, headers: { Location: "/panel", "Set-Cookie": `panel=${await sha(env.PANEL_CLAVE)}; Path=/; HttpOnly; Secure; SameSite=Strict; Max-Age=2592000` } });
  }
  return pagina("Entrar", formLogin("La clave no es correcta."));
}
const formLogin = (err = "") => `<main class="w"><h1>Panel del agente</h1>${err ? `<p class="err">${E(err)}</p>` : ""}<form method="post" action="/login"><label>Clave del panel <input type="password" name="clave" autocomplete="current-password" required></label><button>Entrar</button></form></main>`;
export const pantallaLogin = () => pagina("Entrar", formLogin());

const CSS = `:root{--bg:#f6f7f8;--ink:#17202a;--muted:#5b6672;--line:#dde2e7;--acc:#1f5fbf;--hot:#b4321e}
*{box-sizing:border-box}body{margin:0;font:15px/1.5 system-ui,-apple-system,Segoe UI,sans-serif;background:var(--bg);color:var(--ink)}
.w{max-width:1100px;margin:0 auto;padding:28px 20px 60px}h1{font-size:24px;margin:0 0 4px}h2{font-size:17px;margin:32px 0 10px}
.sub{color:var(--muted);margin:0 0 20px}.err{color:var(--hot)}
.funnel{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:8px}
.st{background:#fff;border:1px solid var(--line);border-radius:10px;padding:12px}.st b{display:block;font-size:24px}.st span{color:var(--muted);font-size:13px}
table{width:100%;border-collapse:collapse;background:#fff;border:1px solid var(--line);border-radius:10px;overflow:hidden}
th,td{text-align:left;padding:9px 10px;border-bottom:1px solid var(--line);vertical-align:top;font-size:14px}th{font-size:12px;color:var(--muted);font-weight:600}
.chip{display:inline-block;padding:2px 8px;border-radius:99px;background:#eef3fb;color:var(--acc);font-size:12px;white-space:nowrap}
.chip.hot{background:#fbeeec;color:var(--hot)}a{color:var(--acc)}pre{white-space:pre-wrap;background:#fff;border:1px solid var(--line);border-radius:10px;padding:14px;font:14px/1.5 system-ui}
.msg{max-width:640px;margin:8px 0;padding:10px 12px;border-radius:10px;background:#fff;border:1px solid var(--line)}.msg.in{margin-right:auto}.msg.out{margin-left:auto;background:#eaf5ec}
.msg small{display:block;color:var(--muted);font-size:12px}form{display:flex;gap:8px;align-items:end}input{padding:8px;border:1px solid var(--line);border-radius:8px;font:inherit}
button{padding:9px 14px;border:0;border-radius:8px;background:var(--acc);color:#fff;font:inherit;cursor:pointer}
@media(max-width:700px){td:nth-child(4),th:nth-child(4){display:none}}`;

function pagina(titulo, cuerpo) {
  return new Response(`<!doctype html><html lang="es-AR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>${E(titulo)}</title><style>${CSS}</style></head><body>${cuerpo}</body></html>`,
    { headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store" } });
}

export async function panel(env) {
  const { llegaron, actual } = await embudo(env);
  const { results: leads } = await env.DB.prepare("SELECT * FROM leads WHERE etapa != 'sin_contactar' ORDER BY COALESCE(ultimo_in, ultimo_out, contactado_at, 0) DESC LIMIT 200").all();
  const sinContactar = actual.sin_contactar || 0;
  const pausa = (await getEstado(env, "pausa")) === "1";
  const pendientes = await getEstado(env, "avisos_pendientes", "");
  const uso = await env.DB.prepare("SELECT SUM(usd) AS usd, SUM(llamadas) AS n FROM uso WHERE fecha >= ?").bind(hoy().slice(0, 8) + "01").first();
  const { results: avisos } = await env.DB.prepare("SELECT detalle, ts FROM eventos WHERE tipo = 'aviso' ORDER BY ts DESC LIMIT 8").all();
  const caliente = (e) => ["listo", "negociando", "oferta"].includes(e);
  const filas = (leads || []).map((l) => `<tr><td><a href="/panel/lead/${E(l.slug)}">${E(l.nombre)}</a><br><span class="sub">${E(l.barrio || "")}</span></td>
    <td><span class="chip${caliente(l.etapa) ? " hot" : ""}">${E(nombreEtapa(l.etapa))}</span>${l.humano_hasta && l.humano_hasta > Date.now() ? '<br><span class="sub">lo llevás vos</span>' : ""}</td>
    <td>${E(l.resumen || "")}</td><td>${E(cuando(l.ultimo_in))}</td>
    <td><a href="${E(linkWa(l.phone, ""))}">Chat</a> · <a href="${E(l.propuesta)}">Propuesta</a></td></tr>`).join("");
  const pasos = ETAPAS.slice(1, 8).map((e) => `<div class="st"><b>${llegaron[e]}</b><span>${E(nombreEtapa(e))}</span></div>`).join("");
  return pagina("Panel del agente", `<main class="w"><h1>Panel del agente</h1>
<p class="sub">${pausa ? "<b>En pausa.</b> " : ""}${sinContactar} leads sin contactar · costo del agente este mes: US$ ${(uso?.usd || 0).toFixed(2)} (${uso?.n || 0} respuestas)</p>
<h2>Embudo</h2><div class="funnel">${pasos}</div>
${pendientes ? `<h2>Avisos pendientes</h2><pre>${E(pendientes)}</pre>` : ""}
<h2>Conversaciones</h2><table><thead><tr><th>Negocio</th><th>Etapa</th><th>Cómo va</th><th>Último mensaje</th><th></th></tr></thead><tbody>${filas || '<tr><td colspan="5">Todavía no hay conversaciones.</td></tr>'}</tbody></table>
<h2>Últimos avisos</h2><pre>${E((avisos || []).map((a) => `${cuando(a.ts)} · ${a.detalle}`).join("\n") || "Sin avisos.")}</pre>
<h2>Reporte de hoy</h2><pre>${E(await reporteDia(env))}</pre></main>`);
}

export async function panelLead(env, slug) {
  const l = await leadPorSlug(env, slug);
  if (!l) return pagina("No encontrado", `<main class="w"><p>No encuentro ese lead. <a href="/panel">Volver</a></p></main>`);
  const msgs = await historial(env, l.clave, 200);
  const quien = { in: "Ellos", agente: "Agente", ivan: "Vos", sistema: "Nota" };
  const burbujas = msgs.map((m) => `<div class="msg ${m.dir === "in" ? "in" : "out"}"><small>${quien[m.dir] || m.dir} · ${E(cuando(m.ts))}</small>${E(m.texto)}</div>`).join("");
  return pagina(l.nombre, `<main class="w"><p><a href="/panel">← Panel</a></p><h1>${E(l.nombre)}</h1>
<p class="sub"><span class="chip">${E(nombreEtapa(l.etapa))}</span> · ${E(l.resumen || "")}</p>
<p><a href="${E(linkWa(l.phone, ""))}">Abrir el chat en WhatsApp</a> · <a href="${E(l.propuesta)}">Propuesta</a> · <a href="${E(l.web_nueva)}">Web nueva</a></p>
${l.notas ? `<p>Notas: ${E(l.notas)}</p>` : ""}<h2>Conversación</h2>${burbujas || "<p>Sin mensajes todavía.</p>"}</main>`);
}
