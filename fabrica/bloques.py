#!/usr/bin/env python3
"""Bloques visuales de las webs de la fábrica (íconos, cinta, mapa, cierre, preguntas, barra móvil).

Todo es HTML + CSS + SVG en línea: no suma pedidos ni imágenes, para que la web siga cargando rápido.
"""
import hashlib, re, unicodedata
import build as B

E = B.E


def plain(s):
    return unicodedata.normalize("NFKD", (s or "").lower()).encode("ascii", "ignore").decode()


# ── Íconos (trazo de 24 px) ──────────────────────────────────────────────
I = {
    "pin": '<path d="M12 21s-7-6.2-7-11.5A7 7 0 0 1 19 9.5C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.6"/>',
    "clock": '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
    "chat": '<path d="M20.5 11.6a8.5 8.5 0 0 1-12.6 7.4L3.5 20.5l1.5-4.3a8.5 8.5 0 1 1 15.5-4.6z"/>',
    "phone": '<path d="M5 4h3.2l1.6 4-2 1.3a10 10 0 0 0 4.9 4.9l1.3-2 4 1.6V17a2 2 0 0 1-2.2 2A15 15 0 0 1 3 6.2 2 2 0 0 1 5 4z"/>',
    "mail": '<rect x="3.5" y="5.5" width="17" height="13" rx="2"/><path d="M4 7l8 6 8-6"/>',
    "seal": '<circle cx="12" cy="10" r="6"/><circle cx="12" cy="10" r="2.6"/><path d="M8.5 15l-1.5 6 5-2.5 5 2.5-1.5-6"/>',
    "user": '<circle cx="12" cy="8" r="3.8"/><path d="M4.5 20a7.5 7.5 0 0 1 15 0"/>',
    "people": '<circle cx="9" cy="8.5" r="3.2"/><path d="M3 19.5a6 6 0 0 1 12 0"/><circle cx="17" cy="9.5" r="2.5"/><path d="M15.5 14.2A5 5 0 0 1 21 19"/>',
    "calendar": '<rect x="3.5" y="5" width="17" height="15" rx="2"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
    "star": '<path d="M12 3.5l2.6 5.4 5.9.8-4.3 4.1 1 5.8L12 16.9l-5.2 2.7 1-5.8L3.5 9.7l5.9-.8z"/>',
    "shield": '<path d="M12 3l7.5 3v5.5c0 4.6-3.2 8.2-7.5 9.5-4.3-1.3-7.5-4.9-7.5-9.5V6z"/><path d="M8.8 12l2.2 2.2 4.2-4.4"/>',
    "house": '<path d="M3.5 11L12 4l8.5 7"/><path d="M5.5 9.5V20h13V9.5"/><path d="M10 20v-5.5h4V20"/>',
    "briefcase": '<rect x="3.5" y="7.5" width="17" height="12" rx="2"/><path d="M9 7.5V5.5h6v2M3.5 12.5h17"/>',
    "stamp": '<path d="M9.5 4.5h5v5.5l3.5 2V15h-12v-3l3.5-2z"/><path d="M5 19h14"/>',
    "plane": '<path d="M21 4L3 11l6.5 2.5L12 20l3-6.5z"/><path d="M9.5 13.5L21 4"/>',
    "doc": '<path d="M6.5 3.5h7l4 4v13h-11z"/><path d="M13.5 3.5v4h4M9 12h6M9 15.5h6"/>',
    "sparkle": '<path d="M12 3.5l1.8 5.2 5.2 1.8-5.2 1.8L12 17.5l-1.8-5.2L5 10.5l5.2-1.8z"/><path d="M18.5 16l.7 1.8 1.8.7-1.8.7-.7 1.8-.7-1.8-1.8-.7 1.8-.7z"/>',
    "tooth": '<path d="M7.5 4.5c2 0 2.8 1 4.5 1s2.5-1 4.5-1c2.4 0 3.6 2.4 3 5.2-.5 2.3-1.3 3.6-1.8 6.3-.4 2.3-1 4.5-2.3 4.5-1.6 0-1.5-4.6-3.4-4.6s-1.8 4.6-3.4 4.6c-1.3 0-1.9-2.2-2.3-4.5-.5-2.7-1.3-4-1.8-6.3-.6-2.8.6-5.2 3-5.2z"/>',
    "smile": '<circle cx="12" cy="12" r="8.5"/><path d="M8 13.5c1 2 2.4 3 4 3s3-1 4-3"/><path d="M7.5 13.5h9"/>',
    "heart": '<path d="M12 20s-7.5-4.6-7.5-10A4.3 4.3 0 0 1 12 7.4 4.3 4.3 0 0 1 19.5 10c0 5.4-7.5 10-7.5 10z"/>',
    "scale": '<path d="M12 4v16M7 20h10M5 7h14"/><path d="M5 7l-2.5 6a2.5 2.5 0 0 0 5 0zM19 7l-2.5 6a2.5 2.5 0 0 0 5 0z"/>',
    "dot": '<circle cx="12" cy="12" r="3.5"/>',
}


