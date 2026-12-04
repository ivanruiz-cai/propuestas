#!/usr/bin/env python3
"""Genera las 5 webs nuevas (v3, animadas) + la portada del piloto."""
import html, json, pathlib, urllib.parse

OUT = pathlib.Path(__file__).resolve().parent.parent
E = html.escape

def wa(num, text):
    return f"https://wa.me/{num}?text={urllib.parse.quote(text)}"

def maps(q):
    return "https://www.google.com/maps/search/?api=1&query=" + urllib.parse.quote(q)

WA_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20.5 11.6a8.5 8.5 0 0 1-12.6 7.4L3.5 20.5l1.5-4.3a8.5 8.5 0 1 1 15.5-4.6z"/><path d="M9 8.8c.2 2.3 2.2 4.6 5 5.4l1.2-1.3 1.9.9-.4 1.7c-4.4.4-9-3.9-8.9-8.4l1.6-.5.9 1.9z" fill="currentColor" stroke="none"/></svg>'
ARROW = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>'

FONT_FILES = {
    "Bodoni Moda": ("bodoni-moda", "400 900"), "Karla": ("karla", "200 800"),
    "Fraunces": ("fraunces", "100 900"), "Instrument Sans": ("instrument-sans", "400 700"),
    "Newsreader": ("newsreader", "200 800"), "Hanken Grotesk": ("hanken-grotesk", "100 900"),
    "Literata": ("literata", "200 900"), "Public Sans": ("public-sans", "100 900"),
    "Playfair Display": ("playfair-display", "400 900"), "Manrope": ("manrope", "200 800"),
}

def fontfaces(fams):
    out = []
    for f in fams:
        fn, w = FONT_FILES[f]
        out.append(f'@font-face{{font-family:"{f}";src:url("../assets/fonts/{fn}.woff2") format("woff2");font-weight:{w};font-display:swap}}')
    return "\n".join(out)

def head(s):
    ld = {"@context": "https://schema.org", "@type": s.get("ld_type", "Notary"), "name": s["name"], "description": s["desc"],
          "address": {"@type": "PostalAddress", "streetAddress": s["street"], "addressLocality": "Ciudad Autónoma de Buenos Aires", "addressCountry": "AR"},
          "telephone": s.get("tel_ld", ""), "email": s.get("email", "")}
    pre = FONT_FILES[s["fonts"][0]][0]
    return f'''<!doctype html>
<html lang="es-AR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>{E(s["title"])}</title>
<meta name="description" content="{E(s["desc"])}">
<meta name="theme-color" content="{s["theme"]}">
<meta property="og:title" content="{E(s["title"])}">
<meta property="og:description" content="{E(s["desc"])}">
<meta property="og:type" content="website">
<meta property="og:locale" content="es_AR">
<link rel="preload" href="../assets/fonts/{pre}.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="../assets/base.css">
<meta name="o3d-src" content="../assets/js/obj3d.js">
<style>
{fontfaces(s["fonts"])}
{s["css"]}
</style>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>
<body>
<a class="skip" href="#main">Saltar al contenido</a>
<div class="progress" aria-hidden="true"></div>
'''

def nav(s, links):
    lis = "".join(f'<li><a href="{h}">{E(t)}</a></li>' for h, t in links)
    return f'''<nav class="nav" aria-label="Principal"><div class="wrap">
<a class="brand" href="#top">{s["brand_html"]}</a>
<ul>{lis}</ul>
<a class="btn btn-wa btn-sm" href="{wa(s["wa"], s["wa_txt"])}">{WA_SVG}WhatsApp</a>
</div></nav>
'''

def facts(s):
    dl = "".join(f'<div class="fact"><dt>{E(a)}</dt><dd>{E(b)}</dd></div>' for a, b in s["facts"])
    return f'<section class="facts" aria-label="{E(s.get('facts_aria', 'Datos de la escribanía'))}"><dl class="wrap" style="margin-block:0">{dl}</dl></section>\n'

def tramites(s, h2, lead, chips, kicker="Trámites", ph="Por ejemplo: poder, viaje, sociedad"):
    groups = ""
    for g, items in s["groups"]:
        lis = "".join(f'<li data-t="{E(i)} {E(g)}">{E(i)}<a href="{wa(s["wa"], "Hola, quisiera consultar por " + i.lower() + ".")}" aria-label="Consultar por {E(i.lower())} por WhatsApp">Consultar</a></li>' for i in items)
        groups += f'<div class="tg"><h3>{E(g)}</h3><ul>{lis}</ul></div>'
    ch = "".join(f'<button class="chip" type="button" data-q="{E(c)}" aria-pressed="false">{E(c)}</button>' for c in chips)
    base = f"https://wa.me/{s['wa']}?text="
    return f'''<section class="sec" id="tramites"><div class="wrap">
<div class="t-head"><div><p class="kicker">{E(kicker)}</p><h2 class="h2" data-split>{E(h2)}</h2><p class="lead" style="margin-top:20px">{E(lead)}</p></div>
<div class="search"><label for="q">Escribí lo que necesitás</label><input id="q" type="search" placeholder="{E(ph)}" autocomplete="off"><div class="chips">{ch}</div></div></div>
<div class="tgrid">{groups}</div>
<p class="t-empty" hidden>No lo encontramos en la lista. <a data-base="{base}" href="{base}">Preguntanos por WhatsApp</a> y te decimos si lo hacemos.</p>
</div></section>
'''

def contact(s, title="Vení a la escribanía"):
    hours = ""
    if s.get("hours"):
        hours = '<table class="hours"><caption class="sr">Horario de atención</caption><tbody>' + "".join(f"<tr><td>{E(a)}</td><td>{E(b)}</td></tr>" for a, b in s["hours"]) + "</tbody></table>"
    rows = [("WhatsApp", f'<a href="{wa(s["wa"], s["wa_txt"])}">{E(s["wa_show"])}</a>')]
    for p in s.get("phones", []):
        rows.append(("Teléfono", f'<a href="tel:+5411{p.replace("-", "").replace(" ", "")}">{E(p)}</a>'))
    if s.get("email"):
        rows.append(("Correo", f'<a href="mailto:{s["email"]}">{E(s["email"])}</a>'))
    if s.get("instagram"):
        rows.append(("Instagram", f'<a href="{s["instagram"]}">{E(s["instagram_show"])}</a>'))
    lis = "".join(f"<li><span>{a}</span>{b}</li>" for a, b in rows)
    return f'''<section class="sec" id="contacto"><div class="wrap contact">
<div><p class="kicker">Contacto</p><h2 class="h2" data-split>{E(title)}</h2><p class="addr">{s["addr_html"]}</p>{hours}</div>
<div><ul class="clist">{lis}</ul><div class="row"><a class="btn btn-wa" href="{wa(s["wa"], s["wa_txt"])}">{WA_SVG}Escribir por WhatsApp</a><a class="btn btn-ghost" href="{maps(s["maps_q"])}">Cómo llegar</a></div></div>
</div></section>
'''

def foot(s):
    return f'''<footer class="foot"><div class="wrap"><div>{E(s["name"])} · {E(s["foot_line"])}</div>
<div>© 2026 {E(s["name"])}<br><span class="preview-note">Vista previa de rediseño preparada por CAI Launch. No es el sitio oficial.</span></div></div></footer>
<a class="fab" href="{wa(s["wa"], s["wa_txt"])}" aria-label="Escribir por WhatsApp">{WA_SVG}</a>
'''

def scripts(js):
    return f'''<script src="../assets/js/gsap.min.js"></script>
<script src="../assets/js/ScrollTrigger.min.js"></script>
<script src="../assets/js/SplitText.min.js"></script>
<script src="../assets/js/lenis.min.js"></script>
<script src="../assets/js/engine.js"></script>
<script>
{js}
</script>
</body>
</html>
'''

