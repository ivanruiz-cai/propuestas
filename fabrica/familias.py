#!/usr/bin/env python3
"""Familias de diseño para las webs generadas por la fábrica.

Cada lead tiene un JSON de contenido (fabrica/content/<slug>.json). Este módulo
elige tema y paleta, y arma la web con los mismos bloques probados en las 5 primeras.
"""
import hashlib, json
import build as B
import bloques as K

E = B.E

# paleta: (oscuro, acento, fondo, suave, tinta, apagado)
THEMES = {
    "tinta":   dict(fonts=["Bodoni Moda", "Karla"], hero="dark", kind="seal",
                    palettes=[("#0E3B5C", "#C29B5A", "#FBFBF9", "#F2F0EA", "#14283A", "#4C5E6E"),
                              ("#1F2A44", "#B89560", "#FAFAF8", "#F0EEE8", "#151C2E", "#4F5670"),
                              ("#233431", "#C2A06A", "#FAFAF7", "#EFEFE8", "#17221F", "#4D5A56")]),
    "bosque":  dict(fonts=["Fraunces", "Instrument Sans"], hero="light", kind="pen",
                    palettes=[("#16352B", "#C9A45C", "#F7F8F4", "#ECF0E8", "#132A21", "#4E5E55"),
                              ("#233B3A", "#D0A65E", "#F6F8F7", "#E9EFEE", "#152625", "#4A5C5B"),
                              ("#2F3A22", "#B98F4E", "#F8F8F2", "#EEEFE4", "#1D2414", "#56604A")]),
    "lacre":   dict(fonts=["Newsreader", "Hanken Grotesk"], hero="dark", kind="wax",
                    palettes=[("#2A2522", "#8E241F", "#F6F4EF", "#ECE8E0", "#1E1A18", "#5E5751"),
                              ("#24292E", "#7A2E3A", "#F6F5F2", "#EAE8E3", "#181B1F", "#5A5F66"),
                              ("#2E2A24", "#9A3B1E", "#F7F4EE", "#EDE7DC", "#211D18", "#5F584F")]),
    "cobalto": dict(fonts=["Literata", "Public Sans"], hero="light", kind="building",
                    palettes=[("#1B2C7A", "#F5C451", "#F7F9FC", "#EAF0F9", "#121A3D", "#4A5270"),
                              ("#0F4C5C", "#F2B24C", "#F6FAFA", "#E6F0F1", "#0E2A31", "#46606A"),
                              ("#2B2D6E", "#F0A868", "#F8F8FC", "#ECECF7", "#17183A", "#50527A")]),
    "ciruela": dict(fonts=["Playfair Display", "Manrope"], hero="light", kind="key",
                    palettes=[("#4A2346", "#C98E8A", "#FBF8F7", "#F3ECEC", "#2A1428", "#5F4E5C"),
                              ("#3B2F4A", "#D09C7E", "#FAF8FB", "#EFEBF3", "#221B2C", "#5A5266"),
                              ("#4B2C2A", "#C7907A", "#FBF8F6", "#F3ECE8", "#2B1917", "#62504C")]),
}
ORDER = ["tinta", "bosque", "lacre", "cobalto", "ciruela"]

# Textos y objeto 3D que cambian según el rubro del lead ("rubro" en content/<slug>.json).
RUBROS = {
    "escribania": dict(wa_txt="Hola, quisiera hacer una consulta en la escribanía.", contact="Vení a la escribanía", nav="Trámites", btn="Buscar mi trámite",
                       kicker="Antes de firmar", paper="Escritura número ___", labels=["COMPARECEN", "TÍTULO ANTECEDENTE", "CERTIFICADOS", "LECTURA", "FIRMA E INSCRIPCIÓN"],
                       aria="Datos de la escribanía", tk="Trámites", ph="Por ejemplo: poder, viaje, sociedad", kind=None, lugar="la escribanía"),
    "abogados": dict(wa_txt="Hola, quisiera hacer una consulta con el estudio.", contact="Vení al estudio", nav="Áreas", btn="Buscar mi tema",
                     kicker="Tu consulta", paper="Consulta n.º ___", labels=["CONSULTANTE", "HECHOS", "DOCUMENTACIÓN", "ESTRATEGIA", "PRESENTACIÓN"],
                     aria="Datos del estudio", tk="Áreas de práctica", ph="Por ejemplo: despido, divorcio, sucesión", kind="scales", lugar="el estudio"),
    "odontologia": dict(wa_txt="Hola, quisiera pedir un turno.", contact="Vení al consultorio", nav="Tratamientos", btn="Buscar mi tratamiento",
                        kicker="Tu primera consulta", paper="Plan de tratamiento", labels=["PACIENTE", "DIAGNÓSTICO", "TRATAMIENTO", "CONTROLES", "ALTA"],
                        aria="Datos del consultorio", tk="Tratamientos", ph="Por ejemplo: implante, ortodoncia, limpieza", kind="tooth", lugar="el consultorio"),
}