def ico(name, cls="ic"):
    return f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{I.get(name, I["dot"])}</svg>'


def ico_dato(label):
    t = plain(label)
    for keys, name in [("registro|matricula|tomo", "seal"), ("direcc|sede|ubicac|barrio|otra sede", "pin"), ("horario|atencion|dias", "clock"),
                       ("whatsapp|consulta", "chat"), ("telefono|turnos|llama", "phone"), ("correo|mail", "mail"),
                       ("trayectoria|desde|fundac|anos|experiencia", "calendar"), ("cobertura|prepaga|obra social|honorario|pago", "shield"),
                       ("escriban|director|profesional|abogad|odontolog|titular|dra|dr\\b|a cargo|equipo|socio", "user"),
                       ("docencia|especialidad|implante|conducto|reajuste", "star")]:
        if re.search(keys, t):
            return name
    return "sparkle"


def ico_grupo(nombre, rubro):
    t = plain(nombre)
    for keys, name in [("inmueb|compraventa|escritur|vivienda|propiedad|alquiler|locaci|hipotec|desarroll", "house"),
                       ("famil|sucesi|herenc|testament|divorc|hijo|chic|nin|persona|patrimon", "people"),
                       ("empres|socied|comercial|pyme|contab|impositiv|negocio", "briefcase"),
                       ("certific|firma|poder|acta|protocol|document", "stamp"), ("exterior|viaje|apostill|migra", "plane"),
                       ("laboral|despid|trabaj|jubil|previsional|anses|ips", "doc"), ("penal|defensa|accident|transit|seguro|consumid|reclam", "shield"),
                       ("estetic|blanque|carilla|sonrisa", "sparkle"), ("implant|protesi|corona|cirug|muela|dientes que faltan", "tooth"),
                       ("ortodon|bracket|alineador|derecho", "smile"), ("limpieza|encia|control|prevenc|caries|conducto|urgenc|arreglo|consulta", "heart")]:
        if re.search(keys, t):
            return name
    return {"abogados": "scale", "odontologia": "tooth"}.get(rubro, "stamp")


# ── Datos con íconos ─────────────────────────────────────────────────────
def facts(c, aria):
    dl = "".join(f'<div class="fact">{ico(ico_dato(a), "fi")}<dt>{E(a)}</dt><dd>{E(b)}</dd></div>' for a, b in c["facts"])
    return f'<section class="facts" aria-label="{E(aria)}"><dl class="wrap" style="margin-block:0">{dl}</dl></section>\n'


# ── Cinta animada con los trámites ───────────────────────────────────────
def cinta(c):
    items, vistos = [], set()
    for _, lst in c.get("groups", []):
        for i in lst:
            k = plain(i)
            if k not in vistos and len(i) <= 42:
                vistos.add(k); items.append(i)
    if len(items) < 5:
        return ""
    items = items[:16]
    fila = "".join(f'<li>{E(i)}</li>' for i in items)
    return f'<div class="cinta" aria-hidden="true"><ul>{fila}{fila}</ul></div>\n'


# ── Tarjetas de trámites con ícono y cantidad ────────────────────────────
def tarjetas(html, c):
    rub = c.get("rubro") or "escribania"
    for g, items in c.get("groups", []):
        n = len(items)
        cab = f'<div class="tg"><div class="tgh">{ico(ico_grupo(g, rub), "gi")}<span class="tgn">{n}</span></div><h3>{E(g)}</h3>'
        html = html.replace(f'<div class="tg"><h3>{E(g)}</h3>', cab, 1)
    return html