# ───────────────────────────── 1. ROMERO PIERRI ─────────────────────────────
RP = dict(
    slug="romero-pierri", name="Escribanía Paurici & Romero Pierri", theme="#0E3B5C",
    title="Escribanía Paurici & Romero Pierri · Registro Notarial 2119 · Belgrano",
    desc="Escrituras, poderes, sociedades, fideicomisos y apostillas. Registro Notarial 2119, Av. Olazábal 1515, Belgrano. Te explicamos todo antes de que firmes.",
    street="Av. Olazábal 1515, 6.º piso, of. B609", tel_ld="+54 11 4771-0904", email="escribania@romeropierri.com",
    wa="5491147770089", wa_txt="Hola, quisiera hacer una consulta en la escribanía.", wa_show="+54 9 11 4777-0089",
    phones=["4771-0904"], maps_q="Av. Olazábal 1515, Belgrano, Buenos Aires",
    addr_html="Av. Olazábal 1515,<br>6.º piso, oficina B609", foot_line="Registro Notarial 2119 · Belgrano, CABA",
    hours=[("Lunes a viernes", "11 a 18 h"), ("Sábado y domingo", "Cerrado")],
    fonts=["Bodoni Moda", "Karla"],
    brand_html='<span style="font-family:var(--display)">Paurici <i style="color:var(--gold)">&amp;</i> Romero Pierri</span>',
    facts=[("Registro notarial", "N.º 2119"), ("Dirección", "Av. Olazábal 1515, 6.º B609"), ("Horario", "Lunes a viernes, 11 a 18"), ("WhatsApp", "11 4777-0089")],
    groups=[("Inmuebles", ["Escrituras de compraventa", "Estudio de títulos", "Donaciones", "Usufructos", "Afectación a vivienda", "Contratos de alquiler", "Informes de dominio e inhibición", "Trámites ante el Registro de la Propiedad"]),
            ("Personas y familia", ["Autorizaciones de viaje", "Poderes", "Testamentos", "Cesiones de derechos"]),
            ("Empresas", ["Constitución de sociedades", "Fideicomisos", "Rúbrica de libros societarios", "Contratos comerciales", "Trámites ante la IGJ"]),
            ("Certificaciones y exterior", ["Certificación de firmas", "Certificación de fotocopias", "Legalizaciones notariales", "Apostillas"])],
)
RP["tint2"] = "#C29B5A"
RP["css"] = r'''
:root{--bg:#FBFBF9;--ink:#14283A;--muted:#4C5E6E;--line:rgba(20,40,58,.13);--line-strong:rgba(20,40,58,.3);--accent:#C29B5A;--accent-ink:#14283A;--gold:#C29B5A;--navy:#0E3B5C;--display:"Bodoni Moda",Georgia,serif;--body:"Karla",system-ui,sans-serif;--nav-ink:#F3EEE4;--field:#fff}
.hero{position:relative;min-height:100svh;background:var(--navy);color:#F3EEE4;overflow:hidden;display:flex;align-items:center}
.hero canvas{position:absolute;inset:0;width:100%;height:100%}
.hero::after{content:"";position:absolute;inset:0;background:radial-gradient(ellipse at 30% 55%,rgba(14,59,92,0) 0%,rgba(10,40,64,.55) 70%);pointer-events:none}
.hero-in{position:relative;z-index:2;padding:140px 0 120px}
.hero .logo{width:min(380px,70vw);height:auto;margin-bottom:48px}
.h1{font-size:clamp(2.9rem,7vw,6.6rem);font-weight:400;line-height:.98;letter-spacing:-.02em}
@media (min-width:900px){.h1 .l{white-space:nowrap}}
.h1 .l{display:block;overflow:hidden;padding-bottom:.06em}
.h1 .l span{display:inline-block}
.hero .lead{color:#D7DEE5;margin:32px 0 40px;max-width:46ch}
.hero .btn-ghost{color:#F3EEE4}
.cue{position:absolute;left:50%;bottom:28px;z-index:2;transform:translateX(-50%);font-size:.85rem;color:#B9C6D2;display:flex;flex-direction:column;align-items:center;gap:8px}
.cue i{width:1px;height:42px;background:linear-gradient(#C29B5A,transparent);animation:drip 2.2s infinite}
@keyframes drip{0%{transform:scaleY(0);transform-origin:top}50%{transform:scaleY(1);transform-origin:top}51%{transform-origin:bottom}100%{transform:scaleY(0);transform-origin:bottom}}
.facts dd{font-family:var(--display);font-size:1.25rem}

/* Firma */
.sig{background:#F2F0EA}
.pin{min-height:100vh;display:flex;align-items:center;padding:110px 0 60px}
.sig-grid{display:grid;grid-template-columns:1fr 1fr;gap:72px;align-items:center}
.sts{list-style:none;margin:40px 0 0;padding:0}
.st{display:flex;gap:20px;padding:20px 0;border-top:1px solid var(--line);opacity:.38;transition:opacity .45s}
.st.on,.st.done{opacity:1}
.st .n{font-family:var(--display);font-size:1.6rem;color:var(--gold);width:28px;flex:none;line-height:1.1}
.st h3{font-family:var(--body);font-weight:700;font-size:1.12rem;letter-spacing:0;line-height:1.3}
.st p{color:var(--muted);margin-top:4px;font-size:1rem}
.sig-r{position:relative}
.paper{background:#fff;border-radius:6px;padding:40px 44px 36px;box-shadow:0 1px 0 rgba(20,40,58,.06),0 30px 60px -30px rgba(20,40,58,.35);font-size:.82rem;color:#5A6875;transform:rotate(-1.2deg)}
.paper .ph{display:flex;justify-content:space-between;font-family:var(--display);color:var(--ink);font-size:1rem;padding-bottom:14px;border-bottom:1px solid var(--line);margin-bottom:18px}
.blk{padding:10px 12px;margin:0 -12px 8px;border-radius:4px;transition:background .5s,box-shadow .5s}
.blk b{display:block;color:var(--ink);font-size:.72rem;letter-spacing:.04em;margin-bottom:6px}
.ln{height:6px;border-radius:3px;background:#E3E6EA;margin:7px 0}
.ln.s{width:62%}.ln.m{width:84%}
.sig[data-k="0"] .b0,.sig[data-k="1"] .b1,.sig[data-k="2"] .b2,.sig[data-k="3"] .b3{background:rgba(194,155,90,.16);box-shadow:inset 3px 0 0 var(--gold)}
.sign{display:flex;justify-content:space-between;align-items:flex-end;margin-top:14px}
.sign svg{width:190px;height:60px}
.sign path{stroke:var(--navy);stroke-width:2;fill:none;stroke-dasharray:600;stroke-dashoffset:600;transition:stroke-dashoffset 1.4s ease}
.sig[data-k="3"] .sign path{stroke-dashoffset:0}
.seal{width:62px;height:62px;border-radius:50%;border:1.5px solid var(--gold);display:grid;place-items:center;font-family:var(--display);color:var(--gold);font-size:.7rem;text-align:center;line-height:1.1;opacity:0;transform:scale(1.5) rotate(-12deg);transition:all .5s cubic-bezier(.3,1.6,.5,1)}
.sig[data-k="3"] .seal{opacity:1;transform:rotate(-8deg)}
.note{position:absolute;right:-18px;background:var(--navy);color:#F3EEE4;font-size:.92rem;padding:12px 16px;border-radius:8px;max-width:250px;box-shadow:0 18px 40px -16px rgba(14,59,92,.6);opacity:0;transform:translateY(10px);transition:all .45s}
.note.x0{top:24%}.note.x1{top:44%}.note.x2{top:63%}.note.x3{top:80%}
.sig[data-k="0"] .x0,.sig[data-k="1"] .x1,.sig[data-k="2"] .x2,.sig[data-k="3"] .x3{opacity:1;transform:none}
.sig.flat .pin{min-height:0;padding:100px 0}
.sig.flat .sig-grid{grid-template-columns:1fr}
.sig.flat .note{display:none}
.sig.flat .blk{background:rgba(194,155,90,.1)}
.sig.flat .sign path{stroke-dashoffset:0}.sig.flat .seal{opacity:1;transform:rotate(-8deg)}
@media (max-width:899px){.sig-grid{grid-template-columns:1fr;gap:48px}.paper{padding:28px 24px}}

/* Exterior */
.ext{background:var(--navy);color:#F3EEE4}
.ext .lead{color:#C9D4DE}
.ext .kicker{color:var(--gold)}
.track{position:relative;display:grid;grid-template-columns:repeat(3,1fr);gap:32px;margin-top:72px}
.track::before{content:"";position:absolute;left:0;right:0;top:27px;height:1px;background:rgba(243,238,228,.18)}
.track .fill{position:absolute;left:0;right:0;top:27px;height:1px;background:var(--gold);transform:scaleX(0);transform-origin:0}
.stop .dot{width:55px;height:55px;border-radius:50%;border:1px solid var(--gold);background:var(--navy);display:grid;place-items:center;font-family:var(--display);font-size:1.4rem;color:var(--gold);position:relative}
.stop h3{font-family:var(--display);font-size:2rem;margin:26px 0 10px}
.stop p{color:#C9D4DE;max-width:30ch}
@media (max-width:760px){.track{grid-template-columns:1fr}.track::before,.track .fill{display:none}}
.foot{background:#0B2F4A;color:#B9C6D2;border:0}
'''
RP["js"] = r'''
(function(){
  var RM = window.__RM;
  // Tinta: trazos dorados que se mueven como firma sobre papel azul
  var c = document.getElementById('ink'), x = c.getContext('2d'), w, h, t = 0, run = true, intro = 0;
  function rs(){ var d = Math.min(window.devicePixelRatio || 1, 2); w = c.clientWidth; h = c.clientHeight; c.width = w * d; c.height = h * d; x.setTransform(d, 0, 0, d, 0, 0); }
  rs(); addEventListener('resize', rs);
  function frame(){
    x.clearRect(0, 0, w, h);
    var reach = Math.min(1, intro) * w;
    for (var i = 0; i < 34; i++) {
      x.beginPath();
      var yb = h * (0.08 + i * 0.026), amp = 22 + 26 * Math.sin(t * 0.25 + i * 0.7);
      for (var px = 0; px <= reach; px += 10) {
        var y = yb + Math.sin(px * 0.0035 + t * 0.55 + i * 0.32) * amp + Math.sin(px * 0.012 - t * 0.8 + i) * 6;
        px ? x.lineTo(px, y) : x.moveTo(px, y);
      }
      var strong = i % 6 === 2;
      x.strokeStyle = strong ? 'rgba(194,155,90,.55)' : 'rgba(194,155,90,.13)';
      x.lineWidth = strong ? 1.3 : .8;
      x.stroke();
    }
    t += .010; intro += .012;
    if (run && !RM) requestAnimationFrame(frame);
  }
  if (RM) { intro = 1; frame(); } else { requestAnimationFrame(frame);
    new IntersectionObserver(function(e){ var v = e[0].isIntersecting; if (v && !run) { run = true; requestAnimationFrame(frame); } run = v; }).observe(c); }

  if (!RM) {
    gsap.timeline({ defaults: { ease: 'power4.out' } })
      .from('.hero .logo', { opacity: 0, y: 20, duration: 1.2 }, .2)
      .from('.h1 .l span', { yPercent: 110, duration: 1.3, stagger: .12 }, .45)
      .from('.hero .lead, .hero .row', { opacity: 0, y: 18, duration: 1, stagger: .1 }, 1.0)
      .from('.cue', { opacity: 0, duration: 1 }, 1.6);
    gsap.to('.hero-in', { yPercent: -18, opacity: .2, ease: 'none', scrollTrigger: { trigger: '.hero', start: 'top top', end: 'bottom top', scrub: true } });
    gsap.to('.track .fill', { scaleX: 1, ease: 'none', scrollTrigger: { trigger: '.track', start: 'top 75%', end: 'bottom 55%', scrub: true } });
    gsap.from('.stop', { opacity: 0, y: 24, stagger: .18, duration: .9, scrollTrigger: { trigger: '.track', start: 'top 78%' } });
  }
})();
'''
def rp_body(s):
    return nav(s, [("#firma", "Antes de firmar"), ("#tramites", "Trámites"), ("#exterior", "Exterior"), ("#contacto", "Contacto")]) + f'''<main id="main">
<header class="hero" id="top">
<canvas id="ink" aria-hidden="true"></canvas>
<div class="wrap hero-in">
<img class="logo" src="../assets/logo-romero-pierri.webp" width="760" height="161" alt="Escribanía Paurici &amp; Romero Pierri, Registro Notarial 2119">
<h1 class="h1"><span class="l"><span>Te explicamos todo</span></span><span class="l"><span>antes de que firmes.</span></span></h1>
<p class="lead">Escrituras, poderes, sociedades y documentos para el exterior. Registro Notarial 2119, sobre Av. Olazábal, en Belgrano.</p>
<div class="row"><a class="btn btn-wa" href="{wa(s["wa"], s["wa_txt"])}">{WA_SVG}Escribir por WhatsApp</a><a class="btn btn-ghost" href="#tramites">Buscar mi trámite</a></div>
</div>
<div class="cue" aria-hidden="true">Bajá<i></i></div>
</header>
{facts(s)}
<section class="sig flat" id="firma" data-steps><div class="pin"><div class="wrap sig-grid">
<div><p class="kicker">Antes de firmar</p><h2 class="h2" data-split>Así preparamos tu escritura</h2>
<ol class="sts">
<li class="st"><span class="n">1</span><div><h3>Estudiamos el título</h3><p>Revisamos los títulos anteriores del inmueble.</p></div></li>
<li class="st"><span class="n">2</span><div><h3>Pedimos los certificados</h3><p>Dominio, inhibiciones y deudas del inmueble.</p></div></li>
<li class="st"><span class="n">3</span><div><h3>La leemos con vos</h3><p>La escritura se lee completa y respondemos cada duda.</p></div></li>
<li class="st"><span class="n">4</span><div><h3>Firmás e inscribimos</h3><p>Presentamos la escritura en el Registro de la Propiedad Inmueble.</p></div></li>
</ol></div>
<div class="sig-r" aria-hidden="true"><div class="paper">
<div class="ph"><span>Escritura número ___</span><span>Registro 2119</span></div>
<div class="blk"><b>COMPARECEN</b><div class="ln"></div><div class="ln m"></div></div>
<div class="blk b0"><b>TÍTULO ANTECEDENTE</b><div class="ln"></div><div class="ln m"></div><div class="ln s"></div></div>
<div class="blk b1"><b>CERTIFICADOS</b><div class="ln m"></div><div class="ln"></div></div>
<div class="blk b2"><b>LECTURA</b><div class="ln"></div><div class="ln s"></div></div>
<div class="blk b3"><b>FIRMA E INSCRIPCIÓN</b><div class="sign"><svg viewBox="0 0 190 60"><path d="M6 44c18-30 30-34 34-24s-8 24 4 18 20-34 30-30-6 32 6 30 14-20 22-18 2 14 12 12 20-14 30-16 12 4 20 2"/></svg><div class="seal">Reg.<br>2119</div></div></div>
</div>
<div class="note x0">Título antecedente revisado</div>
<div class="note x1">Certificados pedidos: dominio, inhibiciones y deudas</div>
<div class="note x2">Lectura completa, con tiempo para preguntar</div>
<div class="note x3">Escritura presentada en el Registro</div>
</div></div></div></section>
{tramites(s, "Más de veinte trámites notariales", "Escrituras, poderes, sociedades y documentos para el exterior, en una sola escribanía.", ["Poder", "Viaje", "Sociedad", "Apostilla", "Compraventa"])}
<section class="sec ext" id="exterior"><div class="wrap">
<p class="kicker">Documentos para el exterior</p><h2 class="h2" data-split>Tres pasos para que tu documento valga afuera</h2>
<p class="lead" style="margin-top:20px">Un título, un poder o una partida necesitan estos tres pasos. Nos ocupamos de todos.</p>
<div class="track"><span class="fill" aria-hidden="true"></span>
<div class="stop"><div class="dot">1</div><h3>Certificación</h3><p>Certificamos la firma o la copia del documento.</p></div>
<div class="stop"><div class="dot">2</div><h3>Legalización</h3><p>El Colegio de Escribanos legaliza nuestra firma.</p></div>
<div class="stop"><div class="dot">3</div><h3>Apostilla</h3><p>Se apostilla para que valga en el país de destino.</p></div>
</div></div></section>
{contact(s)}
</main>
{foot(s)}'''