def rubro(c):
    return RUBROS.get(c.get("rubro") or "escribania", RUBROS["escribania"])


def pick(c, index):
    t = c.get("theme") or ORDER[index % len(ORDER)]
    th = THEMES[t]
    h = int(hashlib.md5(c["slug"].encode()).hexdigest(), 16)
    pal = th["palettes"][h % len(th["palettes"])]
    return t, th, pal


def lum(h):
    r, g, b = (int(h[i:i+2], 16) / 255 for i in (1, 3, 5))
    f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def css(th, pal):
    dark, acc, bg, soft, ink, muted = pal
    light = th["hero"] == "light"
    btn_ink = ink if lum(acc) > 0.3 else "#fff"
    reg_c = dark if light else f"color-mix(in srgb,{acc} 55%,#fff)"
    hero_bg = f"radial-gradient(ellipse at 78% 40%,color-mix(in srgb,{acc} 22%,transparent),transparent 60%),{soft}" if light else dark
    hero_ink = ink if light else "#F3EEE4"
    hero_lead = muted if light else "rgba(243,238,228,.78)"
    nav_ink = ink if light else "#F3EEE4"
    return f'''
:root{{--bg:{bg};--ink:{ink};--muted:{muted};--line:color-mix(in srgb,{ink} 13%,transparent);--line-strong:color-mix(in srgb,{ink} 30%,transparent);--accent:{acc};--accent-ink:{ink if light else ink};--dark:{dark};--soft:{soft};--display:"{th["fonts"][0]}",Georgia,serif;--body:"{th["fonts"][1]}",system-ui,sans-serif;--nav-ink:{nav_ink};--field:#fff}}
.btn-wa{{background:var(--accent);color:{btn_ink}}}.btn-wa svg{{color:{btn_ink}}}
.hero{{position:relative;min-height:100svh;background:{hero_bg};color:{hero_ink};overflow:hidden;display:flex;align-items:center}}
.hero canvas.fx{{position:absolute;inset:0;width:100%;height:100%}}
.hero-in{{position:relative;z-index:2;padding:140px 0 120px;max-width:min(760px,62vw)}}
.reg{{font-size:.95rem;letter-spacing:.02em;color:{reg_c};margin:0 0 28px}}
.h1{{font-size:clamp(2.8rem,6.6vw,6.2rem);font-weight:400;line-height:1;letter-spacing:-.02em}}
.h1 .l{{display:block;overflow:hidden;padding-bottom:.06em}}.h1 .l span{{display:inline-block}}
.hero .lead{{color:{hero_lead};margin:32px 0 40px;max-width:46ch}}
.hero .btn-ghost{{color:{hero_ink};border-color:color-mix(in srgb,{hero_ink} 35%,transparent)}}
.cue{{position:absolute;left:50%;bottom:28px;z-index:2;transform:translateX(-50%);font-size:.85rem;color:{hero_lead};display:flex;flex-direction:column;align-items:center;gap:8px}}
.cue i{{width:1px;height:42px;background:linear-gradient({acc},transparent);animation:drip 2.2s infinite}}
@keyframes drip{{0%{{transform:scaleY(0);transform-origin:top}}50%{{transform:scaleY(1);transform-origin:top}}51%{{transform-origin:bottom}}100%{{transform:scaleY(0);transform-origin:bottom}}}}
.facts dd{{font-family:var(--display);font-size:1.25rem}}
.sig{{background:{soft}}}
.pin{{min-height:100vh;display:flex;align-items:center;padding:110px 0 60px}}
.sig-grid{{display:grid;grid-template-columns:1fr 1fr;gap:72px;align-items:center}}
.sts{{list-style:none;margin:40px 0 0;padding:0}}
.st{{display:flex;gap:20px;padding:20px 0;border-top:1px solid var(--line);opacity:.38;transition:opacity .45s}}
.st.on,.st.done{{opacity:1}}
.st .n{{font-family:var(--display);font-size:1.6rem;color:{acc};width:28px;flex:none;line-height:1.1}}
.st h3{{font-family:var(--body);font-weight:700;font-size:1.12rem;letter-spacing:0;line-height:1.3}}
.st p{{color:var(--muted);margin-top:4px;font-size:1rem}}
.sig-r{{position:relative}}
.paper{{background:#fff;border-radius:6px;padding:40px 44px 36px;box-shadow:0 1px 0 rgba(0,0,0,.05),0 30px 60px -30px color-mix(in srgb,{dark} 45%,transparent);font-size:.82rem;color:var(--muted);transform:rotate(-1.2deg)}}
.paper .ph{{display:flex;justify-content:space-between;gap:12px;font-family:var(--display);color:var(--ink);font-size:1rem;padding-bottom:14px;border-bottom:1px solid var(--line);margin-bottom:18px}}
.blk{{padding:10px 12px;margin:0 -12px 8px;border-radius:4px;transition:background .5s,box-shadow .5s}}
.blk b{{display:block;color:var(--ink);font-size:.72rem;letter-spacing:.04em;margin-bottom:6px}}
.ln{{height:6px;border-radius:3px;background:#E3E6EA;margin:7px 0}}.ln.s{{width:62%}}.ln.m{{width:84%}}
.sig[data-k="0"] .b0,.sig[data-k="1"] .b1,.sig[data-k="2"] .b2,.sig[data-k="3"] .b3{{background:color-mix(in srgb,{acc} 16%,transparent);box-shadow:inset 3px 0 0 {acc}}}
.sign{{display:flex;justify-content:space-between;align-items:flex-end;margin-top:14px}}
.sign svg{{width:190px;height:60px}}
.sign path{{stroke:{dark};stroke-width:2;fill:none;stroke-dasharray:600;stroke-dashoffset:600;transition:stroke-dashoffset 1.4s ease}}
.sig[data-k="3"] .sign path{{stroke-dashoffset:0}}
.seal{{width:62px;height:62px;border-radius:50%;border:1.5px solid {acc};display:grid;place-items:center;font-family:var(--display);color:{acc};font-size:.7rem;text-align:center;line-height:1.1;opacity:0;transform:scale(1.5) rotate(-12deg);transition:all .5s cubic-bezier(.3,1.6,.5,1)}}
.sig[data-k="3"] .seal{{opacity:1;transform:rotate(-8deg)}}
.note{{position:absolute;right:-18px;background:{dark};color:#F3EEE4;font-size:.92rem;padding:12px 16px;border-radius:8px;max-width:250px;box-shadow:0 18px 40px -16px color-mix(in srgb,{dark} 60%,transparent);opacity:0;transform:translateY(10px);transition:all .45s}}
.note.x0{{top:24%}}.note.x1{{top:44%}}.note.x2{{top:63%}}.note.x3{{top:80%}}
.sig[data-k="0"] .x0,.sig[data-k="1"] .x1,.sig[data-k="2"] .x2,.sig[data-k="3"] .x3{{opacity:1;transform:none}}
.sig.flat .pin{{min-height:0;padding:100px 0}}.sig.flat .sig-grid{{grid-template-columns:1fr}}.sig.flat .note{{display:none}}
.sig.flat .blk{{background:color-mix(in srgb,{acc} 10%,transparent)}}.sig.flat .sign path{{stroke-dashoffset:0}}.sig.flat .seal{{opacity:1;transform:rotate(-8deg)}}
@media (max-width:899px){{.sig-grid{{grid-template-columns:1fr;gap:48px}}.paper{{padding:28px 24px}}.hero-in{{max-width:none}}}}
.ext{{background:{dark};color:#F3EEE4}}.ext .lead{{color:rgba(243,238,228,.75)}}.ext .kicker{{color:{acc}}}
.track{{position:relative;display:grid;grid-template-columns:repeat(3,1fr);gap:32px;margin-top:72px}}
.track::before{{content:"";position:absolute;left:0;right:0;top:27px;height:1px;background:rgba(243,238,228,.18)}}
.track .fill{{position:absolute;left:0;right:0;top:27px;height:1px;background:{acc};transform:scaleX(0);transform-origin:0}}
.stop .dot{{width:55px;height:55px;border-radius:50%;border:1px solid {acc};background:{dark};display:grid;place-items:center;font-family:var(--display);font-size:1.4rem;color:{acc};position:relative}}
.stop h3{{font-family:var(--display);font-size:2rem;margin:26px 0 10px}}
.stop p{{color:rgba(243,238,228,.75);max-width:30ch}}
@media (max-width:760px){{.track{{grid-template-columns:1fr}}.track::before,.track .fill{{display:none}}}}
.foot{{background:{dark};color:rgba(243,238,228,.72);border:0}}
'''