# ── Mapa ilustrado (sin cargar Google Maps) ──────────────────────────────
def mapa(c):
    h = int(hashlib.md5(c["slug"].encode()).hexdigest(), 16)
    rnd = lambda k, a, b: a + (h >> (k * 5)) % (b - a + 1)
    calles = []
    for i in range(7):
        y = 18 + i * 38 + rnd(i, -6, 6)
        calles.append(f'<path d="M-20 {y} L420 {y + rnd(i + 7, -14, 14)}"/>')
    for i in range(8):
        x = 10 + i * 52 + rnd(i + 14, -8, 8)
        calles.append(f'<path d="M{x} -20 L{x + rnd(i + 21, -16, 16)} 280"/>')
    av = f'<path class="av" d="M-20 {rnd(3, 180, 230)} L420 {rnd(4, 40, 90)}"/>'
    px, py = rnd(5, 40, 90), rnd(6, 150, 200)
    plaza = f'<rect class="pz" x="{px}" y="{py}" width="{rnd(8, 40, 60)}" height="{rnd(9, 30, 44)}" rx="6"/>'
    dir1 = (c.get("addr_lines") or [c.get("street") or c.get("barrio") or "Ciudad de Buenos Aires"])[0].rstrip(",")
    barrio = c.get("barrio") or "CABA"
    return f'''<a class="mapa" href="{B.maps(c["maps_q"])}" aria-label="Ver {E(dir1)} en Google Maps">
<svg viewBox="0 0 400 260" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><rect width="400" height="260" class="bg"/>{plaza}<g class="st">{"".join(calles)}</g>{av}</svg>
<span class="pinw"><span class="pulse"></span>{ico("pin", "pn")}</span>
<span class="mlab"><b>{E(dir1)}</b><span>{E(barrio)} · Abrir en Google Maps</span></span></a>'''


# ── Franja de cierre ─────────────────────────────────────────────────────
CIERRE = {
    "escribania": ("¿Tenés que firmar algo?", "Contanos qué trámite necesitás y te decimos qué traer."),
    "abogados": ("¿Necesitás una consulta?", "Contanos tu caso por WhatsApp y coordinamos una primera reunión."),
    "odontologia": ("¿Querés pedir un turno?", "Escribinos por WhatsApp y coordinamos el día y el horario."),
}


def cierre(c):
    t, sub = CIERRE.get(c.get("rubro") or "escribania", CIERRE["escribania"])
    t, sub = c.get("cierre_h2", t), c.get("cierre_p", sub)
    return f'''<section class="cierre" aria-label="{E(t)}"><div class="wrap cw">
<div><h2 class="h2">{E(t)}</h2><p class="lead">{E(sub)}</p></div>
<div class="row"><a class="btn btn-wa" href="{B.wa(c["wa"], c["wa_txt"])}">{B.WA_SVG}Escribir por WhatsApp</a></div>
</div></section>\n'''


# ── Preguntas frecuentes (solo si su web las tiene: campo "faq") ─────────
def faq(c):
    qs = c.get("faq") or []
    if not qs:
        return ""
    items = "".join(f'<details><summary>{E(q)}<span aria-hidden="true">+</span></summary><p>{E(a)}</p></details>' for q, a in qs[:8])
    return f'''<section class="sec faq" id="preguntas"><div class="wrap fq"><div><p class="kicker">Preguntas frecuentes</p>
<h2 class="h2" data-split>Lo que más nos preguntan</h2></div><div class="fql">{items}</div></div></section>\n'''


# ── Barra fija en celular ────────────────────────────────────────────────
def barra(c):
    seg = (f'<a class="mb2" href="tel:+5411{re.sub(r"[^0-9]", "", c["phones"][0])}">{ico("phone", "mi")}Llamar</a>' if c.get("phones")
           else f'<a class="mb2" href="{B.maps(c["maps_q"])}">{ico("pin", "mi")}Cómo llegar</a>')
    return f'<nav class="mbar" aria-label="Acciones rápidas"><a class="mb1" href="{B.wa(c["wa"], c["wa_txt"])}">{B.WA_SVG}WhatsApp</a>{seg}</nav>\n'