# ───────────────────────────── 2. ESTUDIO F&V ─────────────────────────────
FYV = dict(
    slug="estudio-fyv", name="Estudio F&V", theme="#16352B",
    title="Estudio F&V · Escribanía y estudio jurídico en Belgrano",
    desc="Escribana y abogada en el mismo estudio de Av. Juramento 2017, Belgrano. Escrituras, sucesiones, poderes, sociedades y certificaciones.",
    street="Av. Juramento 2017, piso 6, oficina A", tel_ld="+54 11 4784-6937", email="fiorentino@estudiofyv.com.ar",
    wa="5491153462954", wa_txt="Hola, quisiera consultar por un trámite en el estudio.", wa_show="+54 9 11 5346-2954",
    phones=["4784-6937", "4781-4914"], maps_q="Av. Juramento 2017, Belgrano, Buenos Aires",
    addr_html="Av. Juramento 2017,<br>piso 6, oficina A", foot_line="Escribanía y estudio jurídico · Belgrano, CABA",
    hours=[("Atención", "Con cita previa")],
    fonts=["Fraunces", "Instrument Sans"],
    brand_html='<span style="font-family:var(--display);font-weight:600">Estudio F<span style="color:var(--hl2)">&amp;</span>V</span>',
    facts=[("Dirección", "Av. Juramento 2017, 6.º A"), ("Atención", "Con cita previa"), ("WhatsApp", "11 5346-2954"), ("Teléfono", "4784-6937")],
    groups=[("Inmuebles", ["Escrituras de compraventa", "Contratos de locación", "Inscripciones en el registro"]),
            ("Familia y herencias", ["Sucesiones", "Testamentos", "Autorizaciones", "Poderes"]),
            ("Empresas", ["Constitución de sociedades", "Inscripción de autoridades", "Cambio de domicilio", "Rúbrica de libros"]),
            ("Certificaciones", ["Certificación de firmas", "Certificación de copias", "Contratos"])],
)
FYV["tint2"] = "#CFE07A"
FYV["css"] = r'''
:root{--bg:#EDF1EC;--ink:#132A21;--muted:#4D5F56;--line:rgba(19,42,33,.14);--line-strong:rgba(19,42,33,.32);--accent:#16352B;--accent-ink:#EDF1EC;--hl:#CFE07A;--hl2:#8DB36A;--display:"Fraunces",Georgia,serif;--body:"Instrument Sans",system-ui,sans-serif;--dw:420;--field:#F7F9F6}
.hero{min-height:100svh;display:flex;align-items:center;position:relative;overflow:hidden;padding:130px 0 90px}
.venn{position:absolute;inset:0;pointer-events:none}
.venn i{position:absolute;top:50%;width:min(62vw,720px);aspect-ratio:1;border-radius:50%;border:1px solid rgba(19,42,33,.16);translate:0 -50%}
.venn i:first-child{left:-8%;background:radial-gradient(circle at 60% 50%,rgba(207,224,122,.18),transparent 60%)}
.venn i:last-child{right:-8%;background:radial-gradient(circle at 40% 50%,rgba(141,179,106,.16),transparent 60%)}
.hero .wrap{position:relative;text-align:center}
.duo{font-size:clamp(3.2rem,10vw,9.6rem);line-height:.92;letter-spacing:-.035em;font-variation-settings:"opsz" 144,"SOFT" 50}
.duo span{display:inline-block}
.duo .amp{font-style:italic;color:var(--hl2);font-weight:300;margin:0 .06em}
.duo .w2{display:block}
.hero .names{margin-top:30px;font-size:1.05rem;color:var(--muted)}
.hero .names b{color:var(--ink);font-weight:600}
.hero .lead{margin:22px auto 36px;text-align:center}
.hero .row{justify-content:center}
.btn-wa{box-shadow:0 10px 30px -12px rgba(22,53,43,.7)}

/* Sucesión horizontal */
.hz{background:var(--accent);color:var(--bg);overflow:hidden}
.hz .pin{min-height:100vh;display:flex;flex-direction:column;justify-content:center;padding:110px 0 70px}
.hz .kicker{color:var(--hl)}
.hz .lead{color:#C7D3CB}
.legend{display:flex;gap:22px;margin-top:22px;font-size:.92rem;color:#C7D3CB}
.legend i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:8px;vertical-align:middle}
.lane{display:flex;gap:28px;margin-top:56px;padding-left:max(24px,calc((100vw - 1200px)/2));will-change:transform}
.card{flex:0 0 min(420px,82vw);background:rgba(237,241,236,.06);border:1px solid rgba(237,241,236,.16);border-radius:18px;padding:32px 30px 34px;position:relative}
.card .no{font-family:var(--display);font-size:4.2rem;line-height:1;color:rgba(237,241,236,.22);font-weight:300}
.card h3{font-size:1.75rem;margin:18px 0 12px}
.card p{color:#C7D3CB}
.who{display:inline-flex;gap:8px;margin-top:22px;flex-wrap:wrap}
.who span{font-size:.82rem;padding:6px 12px;border-radius:999px;color:#132A21}
.who .e{background:var(--hl)}.who .a{background:#B9D59B}
.hz.flat .lane{overflow-x:auto;scroll-snap-type:x mandatory;padding-bottom:16px;-webkit-overflow-scrolling:touch}
.hz.flat .card{scroll-snap-align:start}

/* Personas */
.people{display:grid;grid-template-columns:1fr 1fr;gap:28px;margin-top:56px}
@media (max-width:760px){.people{grid-template-columns:1fr}}
.pcard{border-top:2px solid var(--ink);padding-top:26px;display:grid;grid-template-columns:auto 1fr;gap:22px}
.mono{width:78px;height:78px;border-radius:50%;display:grid;place-items:center;font-family:var(--display);font-size:1.8rem;background:var(--hl);color:var(--ink)}
.pcard:nth-child(2) .mono{background:#B9D59B}
.pcard h3{font-size:1.9rem}
.pcard .role{color:var(--muted);margin:4px 0 12px}
.tags{display:flex;flex-wrap:wrap;gap:6px;margin:14px 0 18px}
.tags span{font-size:.85rem;padding:5px 11px;border:1px solid var(--line-strong);border-radius:999px}
.pcard a.lk{font-weight:600;text-underline-offset:4px}
'''
FYV["js"] = r'''
(function(){
  var RM = window.__RM;
  if (!RM) {
    gsap.timeline({ defaults: { ease: 'expo.out', duration: 1.5 } })
      .from('.duo .w1', { xPercent: -40, opacity: 0 }, .2)
      .from('.duo .w3', { xPercent: 40, opacity: 0 }, .2)
      .from('.duo .amp', { scale: .2, rotate: -40, opacity: 0, duration: 1.2 }, .75)
      .from('.hero .names, .hero .lead, .hero .row', { y: 16, opacity: 0, stagger: .1, duration: 1 }, 1.1);
    gsap.to('.venn i:first-child', { xPercent: 22, ease: 'none', scrollTrigger: { trigger: '.hero', start: 'top top', end: 'bottom top', scrub: true } });
    gsap.to('.venn i:last-child', { xPercent: -22, ease: 'none', scrollTrigger: { trigger: '.hero', start: 'top top', end: 'bottom top', scrub: true } });
  }
  var mm = gsap.matchMedia(), sec = document.querySelector('.hz');
  mm.add('(min-width: 900px) and (prefers-reduced-motion: no-preference)', function(){
    sec.classList.remove('flat');
    var lane = sec.querySelector('.lane');
    var dist = function(){ return lane.scrollWidth - window.innerWidth + 48; };
    gsap.to(lane, { x: function(){ return -dist(); }, ease: 'none',
      scrollTrigger: { trigger: sec.querySelector('.pin'), start: 'top top', end: function(){ return '+=' + dist(); }, pin: true, scrub: true, invalidateOnRefresh: true } });
    return function(){ sec.classList.add('flat'); };
  });
})();
'''
def fyv_body(s):
    pcards = ""
    for ini, n, role, txt, tags, num, show in [
        ("MF", "Marta Silvia Fiorentino", "Escribana", "Escrituras, poderes, certificaciones, testamentos y documentación de sociedades.", ["Escrituras", "Poderes", "Certificaciones", "Sociedades"], "5491153462954", "11 5346-2954"),
        ("MV", "Micaela Agustina Vacca", "Abogada", "Sucesiones, contratos y asesoramiento legal para personas y comercios.", ["Sucesiones", "Contratos", "Asesoramiento legal"], "5491130111988", "11 3011-1988")]:
        tg = "".join(f"<span>{E(t)}</span>" for t in tags)
        pcards += f'<article class="pcard"><div class="mono" aria-hidden="true">{ini}</div><div><h3>{E(n)}</h3><p class="role">{role}</p><p>{E(txt)}</p><div class="tags">{tg}</div><a class="lk" href="{wa(num, "Hola " + n.split()[0] + ", quisiera hacer una consulta.")}">WhatsApp {show}</a></div></article>'
    cards = ""
    for i, (h, p, who) in enumerate([
        ("Primera consulta", "Nos contás la situación y te decimos qué documentos reunir.", "ea"),
        ("Juicio sucesorio", "Se inicia en el juzgado hasta obtener la declaratoria de herederos.", "a"),
        ("Cesión de derechos", "Si un heredero cede su parte, se hace por escritura pública.", "e"),
        ("El inmueble", "Se inscribe a nombre de los herederos o se escritura la venta.", "e"),
        ("Todo en un lugar", "No tenés que coordinar entre dos estudios distintos.", "ea")], 1):
        w = ""
        if "e" in who: w += '<span class="e">Escribana</span>'
        if "a" in who: w += '<span class="a">Abogada</span>'
        cards += f'<article class="card"><div class="no" aria-hidden="true">{i:02d}</div><h3>{E(h)}</h3><p>{E(p)}</p><div class="who">{w}</div></article>'
    return nav(s, [("#sucesion", "Sucesiones"), ("#tramites", "Trámites"), ("#equipo", "Quiénes atienden"), ("#contacto", "Contacto")]) + f'''<main id="main">
<header class="hero" id="top"><div class="venn" aria-hidden="true"><i></i><i></i></div>
<div class="wrap">
<h1 class="duo"><span class="w1">Escribana</span> <span class="amp">&amp;</span><span class="w2"><span class="w3">abogada</span></span><span class="sr">, en el mismo estudio de Belgrano</span></h1>
<p class="names"><b>Marta S. Fiorentino</b> y <b>Micaela A. Vacca</b>, en el mismo estudio de Belgrano.</p>
<p class="lead">Escrituras, sucesiones, poderes y sociedades, en Av. Juramento 2017. Si tu trámite tiene una parte notarial y otra judicial, lo resolvemos juntas.</p>
<div class="row"><a class="btn btn-wa" href="{wa(s["wa"], s["wa_txt"])}">{WA_SVG}Consultar por WhatsApp</a><a class="btn btn-ghost" href="#tramites">Ver los trámites</a></div>
</div></header>
{facts(s)}
<section class="hz flat" id="sucesion"><div class="pin">
<div class="wrap"><p class="kicker">Sucesiones</p><h2 class="h2" data-split>Una sucesión, de punta a punta</h2>
<p class="lead" style="margin-top:18px">La escribana y la abogada llevan juntas cada parte del trámite.</p>
<p class="legend"><span><i style="background:var(--hl)"></i>Escribana</span><span><i style="background:#B9D59B"></i>Abogada</span></p></div>
<div class="lane">{cards}</div>
</div></section>
{tramites(s, "Trámites de la escribanía y el estudio", "Buscá el tema de tu trámite. Si no sabés cuál te corresponde, escribinos y te orientamos antes de que vengas.", ["Sucesión", "Poder", "Sociedad", "Escritura", "Certificación"])}
<section class="sec" id="equipo" style="padding-top:0"><div class="wrap"><p class="kicker">Quiénes atienden</p><h2 class="h2" data-split>Una escribana y una abogada</h2><div class="people">{pcards}</div></div></section>
{contact(s, "Coordinemos una cita")}
</main>
{foot(s)}'''