def js(th, pal):
    acc = pal[1]
    fx = ""
    if th["hero"] == "dark":
        r, g, b = int(acc[1:3], 16), int(acc[3:5], 16), int(acc[5:7], 16)
        fx = f'''
  var c = document.querySelector('.hero canvas.fx');
  if (c) {{ var x = c.getContext('2d'), w, h, t = 0, run = true, intro = 0;
    function rs(){{ var d = Math.min(window.devicePixelRatio || 1, 2); w = c.clientWidth; h = c.clientHeight; c.width = w * d; c.height = h * d; x.setTransform(d, 0, 0, d, 0, 0); }}
    rs(); addEventListener('resize', rs);
    function frame(){{ x.clearRect(0, 0, w, h); var reach = Math.min(1, intro) * w;
      for (var i = 0; i < 30; i++) {{ x.beginPath(); var yb = h * (0.1 + i * 0.029), amp = 20 + 24 * Math.sin(t * 0.25 + i * 0.7);
        for (var px = 0; px <= reach; px += 10) {{ var y = yb + Math.sin(px * 0.0035 + t * 0.55 + i * 0.32) * amp + Math.sin(px * 0.012 - t * 0.8 + i) * 6; px ? x.lineTo(px, y) : x.moveTo(px, y); }}
        var strong = i % 6 === 2; x.strokeStyle = strong ? 'rgba({r},{g},{b},.5)' : 'rgba({r},{g},{b},.12)'; x.lineWidth = strong ? 1.3 : .8; x.stroke(); }}
      t += .010; intro += .012; if (run && !RM) requestAnimationFrame(frame); }}
    if (RM) {{ intro = 1; frame(); }} else {{ requestAnimationFrame(frame);
      new IntersectionObserver(function(e){{ var v = e[0].isIntersecting; if (v && !run) {{ run = true; requestAnimationFrame(frame); }} run = v; }}).observe(c); }} }}'''
    return f'''
(function(){{
  var RM = window.__RM;{fx}
  if (!RM) {{
    gsap.timeline({{ defaults: {{ ease: 'power4.out' }} }})
      .from('.hero .reg', {{ opacity: 0, y: 16, duration: 1 }}, .2)
      .from('.h1 .l span', {{ yPercent: 110, duration: 1.3, stagger: .12 }}, .35)
      .from('.hero .lead, .hero .row', {{ opacity: 0, y: 18, duration: 1, stagger: .1 }}, .9)
      .from('.cue', {{ opacity: 0, duration: 1 }}, 1.5);
    gsap.to('.hero-in', {{ yPercent: -16, opacity: .25, ease: 'none', scrollTrigger: {{ trigger: '.hero', start: 'top top', end: 'bottom top', scrub: true }} }});
    if (document.querySelector('.track')) {{
      gsap.to('.track .fill', {{ scaleX: 1, ease: 'none', scrollTrigger: {{ trigger: '.track', start: 'top 75%', end: 'bottom 55%', scrub: true }} }});
      gsap.from('.stop', {{ opacity: 0, y: 24, stagger: .18, duration: .9, scrollTrigger: {{ trigger: '.track', start: 'top 78%' }} }});
    }}
  }}
}})();
'''