def css(acc, dark, soft, light):
    on_acc = "#141414" if light else "#fff"
    return f'''
.fact{{position:relative;padding-left:0}}.fact .fi{{width:30px;height:30px;color:{acc};margin-bottom:10px;display:block}}
.cinta{{overflow:hidden;background:{dark};color:#F3EEE4;padding:22px 0;border-block:1px solid color-mix(in srgb,{acc} 40%,transparent)}}
.cinta ul{{display:flex;width:max-content;list-style:none;margin:0;padding:0;animation:cinta 48s linear infinite}}
.cinta li{{font-family:var(--display);font-size:clamp(1.25rem,2.2vw,1.8rem);white-space:nowrap;padding:0 28px;display:flex;align-items:center;gap:56px}}
.cinta li::after{{content:"";width:9px;height:9px;border-radius:50%;background:{acc};margin-left:28px;flex:none}}
@keyframes cinta{{to{{transform:translateX(-50%)}}}}
.cinta:hover ul{{animation-play-state:paused}}
.tg{{background:color-mix(in srgb,{soft} 70%,#fff);border:1px solid var(--line);border-radius:18px;padding:26px 26px 14px}}
.tgh{{display:flex;justify-content:space-between;align-items:center;margin-bottom:18px}}
.tgh .gi{{width:46px;height:46px;padding:10px;border-radius:14px;background:color-mix(in srgb,{acc} 18%,transparent);color:{dark}}}
.tgn{{font-family:var(--display);font-size:1.5rem;color:color-mix(in srgb,{dark} 55%,transparent)}}
.tg h3{{border-bottom-width:1px}}.tg li:last-child{{border-bottom:0}}
.tgrid{{gap:24px}}
.mapa{{position:relative;display:block;border-radius:20px;overflow:hidden;aspect-ratio:400/260;margin-bottom:28px;text-decoration:none;color:var(--ink);box-shadow:0 24px 50px -30px color-mix(in srgb,{dark} 60%,transparent)}}
.mapa svg{{position:absolute;inset:0;width:100%;height:100%}}
.mapa .bg{{fill:color-mix(in srgb,{soft} 80%,#fff)}}.mapa .st path{{stroke:color-mix(in srgb,{dark} 14%,transparent);stroke-width:7;fill:none}}
.mapa .av{{stroke:color-mix(in srgb,{acc} 55%,#fff);stroke-width:14;fill:none}}.mapa .pz{{fill:color-mix(in srgb,#5f9b6a 30%,transparent)}}
.pinw{{position:absolute;left:50%;top:46%;transform:translate(-50%,-100%);width:44px;height:44px;display:grid;place-items:center}}
.pinw .pn{{width:44px;height:44px;color:{dark};fill:{acc};position:relative;z-index:1;filter:drop-shadow(0 6px 8px rgba(0,0,0,.25))}}
.pulse{{position:absolute;left:50%;bottom:-6px;width:18px;height:8px;margin-left:-9px;border-radius:50%;background:color-mix(in srgb,{dark} 35%,transparent);animation:pulse 2.4s ease-out infinite}}
@keyframes pulse{{0%{{transform:scale(.6);opacity:.9}}100%{{transform:scale(3.2);opacity:0}}}}
.mlab{{position:absolute;left:14px;right:14px;bottom:14px;background:color-mix(in srgb,#fff 92%,transparent);backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px);border-radius:12px;padding:12px 16px;display:flex;flex-direction:column;gap:2px;font-size:.88rem}}
.mlab b{{font-size:1rem}}.mlab span{{color:var(--muted)}}.mapa:hover .mlab b{{text-decoration:underline;text-underline-offset:4px}}
.cierre{{background:{acc};color:{on_acc};padding:clamp(64px,9vw,110px) 0}}
.cierre .cw{{display:flex;justify-content:space-between;align-items:center;gap:40px;flex-wrap:wrap}}
.cierre .h2{{max-width:16ch;color:inherit}}.cierre .lead{{margin-top:14px;max-width:44ch;color:inherit;opacity:.82}}
.cierre .btn-wa{{background:{dark};color:#fff}}.cierre .btn-wa svg{{color:#fff}}
.faq .fq{{display:grid;grid-template-columns:.8fr 1.2fr;gap:56px}}
.fql details{{border-bottom:1px solid var(--line);padding:6px 0}}
.fql summary{{list-style:none;cursor:pointer;display:flex;justify-content:space-between;gap:20px;padding:16px 0;font-weight:600;font-size:1.08rem}}
.fql summary::-webkit-details-marker{{display:none}}.fql summary span{{font-size:1.5rem;line-height:1;color:{acc};transition:transform .3s}}
.fql details[open] summary span{{transform:rotate(45deg)}}.fql p{{color:var(--muted);padding:0 0 18px;max-width:62ch}}
.mbar{{display:none}}
@media (max-width:760px){{
.faq .fq{{grid-template-columns:1fr;gap:24px}}
.mbar{{display:grid;grid-template-columns:1.4fr 1fr;gap:8px;position:fixed;left:10px;right:10px;bottom:10px;z-index:60;padding:8px;border-radius:18px;background:color-mix(in srgb,var(--bg) 88%,transparent);backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px);box-shadow:0 10px 30px rgba(0,0,0,.18)}}
.mbar a{{display:flex;align-items:center;justify-content:center;gap:8px;min-height:50px;border-radius:12px;font:600 1rem var(--body);text-decoration:none}}
.mbar .mb1{{background:#25D366;color:#0b2e17}}.mbar .mb2{{background:color-mix(in srgb,{dark} 8%,transparent);color:var(--ink)}}
.mbar svg{{width:20px;height:20px}}
.fab{{display:none}}body{{padding-bottom:80px}}
.cinta{{padding:16px 0}}
.facts .wrap{{grid-template-columns:1fr 1fr;column-gap:18px}}.fact{{padding:18px 0}}.fact .fi{{width:24px;height:24px;margin-bottom:6px}}.facts dd{{font-size:1.02rem}}
}}
@media (prefers-reduced-motion:reduce){{.cinta ul,.pulse{{animation:none}}}}
'''