# ───────────────────────────── 3. SIVILO ─────────────────────────────
SIV = dict(
    slug="sivilo", name="Escribanía Sivilo", theme="#E5E3DE",
    title="Escribanía Sivilo · Registro Notarial 280 · Bajo Belgrano",
    desc="Escribano Federico M. Sivilo, Registro Notarial 280, en Juramento 1475, piso 9. Escrituras, poderes, certificaciones, sociedades y trámites de familia.",
    street="Juramento 1475, piso 9, oficina 3", tel_ld="", email="fedsivilo@gmail.com",
    wa="5491170505410", wa_txt="Hola, quisiera hacer una consulta en la escribanía.", wa_show="+54 9 11 7050-5410",
    phones=[], maps_q="Juramento 1475, Belgrano, Buenos Aires",
    addr_html="Juramento 1475,<br>piso 9, oficina 3", foot_line="Registro Notarial 280 · Bajo Belgrano, CABA",
    hours=[("Lunes a viernes", "10 a 17 h"), ("Sábado y domingo", "Cerrado")],
    fonts=["Newsreader", "Hanken Grotesk"],
    brand_html='<span class="mk" aria-hidden="true">280</span>Escribanía Sivilo',
    facts=[("Escribano", "Federico M. Sivilo"), ("Registro notarial", "N.º 280"), ("Dirección", "Juramento 1475, piso 9"), ("Horario", "Lunes a viernes, 10 a 17")],
    groups=[("Inmuebles", ["Escrituras de compraventa", "Donaciones", "Bien de familia", "Usufructo", "Propiedad horizontal", "Contratos de alquiler"]),
            ("Poderes", ["Poder general amplio", "Poder bancario", "Poder judicial", "Poder administrativo"]),
            ("Certificaciones", ["Certificación de firmas", "Certificación de fotocopias", "Legalizaciones", "Apostillas"]),
            ("Sociedades y familia", ["Constitución de S.A. y S.R.L.", "Inscripciones en la IGJ", "Autorizaciones de viaje y de manejo", "Testamentos y herencias"])],
)
SIV["tint2"] = "#E07B6F"
SIV["css"] = r'''
:root{--bg:#E5E3DE;--ink:#1F1D1A;--muted:#5B5650;--line:rgba(31,29,26,.14);--line-strong:rgba(31,29,26,.34);--accent:#A3302A;--accent-ink:#FFF8F4;--display:"Newsreader",Georgia,serif;--body:"Hanken Grotesk",system-ui,sans-serif;--r-btn:6px;--r-in:6px;--field:#EEECE8}
.brand .mk{font-family:var(--body);font-weight:800;font-size:.8rem;background:var(--ink);color:var(--bg);padding:4px 7px;border-radius:4px;letter-spacing:.02em}
.hero{min-height:100svh;padding:120px 0 70px;display:flex;align-items:flex-end;overflow:hidden;position:relative}
.hgrid{display:grid;grid-template-columns:1fr auto;align-items:end;gap:40px}
.reg{font-size:1rem;color:var(--muted);margin-bottom:6px}
.big{font-family:var(--display);font-weight:300;font-size:clamp(9rem,28vw,25rem);line-height:1;letter-spacing:-.06em;display:flex;margin-top:.1em}
.big .d{display:inline-block;overflow:hidden;line-height:.92;padding-top:.06em}
.big .d span{display:block}
.stamp{width:clamp(150px,18vw,230px);aspect-ratio:1;position:relative;color:var(--accent);margin-bottom:2vw}
.stamp svg{width:100%;height:100%}
.stamp .ring{transform-origin:50% 50%;animation:spin 28s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
.stamp .core{position:absolute;inset:0;display:grid;place-items:center;font-family:var(--display);font-style:italic;font-size:clamp(2.4rem,3.4vw,3.4rem)}
.hrow{display:grid;grid-template-columns:1.1fr .9fr;gap:40px;align-items:end;margin-top:44px;padding-top:28px;border-top:1px solid var(--line-strong)}
.hrow h1{font-size:clamp(2.2rem,4.4vw,3.8rem);font-style:italic;font-weight:300}
.hrow .lead{margin-bottom:22px}
@media (max-width:820px){.hgrid,.hrow{grid-template-columns:1fr}.stamp{justify-self:end;margin-top:-60px}}

/* Ascensor */
.lift{background:var(--ink);color:var(--bg)}
.lift .pin{min-height:100vh;display:flex;align-items:center;padding:110px 0 60px}
.lgrid{display:grid;grid-template-columns:.9fr 1.1fr;gap:72px;align-items:center}
.panel{border:1px solid rgba(229,227,222,.18);border-radius:10px;padding:36px;display:grid;grid-template-columns:auto 1fr;gap:34px;align-items:center;background:#262421}
.floors{display:flex;flex-direction:column-reverse;gap:5px}
.floors i{width:42px;height:22px;border-radius:3px;background:rgba(229,227,222,.09);font:600 .7rem/22px var(--body);text-align:center;font-style:normal;color:rgba(229,227,222,.4);transition:background .25s,color .25s}
.floors i.lit{background:var(--accent);color:#fff}
.disp{font-family:var(--display);font-size:clamp(7rem,13vw,11rem);line-height:.8;font-weight:300;font-variant-numeric:tabular-nums}
.disp small{display:block;font-family:var(--body);font-size:1rem;color:rgba(229,227,222,.6);margin-top:14px;letter-spacing:0}
.lift .kicker{color:#E07B6F}
.lsteps{list-style:none;margin:36px 0 0;padding:0}
.lsteps .st{padding:18px 0;border-top:1px solid rgba(229,227,222,.16);opacity:.35;transition:opacity .4s;display:flex;gap:18px}
.lsteps .st.on,.lsteps .st.done{opacity:1}
.lsteps .st b{font-family:var(--display);font-size:1.6rem;font-weight:400;display:block}
.lsteps .st span{color:rgba(229,227,222,.7)}
.lsteps .st em{font-style:normal;font-family:var(--display);color:#E07B6F;font-size:1.3rem;width:24px;flex:none}
.lift.flat .pin{min-height:0;padding:100px 0}
@media (max-width:899px){.lgrid{grid-template-columns:1fr}.panel{padding:26px}}

/* Banda legal */
.band{display:grid;grid-template-columns:1fr 1fr;gap:56px;align-items:start}
@media (max-width:820px){.band{grid-template-columns:1fr}}
.brows{list-style:none;margin:0;padding:0;border-top:2px solid var(--ink)}
.brows li{display:flex;justify-content:space-between;gap:16px;padding:18px 0;border-bottom:1px solid var(--line);font-family:var(--display);font-size:1.4rem}
.brows li span{font-family:var(--body);font-size:.92rem;color:var(--muted);align-self:center;text-align:right}
.tg h3{border-color:var(--accent)}
'''
SIV["js"] = r'''
(function(){
  var RM = window.__RM;
  if (!RM) {
    var tl = gsap.timeline({ defaults: { ease: 'expo.out' } });
    tl.from('.big .d span', { yPercent: 105, duration: 1.6, stagger: .12 }, .15)
      .from('.stamp', { scale: 1.8, rotate: -25, opacity: 0, duration: .5, ease: 'back.out(2.2)' }, 1.0)
      .from('.reg, .hrow', { opacity: 0, y: 14, duration: 1, stagger: .1 }, 1.1);
    gsap.to('.big', { yPercent: 12, ease: 'none', scrollTrigger: { trigger: '.hero', start: 'top top', end: 'bottom top', scrub: true } });
  }
  // Ascensor: el piso sube con el scroll
  var sec = document.querySelector('.lift'), disp = sec.querySelector('.disp .v'), fl = sec.querySelectorAll('.floors i');
  function show(f){ disp.textContent = f === 0 ? 'PB' : f; fl.forEach(function(e, i){ e.classList.toggle('lit', i <= f); }); }
  sec.addEventListener('prog', function(e){ var p = Math.min(1, e.detail / .75); show(Math.round(p * 9)); });
  sec.addEventListener('flat', function(){ show(9); });
})();
'''
def siv_body(s):
    floors = "".join(f"<i>{'PB' if i == 0 else i}</i>" for i in range(10))
    rows = "".join(f"<li>{E(a)}<span>{E(b)}</span></li>" for a, b in [("Sucesiones", "Con abogada especialista"), ("Divorcios", "Con abogada especialista"), ("Cesiones de derechos hereditarios", "En la escribanía"), ("Partición de bienes", "En la escribanía")])
    return nav(s, [("#llegar", "Cómo llegar"), ("#tramites", "Servicios"), ("#legal", "Asesoramiento"), ("#contacto", "Contacto")]) + f'''<main id="main">
<header class="hero" id="top"><div class="wrap">
<div class="hgrid"><div><p class="reg">Registro Notarial</p><div class="big" aria-label="280"><span class="d"><span>2</span></span><span class="d"><span>8</span></span><span class="d"><span>0</span></span></div></div>
<div class="stamp" aria-hidden="true"><svg viewBox="0 0 200 200"><defs><path id="circ" d="M100 100m-78 0a78 78 0 1 1 156 0a78 78 0 1 1-156 0"/></defs><g class="ring"><text font-family="Hanken Grotesk" font-weight="700" font-size="12.5" fill="currentColor"><textPath href="#circ" textLength="482" lengthAdjust="spacing">ESCRIBANÍA SIVILO · BAJO BELGRANO · REGISTRO 280 ·</textPath></text></g><circle cx="100" cy="100" r="94" fill="none" stroke="currentColor" stroke-width="1.5"/><circle cx="100" cy="100" r="60" fill="none" stroke="currentColor" stroke-width="1"/></svg><div class="core">FS</div></div></div>
<div class="hrow"><h1>Escribanía en Bajo Belgrano</h1><div><p class="lead">Federico M. Sivilo. Escrituras, poderes y certificaciones, con más de 20 años en el barrio.</p>
<div class="row"><a class="btn btn-wa" href="{wa(s["wa"], s["wa_txt"])}">{WA_SVG}Escribir por WhatsApp</a><a class="btn btn-ghost" href="#tramites">Ver servicios</a></div></div></div>
</div></header>
{facts(s)}
<section class="lift flat" id="llegar" data-steps><div class="pin"><div class="wrap lgrid">
<div class="panel" aria-hidden="true"><div class="floors">{floors}</div><div class="disp"><span class="v">PB</span><small>Piso actual</small></div></div>
<div><p class="kicker">Cómo llegar</p><h2 class="h2" data-split>Te esperamos en el piso 9</h2>
<ol class="lsteps">
<li class="st"><em>1</em><div><b>Juramento 1475</b><span>Entrás por planta baja, en Bajo Belgrano.</span></div></li>
<li class="st"><em>2</em><div><b>Ascensor hasta el 9</b><span>Si llegás antes, podés esperar en la recepción del edificio.</span></div></li>
<li class="st"><em>3</em><div><b>Oficina 3</b><span>Ahí está la sala de firmas, con ventanal sobre Juramento.</span></div></li>
<li class="st"><em>4</em><div><b>De lunes a viernes, de 10 a 17</b><span>Escribinos antes y te decimos qué documentación traer.</span></div></li>
</ol></div>
</div></div></section>
{tramites(s, "Servicios de la escribanía", "Escrituras, poderes, certificaciones y sociedades. Escribí lo que necesitás y te mostramos dónde está.", ["Poder", "Viaje", "Apostilla", "Sociedad", "Escritura"])}
<section class="sec" id="legal" style="padding-top:0"><div class="wrap band">
<div><p class="kicker">Asesoramiento legal</p><h2 class="h2" data-split>La parte legal y la notarial, en un solo lugar</h2><p class="lead" style="margin-top:20px">Trabajamos con abogadas especialistas en sucesiones y divorcios, así no tenés que buscar a otro profesional.</p></div>
<ul class="brows">{rows}</ul>
</div></section>
{contact(s, "Pasá por la escribanía")}
</main>
{foot(s)}'''