def body(c, th, pal):
    s = c
    reg = c.get("registro", "")
    steps = c["process"]["steps"][:4]
    sts = "".join(f'<li class="st"><span class="n">{i+1}</span><div><h3>{E(x["h"])}</h3><p>{E(x["p"])}</p></div></li>' for i, x in enumerate(steps))
    notes = "".join(f'<div class="note x{i}">{E(x.get("note", x["h"]))}</div>' for i, x in enumerate(steps))
    R = rubro(c)
    labels = c["process"].get("paper", R["labels"])
    seal_txt = f"Reg.<br>{E(reg)}" if reg else E(c.get("monogram", c["brand"][:2]))
    paper = (f'<div class="paper"><div class="ph"><span>{E(R["paper"])}</span><span>{("Registro " + E(reg)) if reg else E(c["brand"])}</span></div>'
             f'<div class="blk"><b>{E(labels[0])}</b><div class="ln"></div><div class="ln m"></div></div>'
             f'<div class="blk b0"><b>{E(labels[1])}</b><div class="ln"></div><div class="ln m"></div><div class="ln s"></div></div>'
             f'<div class="blk b1"><b>{E(labels[2])}</b><div class="ln m"></div><div class="ln"></div></div>'
             f'<div class="blk b2"><b>{E(labels[3])}</b><div class="ln"></div><div class="ln s"></div></div>'
             f'<div class="blk b3"><b>{E(labels[4])}</b><div class="sign"><svg viewBox="0 0 190 60"><path d="M6 44c18-30 30-34 34-24s-8 24 4 18 20-34 30-30-6 32 6 30 14-20 22-18 2 14 12 12 20-14 30-16 12 4 20 2"/></svg><div class="seal">{seal_txt}</div></div></div></div>')
    ext = ""
    if c.get("ext"):
        e = c["ext"]
        stops = "".join(f'<div class="stop"><div class="dot">{i+1}</div><h3>{E(x["h"])}</h3><p>{E(x["p"])}</p></div>' for i, x in enumerate(e["stops"][:3]))
        ext = (f'<section class="sec ext" id="exterior"><div class="wrap"><p class="kicker">{E(e.get("kicker", "Documentos para el exterior"))}</p>'
               f'<h2 class="h2" data-split>{E(e["h2"])}</h2><p class="lead" style="margin-top:20px">{E(e["lead"])}</p>'
               f'<div class="track"><span class="fill" aria-hidden="true"></span>{stops}</div></div></section>')
    links = [("#proceso", c["process"].get("nav", "Cómo trabajamos")), ("#tramites", R["nav"])] + ([("#exterior", "Exterior")] if ext else []) + ([("#preguntas", "Preguntas")] if c.get("faq") else []) + [("#contacto", "Contacto")]
    fx = '<canvas class="fx" aria-hidden="true"></canvas>' if th["hero"] == "dark" else ""
    o3d = dict(kind=R["kind"] or th["kind"], accent=pal[1], dark=pal[0], handle="#6B4A2E", faceBg="#e6d6b5" if th["kind"] != "building" else pal[0], faceFg="#4a3a1c",
               ring=(c.get("seal_ring") or (c["brand"] + " · " + c.get("barrio", "") + " ·")), center=(reg or c.get("monogram", c["brand"][:2])), sub=("Registro" if reg else ""))
    o3d_div = f"<div class=\"o3d o3d-r o3d-mb\" aria-hidden=\"true\" data-o3d='{E(json.dumps(o3d, ensure_ascii=False))}'></div>"
    h1 = "".join(f'<span class="l"><span>{E(l)}</span></span>' for l in c["h1"])
    return B.nav(s, links) + f'''<main id="main">
<header class="hero" id="top" data-o3d-host>{fx}{o3d_div}
<div class="wrap"><div class="hero-in">
<p class="reg">{E(c.get("kicker_hero", ("Registro Notarial " + reg + " · " + c.get("barrio", "")) if reg else c.get("barrio", "")))}</p>
<h1 class="h1">{h1}</h1>
<p class="lead">{E(c["lead"])}</p>
<div class="row"><a class="btn btn-wa" href="{B.wa(s["wa"], s["wa_txt"])}">{B.WA_SVG}Escribir por WhatsApp</a><a class="btn btn-ghost" href="#tramites">{E(R["btn"])}</a></div>
</div></div>
<div class="cue" aria-hidden="true">Bajá<i></i></div>
</header>
{K.facts(c, R["aria"])}
{K.cinta(c)}
<section class="sig flat" id="proceso" data-steps><div class="pin"><div class="wrap sig-grid">
<div><p class="kicker">{E(c["process"].get("kicker", R["kicker"]))}</p><h2 class="h2" data-split>{E(c["process"]["h2"])}</h2><ol class="sts">{sts}</ol></div>
<div class="sig-r" aria-hidden="true">{paper}{notes}</div>
</div></div></section>
{K.tarjetas(B.tramites(s, c["tram_h2"], c["tram_lead"], c["chips"], R["tk"], R["ph"]), c)}
{ext}
{K.faq(c)}{K.cierre(c)}{B.contact(s, c.get("contact_h2", R["contact"])).replace('<div><ul class="clist">', '<div>' + K.mapa(c) + '<ul class="clist">', 1)}
</main>
{B.foot(s)}{K.barra(c)}'''