# ───────────────────────────── 4. CORVALÁN OLIVERA ─────────────────────────────
COR = dict(
    slug="corvalan-olivera", name="Escribanía Corvalán Olivera", theme="#2443B0",
    title="Escribanía Corvalán Olivera · Escribanía en Belgrano",
    desc="Escribano Leandro A. Corvalán Olivera en Echeverría 2850, Belgrano. Escrituras, sucesiones, poderes, certificaciones y trámites para consorcios.",
    street="Echeverría 2850, planta baja 2", tel_ld="+54 11 4784-8670", email="escribanocorvalan@gmail.com",
    wa="5491166932133", wa_txt="Hola, quisiera hacer una consulta en la escribanía.", wa_show="+54 9 11 6693-2133",
    phones=["4784-8670", "4783-0251"], maps_q="Echeverría 2850, Belgrano, Buenos Aires",
    addr_html="Echeverría 2850,<br>planta baja 2", foot_line="Escribanía en Belgrano, CABA",
    hours=[("Lunes a viernes", "12:30 a 18:30 h"), ("Sábado y domingo", "Cerrado")],
    fonts=["Literata", "Public Sans"],
    brand_html='<svg width="26" height="26" viewBox="0 0 26 26" aria-hidden="true"><path d="M3 23V11a10 10 0 0 1 20 0v12" fill="none" stroke="currentColor" stroke-width="2"/><path d="M9 23v-8h8v8" fill="none" stroke="currentColor" stroke-width="2"/></svg>Corvalán Olivera',
    facts=[("Escribano", "Leandro A. Corvalán Olivera"), ("Dirección", "Echeverría 2850, PB 2"), ("Horario", "Lunes a viernes, 12:30 a 18:30"), ("Teléfono", "4784-8670")],
    groups=[("Inmuebles", ["Escrituras de compraventa", "Boletos de compraventa", "Donaciones", "Usufructo", "Protección de la vivienda", "Contratos de locación"]),
            ("Familia y herencias", ["Sucesiones", "Cesión de derechos", "Poderes", "Revocatorias", "Autorizaciones de viaje"]),
            ("Empresas y consorcios", ["Constitución de sociedades", "Rúbricas", "Reglamentos de copropiedad", "Transcripciones para consorcios", "Protocolizaciones"]),
            ("Certificaciones y actas", ["Certificación de firmas", "Certificación de fotocopias", "Actas notariales", "Actas de domicilio", "Constataciones"])],
)
COR["tint2"] = "#7D97F0"
COR["css"] = r'''
:root{--bg:#F5F6F9;--ink:#0F1B3D;--muted:#4A5677;--line:rgba(15,27,61,.12);--line-strong:rgba(15,27,61,.3);--accent:#2443B0;--accent-ink:#fff;--display:"Literata",Georgia,serif;--body:"Public Sans",system-ui,sans-serif;--r-btn:10px;--r-in:10px;--field:#fff}
.hero{min-height:100svh;display:flex;align-items:center;padding:130px 0 80px;position:relative;overflow:hidden}
.hero .grid{display:grid;grid-template-columns:1.35fr .65fr;gap:56px;align-items:end}
@media (max-width:900px){.hero .grid{grid-template-columns:1fr}}
.hero h1{font-size:clamp(2.8rem,5.9vw,5.4rem);letter-spacing:-.03em;line-height:1}
.roll{display:block;height:1.12em;overflow:hidden;color:var(--accent);position:relative}
.roll span{display:block;height:1.12em;position:absolute;left:0;right:0;top:0;white-space:nowrap}
.hero .lead{margin:30px 0 36px}
.open{border:1px solid var(--line-strong);border-radius:16px;padding:26px;background:#fff}
.open .st8{display:flex;align-items:center;gap:10px;font-weight:700;font-size:1.05rem}
.open .st8 i{width:10px;height:10px;border-radius:50%;background:#9AA3BA}
.open.is-open .st8 i{background:#1E9E62;box-shadow:0 0 0 0 rgba(30,158,98,.5);animation:pulse 2s infinite}
@keyframes pulse{70%{box-shadow:0 0 0 10px rgba(30,158,98,0)}}
.open p{color:var(--muted);margin-top:8px}
.open hr{border:0;border-top:1px solid var(--line);margin:18px 0}
.open address{font-style:normal;font-family:var(--display);font-size:1.3rem;line-height:1.3}
.grid-bg{position:absolute;inset:0;background-image:linear-gradient(var(--line) 1px,transparent 1px),linear-gradient(90deg,var(--line) 1px,transparent 1px);background-size:64px 64px;mask-image:radial-gradient(ellipse at 70% 40%,#000 0%,transparent 65%);-webkit-mask-image:radial-gradient(ellipse at 70% 40%,#000 0%,transparent 65%);pointer-events:none}

/* Consorcios: edificio */
.cons{background:var(--accent);color:#fff}
.cons .pin{min-height:100vh;display:flex;align-items:center;padding:110px 0 60px}
.cgrid{display:grid;grid-template-columns:1fr 1fr;gap:72px;align-items:center}
.cons .kicker{color:#B9C6F5}.cons .lead{color:#D9E0FA}
.bld{position:relative;max-width:380px;margin-inline:auto;width:100%}
.bld svg{width:100%;height:auto}
.bld .win{fill:rgba(255,255,255,.12);transition:fill .35s}
.bld .win.lit{fill:#FFD166}
.csteps{list-style:none;margin:36px 0 0;padding:0}
.csteps .st{padding:18px 0;border-top:1px solid rgba(255,255,255,.22);opacity:.4;transition:opacity .4s}
.csteps .st.on,.csteps .st.done{opacity:1}
.csteps .st b{display:block;font-family:var(--display);font-size:1.5rem;font-weight:500}
.csteps .st span{color:#D9E0FA}
.cons.flat .pin{min-height:0;padding:100px 0}
@media (max-width:899px){.cgrid{grid-template-columns:1fr;gap:40px}.bld{max-width:260px}}

/* 3 pasos */
.three{display:grid;grid-template-columns:repeat(3,1fr);gap:28px;margin-top:56px;counter-reset:s}
@media (max-width:820px){.three{grid-template-columns:1fr}}
.three article{background:#fff;border:1px solid var(--line);border-radius:16px;padding:30px}
.three .n{width:44px;height:44px;border-radius:50%;background:var(--accent);color:#fff;display:grid;place-items:center;font-weight:700;margin-bottom:22px}
.three h3{font-size:1.6rem;margin-bottom:10px}
.three p{color:var(--muted)}
'''
COR["js"] = r'''
(function(){
  var RM = window.__RM;
  // Palabra que rota en el título
  var words = ['escrituras.', 'sucesiones.', 'poderes.', 'consorcios.'], i = 0, box = document.querySelector('.roll');
  if (!RM) setInterval(function(){
    i = (i + 1) % words.length;
    var cur = box.querySelector('span'), nx = document.createElement('span'); nx.textContent = words[i];
    box.appendChild(nx);
    gsap.fromTo(nx, { yPercent: 100 }, { yPercent: -100 * 0, duration: .8, ease: 'expo.out' });
    gsap.to(cur, { yPercent: -100, duration: .8, ease: 'expo.out', onComplete: function(){ cur.remove(); } });
  }, 2300);
  // ¿Está abierto ahora? (hora de Buenos Aires)
  var card = document.querySelector('.open');
  try {
    var parts = new Intl.DateTimeFormat('es-AR', { timeZone: 'America/Argentina/Buenos_Aires', weekday: 'short', hour: 'numeric', minute: 'numeric', hour12: false }).formatToParts(new Date());
    var g = function(t){ var p = parts.find(function(x){ return x.type === t; }); return p ? p.value : ''; };
    var wd = g('weekday').toLowerCase(), mins = parseInt(g('hour'), 10) * 60 + parseInt(g('minute'), 10);
    var weekday = !/^(sáb|dom)/.test(wd), on = weekday && mins >= 750 && mins < 1110;
    card.classList.toggle('is-open', on);
    card.querySelector('.st8 b').textContent = on ? 'Abierto ahora' : 'Cerrado ahora';
    card.querySelector('.when').textContent = on ? 'Atendemos hasta las 18:30.' : 'Atendemos de lunes a viernes, de 12:30 a 18:30. Podés escribirnos igual.';
  } catch (e) {}
  if (!RM) {
    gsap.from('.hero h1 > span:first-child, .roll, .hero .lead, .hero .row', { y: 24, opacity: 0, duration: 1.1, stagger: .1, ease: 'expo.out', delay: .15 });
    gsap.from('.open', { x: 30, opacity: 0, duration: 1.2, ease: 'expo.out', delay: .6 });
    gsap.from('.three article', { y: 30, opacity: 0, duration: .9, stagger: .15, ease: 'power3.out', scrollTrigger: { trigger: '.three', start: 'top 80%' } });
  }
  // Edificio: las ventanas se encienden piso por piso
  var sec = document.querySelector('.cons'), wins = Array.prototype.slice.call(sec.querySelectorAll('.win'));
  function light(p){ var n = Math.round(p * wins.length); wins.forEach(function(w, j){ w.classList.toggle('lit', j < n); }); }
  sec.addEventListener('prog', function(e){ light(Math.min(1, e.detail / .85)); });
  sec.addEventListener('flat', function(){ light(1); });
})();
'''
def cor_building():
    wins = []
    for fl in range(6):            # de abajo hacia arriba
        y = 300 - fl * 44
        for c in range(4):
            x = 52 + c * 52
            wins.append(f'<rect class="win" x="{x}" y="{y}" width="30" height="26" rx="2"/>')
    return f'''<svg viewBox="0 0 300 400" aria-hidden="true"><rect x="30" y="40" width="240" height="340" rx="4" fill="none" stroke="#fff" stroke-opacity=".7" stroke-width="2"/><path d="M20 40h260" stroke="#fff" stroke-width="2"/><rect x="128" y="342" width="44" height="38" fill="none" stroke="#fff" stroke-width="2"/>{"".join(wins)}<path d="M0 380h300" stroke="#fff" stroke-opacity=".5"/></svg>'''
def cor_body(s):
    return nav(s, [("#consorcios", "Consorcios"), ("#tramites", "Trámites"), ("#pasos", "Cómo trabajamos"), ("#contacto", "Contacto")]) + f'''<main id="main">
<header class="hero" id="top"><div class="grid-bg" aria-hidden="true"></div><div class="wrap grid">
<div><h1><span>Tu escribanía para</span> <span class="roll" aria-hidden="true"><span>escrituras.</span></span><span class="sr">escrituras, sucesiones, poderes y consorcios.</span></h1>
<p class="lead">Escribanía de barrio en Belgrano. El escribano Leandro A. Corvalán Olivera te atiende en Echeverría 2850.</p>
<div class="row"><a class="btn btn-wa" href="{wa(s["wa"], s["wa_txt"])}">{WA_SVG}Escribir por WhatsApp</a><a class="btn btn-ghost" href="#tramites">Ver los trámites</a></div></div>
<aside class="open" aria-live="polite"><div class="st8"><i aria-hidden="true"></i><b>Horario</b></div><p class="when">Lunes a viernes, de 12:30 a 18:30.</p><hr><address>Echeverría 2850,<br>planta baja 2, Belgrano</address></aside>
</div></header>
{facts(s)}
<section class="cons flat" id="consorcios" data-steps><div class="pin"><div class="wrap cgrid">
<div><p class="kicker">Consorcios</p><h2 class="h2" data-split>Todo lo notarial de tu edificio, sin salir del barrio</h2>
<ol class="csteps">
<li class="st"><b>Reglamentos de copropiedad</b><span>Redacción y protocolización del reglamento del edificio.</span></li>
<li class="st"><b>Transcripciones</b><span>Transcribimos las actas de asamblea que necesita la administración.</span></li>
<li class="st"><b>Rúbricas</b><span>Rúbrica de los libros del consorcio.</span></li>
<li class="st"><b>Actas y constataciones</b><span>Actas notariales cuando hay que dejar constancia de algo.</span></li>
</ol></div>
<div class="bld">{cor_building()}</div>
</div></div></section>
{tramites(s, "Trámites de la escribanía", "Si tu trámite no está en la lista, escribinos igual: te decimos si lo hacemos y qué traer.", ["Sucesión", "Poder", "Consorcio", "Acta", "Viaje"])}
<section class="sec" id="pasos" style="padding-top:0"><div class="wrap"><p class="kicker">Cómo trabajamos</p><h2 class="h2" data-split>Tu trámite en tres pasos</h2>
<div class="three">
<article><div class="n">1</div><h3>Escribinos</h3><p>Por WhatsApp o al 4784-8670. Te decimos qué documentación traer.</p></article>
<article><div class="n">2</div><h3>Preparamos el trámite</h3><p>Pedimos los certificados y redactamos lo que haga falta.</p></article>
<article><div class="n">3</div><h3>Venís a firmar</h3><p>En Echeverría 2850, de lunes a viernes de 12:30 a 18:30.</p></article>
</div></div></section>
{contact(s)}
</main>
{foot(s)}'''

# ───────────────────────────── 5. HD.B ESCRIBANAS ─────────────────────────────
HDB = dict(
    slug="hdb-escribanas", name="HD.B Escribanas", theme="#4A2346",
    title="HD.B Escribanas · De la reserva a la escritura · Belgrano",
    desc="Giselle Hollar Dalmau y Rocío Bintureira, escribanas en Arcos 2419, Belgrano. Compraventas, créditos hipotecarios, certificaciones y poderes.",
    street="Arcos 2419, piso 13 A", tel_ld="", email="info@escribaniahdb.com.ar",
    wa="5491123991738", wa_txt="Hola, quisiera hacer una consulta con la escribanía.", wa_show="+54 9 11 2399-1738",
    phones=[], maps_q="Arcos 2419, Belgrano, Buenos Aires", instagram="https://instagram.com/hdb.escribanas", instagram_show="@hdb.escribanas",
    addr_html="Arcos 2419,<br>piso 13 A", foot_line="Escribanas en Belgrano, CABA",
    hours=[("Lunes a jueves", "10:30 a 16:30 h"), ("Viernes", "10:30 a 15:30 h"), ("Sábado y domingo", "Cerrado")],
    fonts=["Playfair Display", "Manrope"],
    brand_html='<span style="font-family:var(--display);font-weight:600">HD<span style="color:var(--rose)">.</span>B</span><span style="font-family:var(--body);font-size:.85rem;opacity:.75">Escribanas</span>',
    facts=[("Dirección", "Arcos 2419, 13.º A"), ("Horario", "Lunes a jueves, 10:30 a 16:30"), ("Escribanas", "Hollar Dalmau y Bintureira"), ("Instagram", "@hdb.escribanas")],
    groups=[("Compraventas", ["Estudio de títulos", "Certificados y deudas", "Escritura e inscripción"]),
            ("Créditos hipotecarios", ["Coordinación con el banco", "Firma de la hipoteca", "Inscripción del título"]),
            ("Certificaciones", ["Certificación de firmas", "Copias certificadas"]),
            ("Poderes y autorizaciones", ["Poderes", "Autorizaciones de viaje"])],
)
HDB["tint2"] = "#E7A6B9"
HDB["css"] = r'''
:root{--bg:#F7F1F2;--ink:#2B1729;--muted:#6B5868;--line:rgba(43,23,41,.12);--line-strong:rgba(43,23,41,.3);--accent:#4A2346;--accent-ink:#FBEFF3;--rose:#D9839F;--display:"Playfair Display",Georgia,serif;--body:"Manrope",system-ui,sans-serif;--r-in:999px;--field:#fff}
.hero{min-height:100svh;display:flex;align-items:center;padding:130px 0 80px;overflow:hidden;position:relative}
.hero h1{font-size:clamp(3rem,8vw,7.2rem);letter-spacing:-.025em;line-height:1.02;position:relative}
.hero h1 .w{display:inline-block}
.hero h1 em{font-style:italic;color:var(--accent)}
.hero h1 .to{display:block;padding-left:clamp(40px,14vw,220px)}
.route{position:absolute;left:0;top:0;width:100%;height:100%;overflow:visible;pointer-events:none}
.route path{fill:none;stroke:var(--rose);stroke-width:2;stroke-dasharray:4 8}
.hero .lead{margin:36px 0 34px;max-width:50ch}
.house{display:inline-block;width:.62em;height:.62em;vertical-align:.02em;margin-left:.12em;color:var(--rose)}
.blob{position:absolute;right:-12vw;top:10vh;width:52vw;aspect-ratio:1;border-radius:50%;background:radial-gradient(circle at 40% 40%,rgba(217,131,159,.28),rgba(217,131,159,0) 62%);filter:blur(10px);pointer-events:none}

/* Recorrido del crédito */
.loan{background:var(--accent);color:var(--accent-ink)}
.loan .pin{min-height:100vh;display:flex;flex-direction:column;justify-content:center;padding:110px 0 60px}
.loan .kicker{color:#F2B8CA}.loan .lead{color:#E3CBD8}
.path-wrap{position:relative;margin-top:56px}
.path-wrap svg{width:100%;height:auto;overflow:visible}
.path-wrap .base{fill:none;stroke:rgba(251,239,243,.2);stroke-width:2}
.path-wrap .prog{fill:none;stroke:var(--rose);stroke-width:3;stroke-linecap:round}
.key{fill:#FBEFF3}
.stations{display:grid;grid-template-columns:repeat(4,1fr);gap:24px;margin-top:28px;list-style:none;padding:0}
.stations .st{opacity:.4;transition:opacity .4s,transform .4s}
.stations .st.on,.stations .st.done{opacity:1}
.stations .st.on{transform:translateY(-4px)}
.stations b{display:block;font-family:var(--display);font-size:1.55rem;font-weight:500;margin-bottom:6px}
.stations span{color:#E3CBD8;font-size:.98rem}
.loan.flat .pin{min-height:0;padding:100px 0}
.loan.flat .path-wrap{display:none}
@media (max-width:899px){.stations{grid-template-columns:1fr 1fr}}
@media (max-width:560px){.stations{grid-template-columns:1fr}}

.people{display:grid;grid-template-columns:1fr 1fr;gap:28px;margin-top:56px}
@media (max-width:760px){.people{grid-template-columns:1fr}}
.pc{background:#fff;border-radius:28px;padding:34px;display:flex;gap:22px;align-items:center}
.pc .mono{width:84px;height:84px;flex:none;border-radius:50%;background:linear-gradient(140deg,#F2B8CA,#D9839F);display:grid;place-items:center;font-family:var(--display);font-size:1.9rem;color:var(--accent)}
.pc h3{font-size:1.75rem}
.pc p{color:var(--muted);margin-top:4px}
.chip[aria-pressed=true]{background:var(--accent);color:#fff}
'''
HDB["js"] = r'''
(function(){
  var RM = window.__RM;
  if (!RM) {
    var tl = gsap.timeline({ defaults: { ease: 'expo.out' } });
    tl.from('.hero h1 .w', { y: 40, opacity: 0, duration: 1.3, stagger: .08 }, .15)
      .from('.house', { scale: 0, rotate: -30, duration: .8, ease: 'back.out(2.5)' }, 1.6)
      .from('.hero .lead, .hero .row', { y: 16, opacity: 0, duration: 1, stagger: .1 }, 1.2);
    gsap.to('.blob', { yPercent: 30, ease: 'none', scrollTrigger: { trigger: '.hero', start: 'top top', end: 'bottom top', scrub: true } });
  }
  // La llave recorre el camino del crédito
  var sec = document.querySelector('.loan'), path = sec.querySelector('.prog'), key = sec.querySelector('.key'), L = path.getTotalLength();
  path.style.strokeDasharray = L; path.style.strokeDashoffset = L;
  function go(p){ path.style.strokeDashoffset = L * (1 - p); var pt = path.getPointAtLength(L * p); key.setAttribute('transform', 'translate(' + pt.x + ',' + pt.y + ')'); }
  go(0);
  sec.addEventListener('prog', function(e){ go(Math.min(1, e.detail / .9)); });
  sec.addEventListener('flat', function(){ go(1); });
})();
'''
def hdb_body(s):
    house = '<svg class="house" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><path d="M3 11 12 4l9 7v9H3z"/><path d="M10 20v-6h4v6"/></svg>'
    return nav(s, [("#credito", "Créditos hipotecarios"), ("#tramites", "Servicios"), ("#equipo", "Las escribanas"), ("#contacto", "Contacto")]) + f'''<main id="main">
<header class="hero" id="top"><div class="blob" aria-hidden="true"></div><div class="wrap">
<h1><span class="w">De la</span> <span class="w"><em>reserva</em></span><span class="to"><span class="w">a la</span> <span class="w"><em>escritura</em>{house}</span></span></h1>
<p class="lead">Giselle Hollar Dalmau y Rocío Bintureira te acompañan en compraventas, créditos hipotecarios y certificaciones, en Arcos 2419, Belgrano.</p>
<div class="row"><a class="btn btn-wa" href="{wa(s["wa"], s["wa_txt"])}">{WA_SVG}Escribir por WhatsApp</a><a class="btn btn-ghost" href="#credito">Comprar con crédito</a></div>
</div></header>
{facts(s)}
<section class="loan flat" id="credito" data-steps><div class="pin"><div class="wrap">
<p class="kicker">Créditos hipotecarios</p><h2 class="h2" data-split>Tu escritura con crédito, paso a paso</h2>
<p class="lead" style="margin-top:18px">Coordinamos fechas, documentos y lugar de firma con el banco para que llegues a la escritura sin sorpresas.</p>
<div class="path-wrap" aria-hidden="true"><svg viewBox="0 0 1200 120"><path class="base" d="M10 90 C 200 90, 220 30, 400 30 S 600 100, 800 80 S 1050 20, 1190 40"/><path class="prog" d="M10 90 C 200 90, 220 30, 400 30 S 600 100, 800 80 S 1050 20, 1190 40"/><g class="key"><circle r="13" fill="#FBEFF3"/><circle r="5" fill="#4A2346"/></g></svg></div>
<ol class="stations">
<li class="st"><b>Escribinos</b><span>Con el crédito aprobado o en trámite, nos escribís por WhatsApp.</span></li>
<li class="st"><b>Revisamos el inmueble</b><span>Hacemos el estudio de títulos y pedimos los certificados.</span></li>
<li class="st"><b>Firmás con el banco</b><span>Coordinamos la firma de la escritura y la hipoteca con la entidad.</span></li>
<li class="st"><b>Inscribimos tu título</b><span>Después de la firma, inscribimos la escritura a tu nombre.</span></li>
</ol></div></div></section>
{tramites(s, "Servicios de la escribanía", "Si no sabés qué trámite necesitás, contanos tu situación y te orientamos.", ["Crédito", "Compraventa", "Poder", "Viaje", "Certificación"])}
<section class="sec" id="equipo" style="padding-top:0"><div class="wrap"><p class="kicker">Las escribanas</p><h2 class="h2" data-split>Dos escribanas, un mismo estudio</h2>
<div class="people">
<article class="pc"><div class="mono" aria-hidden="true">GH</div><div><h3>Giselle Hollar Dalmau</h3><p>Escribana. Registro Notarial N.º 1667, Ciudad de Buenos Aires.</p></div></article>
<article class="pc"><div class="mono" aria-hidden="true">RB</div><div><h3>Rocío Bintureira</h3><p>Escribana. Atención en Arcos 2419, Belgrano.</p></div></article>
</div></div></section>
{contact(s)}
</main>
{foot(s)}'''