def fmt_wa(wa):
    """5491147770089 → +54 9 11 4777-0089 · 5493874819166 → +54 9 387 481-9166 · 541147016098 → 011 4701-6098"""
    if wa.startswith("54911") and len(wa) == 13:
        return "+54 9 11 " + wa[5:9] + "-" + wa[9:]
    if wa.startswith("549") and len(wa) == 13:
        area = wa[3:6] if wa[3] in "23" else wa[3:5]
        rest = wa[3 + len(area):]
        return f"+54 9 {area} {rest[:-4]}-{rest[-4:]}"
    if wa.startswith("5411") and len(wa) == 12:
        return "011 " + wa[4:8] + "-" + wa[8:]
    return "+" + wa


def normalize(c):
    """Completa campos que usan los bloques compartidos."""
    c.setdefault("wa_txt", rubro(c)["wa_txt"])
    c.setdefault("facts_aria", rubro(c)["aria"])
    c.setdefault("ld_type", {"abogados": "Attorney", "odontologia": "Dentist"}.get(c.get("rubro"), "Notary"))
    if c.get("phones") and not c.get("tel_ld"):
        c["tel_ld"] = "+54 11 " + c["phones"][0]
    wa = c["wa"]
    c.setdefault("wa_show", fmt_wa(wa))
    c.setdefault("brand_html", f'<span style="font-family:var(--display)">{E(c["brand"])}</span>')
    c.setdefault("foot_line", ((("Registro Notarial " + c["registro"] + " · ") if c.get("registro") else "") + (c.get("barrio") + ", " if c.get("barrio") else "") + "CABA"))
    c.setdefault("title", f'{c["name"]} · {c.get("barrio", "")}')
    c.setdefault("maps_q", (c.get("street") or c["name"]) + ", Buenos Aires")
    c.setdefault("addr_html", "<br>".join(E(x) for x in (c.get("addr_lines") or [c.get("street") or "Ciudad de Buenos Aires"])))
    c.setdefault("email", "")
    c.setdefault("phones", [])
    c.setdefault("hours", [])
    return c


def page(c, index):
    t, th, pal = pick(c, index)
    c = normalize(dict(c))
    c["fonts"] = th["fonts"]
    c["theme"] = pal[0] if th["hero"] == "dark" else pal[3]
    c["tint2"] = pal[1]
    c["css"] = css(th, pal) + K.css(pal[1], pal[0], pal[3], lum(pal[1]) > 0.3)
    c["js"] = js(th, pal)
    html = B.head(c) + body(c, th, pal) + B.scripts(c["js"])
    html = html.replace("</style>", B.O3D_CSS + "</style>", 1)
    return t, c, html