# ───────────────────────────── PÁGINA DE PROPUESTA ─────────────────────────────
PROP = {
    "romero-pierri":   dict(host="escribaniaromeropierri.com", before=6.6, after=0.9, line="En un celular, tu web tarda 6,6 segundos en mostrar su contenido. Esta tarda menos de uno. En computadora, 1,6 contra 0,2.", m=dict(date="3 de diciembre de 2026", mob=(6.6, 0.9, 71, 100), desk=(1.6, 0.2, 88, 100), shift_desk=True)),
    "estudio-fyv":     dict(host="estudiofyv.com.ar", before=4.5, after=2.3, line="Hoy tu web tarda 4,5 segundos en mostrarse en un celular, y los primeros 3,3 se ve en blanco. Esta tarda 2,3."),
    "sivilo":          dict(host="tu-dominio.com.ar", before=6.6, after=2.2, line="Hoy tu web tarda 6,6 segundos en un celular y vive en un subdominio de Webflow. Esta tarda 2,2 y queda en tu propio dominio."),
    "corvalan-olivera":dict(host="corvalanescribania.com", before=5.4, after=2.3, line="En la prueba de Google tu web tarda 5,4 segundos y la página salta mientras carga. Esta tarda 2,3 y no salta."),
    "hdb-escribanas":  dict(host="escribaniahdb.com.ar", before=None, after=2.2, line="Hoy escribaniahdb.com.ar no abre: quien las busca solo encuentra el Instagram. Esta carga en 2,2 segundos."),
}
IVAN_WA = ""   # número de WhatsApp de CAI Launch, solo dígitos (ej. 5491100000000). Vacío = sin botón.
PRICE = ""     # ej. "100.000 ARS". Vacío = no se muestra.

PROP_CSS = r"""
:root{--bg:#0E1013;--ink:#EEF0F2;--muted:#9BA3AD;--line:rgba(238,240,242,.12)}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font-family:"Instrument Sans",system-ui,sans-serif;line-height:1.55;-webkit-font-smoothing:antialiased}
a{color:inherit}.w{width:min(1320px,100% - 32px);margin:0 auto}
.top{display:flex;justify-content:space-between;align-items:center;gap:16px;padding:18px 0;font-size:.92rem;color:var(--muted)}
.top b{white-space:nowrap;color:var(--ink);font-family:Fraunces,serif;font-weight:600;font-size:1.1rem;letter-spacing:-.01em}
.intro{padding:28px 0 22px;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:end;gap:20px}
h1{font-family:Fraunces,serif;font-weight:350;font-size:clamp(2rem,4.6vw,3.6rem);line-height:1.02;letter-spacing:-.02em;margin:0;max-width:18ch}
.intro p{margin:12px 0 0;color:var(--muted);max-width:52ch}
.ctrl{display:flex;flex-wrap:wrap;gap:8px}
.ctrl button,.ctrl a{font:inherit;font-size:.92rem;min-height:44px;padding:0 16px;border-radius:999px;border:1px solid var(--line);background:transparent;color:var(--ink);cursor:pointer;text-decoration:none;display:inline-flex;align-items:center;gap:8px}
.ctrl [aria-pressed=true]{background:var(--ink);color:var(--bg)}
.stage{position:relative;display:grid;grid-template-columns:1fr auto;gap:36px;align-items:center;padding:34px;border-radius:28px;background:radial-gradient(ellipse at 30% 20%,color-mix(in srgb,var(--tint) 38%,transparent),transparent 60%),#16191D;overflow:hidden}
.stage[data-view=desk]{grid-template-columns:1fr}.stage[data-view=desk] .phone{display:none}
.stage[data-view=phone]{grid-template-columns:1fr;justify-items:center}.stage[data-view=phone] .laptop{display:none}
.laptop{min-width:0}
.bar{display:flex;align-items:center;gap:10px;background:#24282E;border-radius:12px 12px 0 0;padding:10px 14px}
.bar i{width:11px;height:11px;border-radius:50%;background:#3B4048}.bar i:nth-child(1){background:#FF5F57}.bar i:nth-child(2){background:#FEBC2E}.bar i:nth-child(3){background:#28C840}
.url{flex:1;margin-left:10px;background:#16191D;border-radius:8px;padding:6px 12px;font-size:.82rem;color:#C3C9D0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.screen{position:relative;overflow:hidden;background:#fff;border-radius:0 0 12px 12px;box-shadow:0 40px 80px -30px rgba(0,0,0,.7)}
.screen iframe{position:absolute;left:0;top:0;border:0;transform-origin:0 0;background:#fff}
.phone{width:var(--pw,300px);padding:34px 11px 16px;border-radius:44px;background:#060708;box-shadow:0 0 0 2px #2A2E34,0 40px 80px -30px rgba(0,0,0,.8);position:relative}
.phone .screen{border-radius:8px 8px 30px 30px}
.phone::before{content:"";position:absolute;top:12px;left:50%;width:74px;height:12px;margin-left:-37px;border-radius:10px;background:#1C1F23}
.hint{position:absolute;left:50%;bottom:18px;transform:translateX(-50%);background:rgba(14,16,19,.82);backdrop-filter:blur(8px);padding:8px 14px;border-radius:999px;font-size:.85rem;color:#DDE1E5;pointer-events:none;transition:opacity .4s;white-space:nowrap}
.hint.off{opacity:0}
.facts{display:grid;grid-template-columns:1.1fr .9fr;gap:40px;padding:56px 0 24px;align-items:center}
.facts h2{font-family:Fraunces,serif;font-weight:350;font-size:clamp(1.6rem,3vw,2.4rem);line-height:1.15;margin:0}
.bars{display:grid;gap:14px}
.brow{display:grid;grid-template-columns:110px 1fr auto;gap:14px;align-items:center;font-size:.95rem}
.brow span:first-child{color:var(--muted)}
.track{height:12px;border-radius:6px;background:#23272D;overflow:hidden}
.track b{display:block;height:100%;border-radius:6px;background:#5C636D;width:0;transition:width 1.6s cubic-bezier(.2,.8,.2,1)}
.brow.new .track b{background:var(--tint2)}
.brow em{font-style:normal;font-variant-numeric:tabular-nums;min-width:48px;text-align:right}
.src{font-size:.82rem;color:var(--muted);margin-top:10px}
.facts.two{grid-template-columns:1fr;gap:28px}.facts.two h2{max-width:30ch}
.devs{display:grid;grid-template-columns:1fr 1fr;gap:20px}
.dev{border:1px solid rgba(255,255,255,.1);border-radius:16px;padding:22px 24px}
.dev h3{font-family:Fraunces,serif;font-weight:400;font-size:1.25rem;margin:0 0 16px}
.score{display:flex;justify-content:space-between;align-items:baseline;gap:12px;margin:18px 0 0;padding-top:14px;border-top:1px solid rgba(255,255,255,.1);font-size:.95rem}
.score span{color:var(--muted)}.score strong{font-weight:500;font-variant-numeric:tabular-nums;font-size:1.15rem}.score i{font-style:normal;color:var(--muted)}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
.dnote{margin:12px 0 0;font-size:.88rem;color:var(--muted)}
.facts.two .src{margin-top:0}
.inc{padding:40px 0 30px;border-top:1px solid var(--line);display:grid;grid-template-columns:1fr 1.4fr;gap:40px}
.inc h2{font-family:Fraunces,serif;font-weight:350;font-size:clamp(1.6rem,3vw,2.4rem);margin:0}
.inc ul{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:1fr 1fr;gap:0 32px}
.inc li{padding:14px 0;border-bottom:1px solid var(--line)}
.cta{margin:30px 0 70px;padding:36px;border-radius:24px;background:var(--ink);color:var(--bg);display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:20px}
.cta p{margin:0;font-family:Fraunces,serif;font-size:clamp(1.3rem,2.4vw,1.9rem);line-height:1.2;max-width:30ch}
.cta a{background:#25D366;color:#062E15;text-decoration:none;font-weight:700;padding:16px 24px;border-radius:999px}
.price{font-family:"Instrument Sans",sans-serif;font-size:1rem;opacity:.7;display:block;margin-top:8px}
footer{padding:0 0 40px;color:var(--muted);font-size:.85rem}
@media (max-width:900px){
 .stage{padding:18px;border-radius:20px;grid-template-columns:1fr}
 .stage[data-view=both] .laptop{display:none}.stage[data-view=both]{justify-items:center}
 .facts,.inc,.devs{grid-template-columns:1fr;gap:24px}.inc ul{grid-template-columns:1fr}
 .ctrl .both{display:none}.cta{padding:26px}
}
"""

def _n(x):
    return f"{x:g}".replace(".", ",")

def facts_html(d, bars):
    m = d.get("m")
    if not m:
        return f'<section class="facts"><h2>{E(d["line"])}</h2><div><div class="bars">{bars}</div><p class="src">Segundos hasta ver el contenido principal en un celular. Medido con PageSpeed Insights de Google el 2 de diciembre de 2026; la web nueva, con la misma simulación de celular.</p></div></section>'
    def dev(title, v, note=""):
        b0, b1, s0, s1 = v
        mx = b0 * 1.08
        rows = (f'<div class="brow"><span>Tu web hoy</span><div class="track"><b data-w="{b0/mx*100:.1f}"></b></div><em>{_n(b0)} s</em></div>'
                f'<div class="brow new"><span>Esta web</span><div class="track"><b data-w="{b1/mx*100:.1f}"></b></div><em>{_n(b1)} s</em></div>')
        nota = f'<p class="score"><span>Nota de Google, sobre 100</span><strong>{s0} <i aria-hidden="true">→</i><span class="sr"> pasa a </span> {s1}</strong></p>'
        extra = f'<p class="dnote">{E(note)}</p>' if note else ""
        return f'<div class="dev"><h3>{title}</h3><div class="bars">{rows}</div>{nota}{extra}</div>'
    shift = "Además, tu web actual se corre mientras carga en computadora. Esta no se mueve." if m.get("shift_desk") else ""
    return (f'<section class="facts two"><h2>{E(d["line"])}</h2><div class="devs">'
            f'{dev("En el celular", m["mob"])}{dev("En la computadora", m["desk"], shift)}</div>'
            f'<p class="src">Segundos hasta ver el contenido principal y nota de rendimiento de PageSpeed Insights de Google, la herramienta con la que Google mide la velocidad de una web. Medido el {m["date"]}, con las dos webs publicadas.</p></section>')

def proposal(s, d=None):
    d = d or PROP[s["slug"]]
    mx = 7.0
    bars = ""
    if d["before"] is not None:
        bars += f'<div class="brow"><span>Tu web hoy</span><div class="track"><b data-w="{d["before"]/mx*100:.1f}"></b></div><em>{str(d["before"]).replace(".", ",")} s</em></div>'
    else:
        bars += f'<div class="brow"><span>Tu web hoy</span><div class="track"></div><em>{E(d.get("sin_label", "no abre"))}</em></div>'
    bars += f'<div class="brow new"><span>Esta web</span><div class="track"><b data-w="{d["after"]/mx*100:.1f}"></b></div><em>{str(d["after"]).replace(".", ",")} s</em></div>'
    cta_btn = f'<a href="{wa(IVAN_WA, "Hola, vi la propuesta para " + s["name"] + " y me interesa.")}" target="_blank" rel="noopener">Quiero esta web</a>' if IVAN_WA else ""
    price = f'<span class="price">{E(PRICE)}, publicada en tu dominio.</span>' if PRICE else ""
    inc = "".join(f"<li>{E(x)}</li>" for x in ["Diseño a medida, con animaciones", "Versión pensada para el celular", {"abogados": "Buscador de temas que abre WhatsApp", "odontologia": "Buscador de tratamientos que abre WhatsApp"}.get(s.get("rubro"), "Buscador de trámites que abre WhatsApp"), "Botón de WhatsApp siempre visible", "Publicación en tu dominio, sin tocar tu correo", "Medición de clics y mapa de calor, con informe al mes"])
    return f"""<!doctype html>
<html lang="es-AR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Propuesta de web nueva para {E(s["name"])} · CAI Launch</title>
<meta name="description" content="Así se vería la nueva web de {E(s["name"])}, en computadora y en celular.">
<meta property="og:title" content="Tu web nueva, {E(s["name"])}"><meta property="og:description" content="Mirala en computadora y en celular. Se recorre sola.">
<meta name="robots" content="noindex">
<style>@font-face{{font-family:"Fraunces";src:url("../assets/fonts/fraunces.woff2") format("woff2");font-weight:100 900}}@font-face{{font-family:"Instrument Sans";src:url("../assets/fonts/instrument-sans.woff2") format("woff2");font-weight:400 700}}
:root{{--tint:{s["theme"]};--tint2:{s.get("tint2", "#7FC8A9")}}}
{PROP_CSS}</style></head>
<body>
<div class="w">
<div class="top"><b>CAI Launch</b><span>Propuesta para {E(s["name"])}</span></div>
<section class="intro"><div><h1>Así se vería tu nueva web</h1><p>Se recorre sola, en computadora y en celular. Tocala para explorarla vos.</p></div>
<div class="ctrl" role="group" aria-label="Vista">
<button type="button" class="both" data-v="both" aria-pressed="true">Las dos</button>
<button type="button" data-v="desk" aria-pressed="false">Computadora</button>
<button type="button" data-v="phone" aria-pressed="false">Celular</button>
<button type="button" id="pp" aria-pressed="false">Pausar</button>
<a href="index.html" target="_blank" rel="noopener">Abrir completa</a>
</div></section>
<section class="stage" data-view="both" aria-label="Vista previa de la web nueva">
<div class="laptop"><div class="bar"><i></i><i></i><i></i><div class="url">{E(d["host"])}</div></div><div class="screen" id="sd"><iframe title="Web nueva en computadora" data-src="index.html?tour=1" data-w="1440" data-h="900" loading="lazy"></iframe></div></div>
<div class="phone"><div class="screen" id="sp"><iframe title="Web nueva en celular" data-src="index.html?tour=1" data-w="390" data-h="844" loading="lazy"></iframe></div></div>
<div class="hint" id="hint">Se recorre sola · tocala para explorarla</div>
</section>
{facts_html(d, bars)}
<section class="inc"><h2>Qué incluye</h2><ul>{inc}</ul></section>
<section class="cta"><p>Si te gusta, respondé el WhatsApp con un sí y la dejamos publicada esta semana.{price}</p>{cta_btn}</section>
<footer>Vista previa preparada por CAI Launch con los datos de tu web actual. Textos, fotos y colores se ajustan con vos.</footer>
</div>
<script>
(function(){{
  var stage = document.querySelector('.stage'), frames = Array.prototype.slice.call(document.querySelectorAll('.screen iframe'));
  var small = function(){{ return window.innerWidth <= 900; }};
  function fit(){{
    var sd = document.getElementById('sd'), sp = document.getElementById('sp'), phone = document.querySelector('.phone');
    var pw = small() ? Math.min(window.innerWidth - 70, 360) : Math.min(320, Math.max(250, window.innerHeight * .42));
    phone.style.setProperty('--pw', pw + 'px');
    frames.forEach(function(f){{
      var box = f.parentElement, w = +f.dataset.w, h = +f.dataset.h, bw = box.clientWidth || (box === sp ? pw - 22 : 600), k = bw / w;
      f.style.width = w + 'px'; f.style.height = h + 'px'; f.style.transform = 'scale(' + k + ')';
      box.style.height = (h * k) + 'px';
    }});
  }}
  function show(v){{
    stage.dataset.view = v;
    document.querySelectorAll('[data-v]').forEach(function(b){{ b.setAttribute('aria-pressed', String(b.dataset.v === v)); }});
    frames.forEach(function(f){{
      var vis = f.offsetParent !== null;
      if (vis && !f.src) f.src = f.dataset.src;
      if (f.contentWindow) try {{ f.contentWindow.postMessage({{ tour: vis && !paused ? 'play' : 'stop' }}, '*'); }} catch(e){{}}
    }});
    fit();
  }}
  var paused = false, pp = document.getElementById('pp');
  pp.addEventListener('click', function(){{
    paused = !paused; pp.textContent = paused ? 'Seguir recorrido' : 'Pausar'; pp.setAttribute('aria-pressed', String(paused));
    frames.forEach(function(f){{ if (f.contentWindow) f.contentWindow.postMessage({{ tour: paused ? 'stop' : 'play' }}, '*'); }});
  }});
  window.addEventListener('message', function(e){{ if (e.data && e.data.tour === 'stopped') document.getElementById('hint').classList.add('off'); }});
  document.querySelectorAll('[data-v]').forEach(function(b){{ b.addEventListener('click', function(){{ show(b.dataset.v); }}); }});
  window.addEventListener('resize', fit);
  show(small() ? 'phone' : 'both');
  function again(){{ if (frames.some(function(f){{ return !f.src; }})) show(stage.dataset.view === 'phone' && !small() ? 'both' : stage.dataset.view); }}
  window.addEventListener('load', again); document.addEventListener('visibilitychange', again); setTimeout(again, 1200);
  // barras de velocidad
  var io = new IntersectionObserver(function(es){{ es.forEach(function(en){{ if (en.isIntersecting) {{ en.target.querySelectorAll('b[data-w]').forEach(function(b, i){{ setTimeout(function(){{ b.style.width = b.dataset.w + '%'; }}, i * 500); }}); io.unobserve(en.target); }} }}); }}, {{ threshold: .4 }});
  document.querySelectorAll('.bars').forEach(function(el){{ io.observe(el); }});
}})();
</script>
</body></html>
"""

O3D = {
    "romero-pierri": ("o3d-r o3d-mb", dict(kind="seal", accent="#C29B5A", dark="#14283A", handle="#6B4A2E", faceBg="#e6d6b5", faceFg="#5b4520", ring="Paurici & Romero Pierri · Belgrano ·", center="2119", sub="Registro")),
    "estudio-fyv": ("o3d-r o3d-edge", dict(kind="pen", accent="#C9A45C", dark="#16352B")),
    "sivilo": ("o3d-in", dict(kind="wax", accent="#8E241F", ring="Escribanía Sivilo · Bajo Belgrano ·", center="FS", sub="Reg. 280")),
    "corvalan-olivera": ("o3d-r o3d-hi", dict(kind="building", accent="#F5C451", dark="#14205C", faceBg="#2443B0")),
    "hdb-escribanas": ("o3d-r", dict(kind="key", accent="#C98E8A", dark="#4A2346")),
}
O3D_CSS = """
.o3d{position:absolute;pointer-events:none;z-index:1}
.o3d canvas{display:block;opacity:0}
.o3d-r{right:2vw;top:50%;width:min(36vw,520px);height:min(72vh,640px);transform:translateY(-50%)}
.o3d-hi{top:8vh;transform:none;height:min(46vh,420px);width:min(30vw,420px);right:6vw}
.o3d-in{inset:-18%}
.stamp .o3d-on ~ svg,.stamp .o3d-on ~ .core{opacity:0;transition:opacity .8s}
.o3d-edge{right:-3vw;width:min(28vw,420px)}
@media (max-width:760px){.o3d-r,.o3d-hi{top:72px;right:4px;width:132px;height:168px;transform:none}
.o3d-mb{top:auto;bottom:70px;right:8px;width:112px;height:140px}
.o3d-hi{top:66px;width:104px;height:128px}
[data-o3d-host]:has(.o3d-hi){padding-top:200px}}
@media print{.o3d{display:none}}
"""
def add_o3d(slug, page):
    if slug not in O3D: return page
    cls, cfg = O3D[slug]
    div = f"<div class=\"o3d {cls}\" aria-hidden=\"true\" data-o3d='{json.dumps(cfg, ensure_ascii=False)}'></div>"
    page = page.replace("</style>", O3D_CSS + "</style>", 1)
    if "o3d-in" in cls:
        return page.replace('<div class="stamp" aria-hidden="true">', '<div class="stamp" aria-hidden="true">' + div, 1)
    return page.replace('<header class="hero" id="top">', '<header class="hero" id="top" data-o3d-host>' + div, 1)

SITES = [(RP, rp_body), (FYV, fyv_body), (SIV, siv_body), (COR, cor_body), (HDB, hdb_body)]


OLD = {"romero-pierri": "https://www.escribaniaromeropierri.com/", "estudio-fyv": "https://www.estudiofyv.com.ar/", "sivilo": "https://escribania-sivilo.webflow.io/", "corvalan-olivera": "https://www.corvalanescribania.com/", "hdb-escribanas": "https://www.instagram.com/hdb.escribanas/"}
HOOK = {"romero-pierri": "Trazos de tinta en movimiento y una escritura que se marca paso a paso al bajar.", "estudio-fyv": "Escribana y abogada se encuentran en el título; la sucesión se recorre de costado.", "sivilo": "El Registro 280 como imagen, un sello que gira y un ascensor que sube hasta el piso 9.", "corvalan-olivera": "Palabra que rota, cartel de abierto o cerrado en vivo y un edificio que se enciende.", "hdb-escribanas": "De la reserva a la escritura: una llave recorre el camino del crédito."}
def hub():
    rows = ""
    for s, _ in SITES:
        rows += f'<li><a class="go" href="{s["slug"]}/index.html"><span class="nm">{E(s["name"])}</span><span class="hk">{E(HOOK[s["slug"]])}</span><span class="cta">Ver la web nueva</span></a><span class="lk"><a class="old" href="{s["slug"]}/propuesta.html">Propuesta</a> · <a class="old" href="{OLD[s["slug"]]}">Web actual</a></span></li>'
    page = f"""<!doctype html><html lang="es-AR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Piloto v3 · 5 escribanías de Belgrano · CAI Launch</title>
<style>@font-face{{font-family:"Fraunces";src:url("assets/fonts/fraunces.woff2") format("woff2");font-weight:100 900}}@font-face{{font-family:"Instrument Sans";src:url("assets/fonts/instrument-sans.woff2") format("woff2");font-weight:400 700}}
body{{margin:0;background:#101418;color:#EDEFF2;font-family:"Instrument Sans",system-ui,sans-serif;line-height:1.55}}
.w{{width:min(1040px,100% - 48px);margin:0 auto;padding:88px 0 96px}}
h1{{font-family:Fraunces,serif;font-weight:350;font-size:clamp(2.4rem,6vw,4.4rem);line-height:1.02;margin:0 0 18px;letter-spacing:-.02em}}
p.l{{color:#A9B2BD;max-width:60ch;margin:0 0 48px;font-size:1.08rem}}
ul{{list-style:none;margin:0;padding:0;border-top:1px solid #2A3139}}
li{{display:grid;grid-template-columns:1fr auto;align-items:center;gap:20px;border-bottom:1px solid #2A3139}}
.go{{display:grid;grid-template-columns:minmax(220px,.8fr) 1.2fr auto;gap:24px;align-items:center;padding:26px 0;text-decoration:none;color:inherit}}
.nm{{font-family:Fraunces,serif;font-size:1.5rem}}.hk{{color:#A9B2BD}}.cta{{color:#9FD3A8;white-space:nowrap}}
.go:hover .nm{{text-decoration:underline;text-underline-offset:5px}}
.old{{color:#7D8793;font-size:.92rem;white-space:nowrap}}
@media (max-width:760px){{li,.go{{grid-template-columns:1fr}}.go{{gap:6px;padding-bottom:6px}}.old{{padding-bottom:22px}}}}
small{{display:block;color:#7D8793;margin-top:40px}}</style></head>
<body><main class="w"><h1>Piloto v3: cinco escribanías de Belgrano, rediseñadas</h1>
<p class="l">Cada web tiene su propia identidad y una animación central distinta. Abrilas en la compu y bajá despacio: las secciones se fijan y se animan con el scroll. En el celular se ven como página apilada, más liviana.</p>
<ul>{rows}</ul><small>Vistas previas de rediseño preparadas por CAI Launch. No son los sitios oficiales. Diciembre de 2026.</small></main></body></html>"""
    (OUT / "index.html").write_text(page, encoding="utf-8")

def build():
    hub()
    for s, body in SITES:
        d = OUT / s["slug"]; d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(add_o3d(s["slug"], head(s) + body(s) + scripts(s["js"])), encoding="utf-8")
        (d / "propuesta.html").write_text(proposal(s), encoding="utf-8")
    print("ok", [s["slug"] for s, _ in SITES])

if __name__ == "__main__":
    build()
