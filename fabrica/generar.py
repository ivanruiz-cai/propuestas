#!/usr/bin/env python3
"""Arma todas las webs y propuestas del repositorio.

- Las 5 webs a medida salen de build.py.
- Cada content/<slug>.json sale con una de las 5 familias (familias.py).
- Las propuestas usan las mediciones de data/leads (web vieja) y data/metrics.json (web nueva).
"""
import json, pathlib, datetime
import build as B
import familias as F

ROOT = B.OUT
MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()


def load(p, default=None):
    try:
        return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def fecha_larga(iso):
    d = datetime.date.fromisoformat(iso[:10])
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def seg(x):
    return "menos de uno" if x < 1 else f"{B._n(round(x, 1))}"


def prop_data(slug, host, base=None):
    """Datos para la propuesta. Devuelve None si no hay mediciones suficientes."""
    lead = load(ROOT / "data/leads" / f"{slug}.json", {})
    met = load(ROOT / "data/metrics.json", {}).get(slug)
    a = (lead.get("antes") or {})
    d = dict(base or {})
    d.setdefault("host", host)
    am, ad = a.get("mob"), a.get("desk")
    if lead.get("sin_web"):
        if not (met and met.get("mob")):
            return None
        return dict(host="tu-dominio.com.ar", before=None, after=met["mob"]["s"], sin_label="no existe",
                    line=f"Hoy {lead['nombre']} no tiene web: quien la busca en Google solo encuentra la ficha de Maps. Esta carga en {seg(met['mob']['s'])} segundos.")
    if not am:
        if base and met and met.get("mob"):
            d["after"] = met["mob"]["s"]
            d["line"] = f"Hoy {host} no abre: quien busca la escribanía solo encuentra sus redes. Esta carga en {seg(met['mob']['s'])} segundos."
        return d if base else None
    if not met or not met.get("mob"):
        d.update(before=am["s"], after=None, line=f"En un celular, tu web tarda {B._n(round(am['s'], 1))} segundos en mostrar su contenido.")
        return d
    nm, nd = met["mob"], met.get("desk")
    d["before"], d["after"] = am["s"], nm["s"]
    line = f"En un celular, tu web tarda {B._n(round(am['s'], 1))} segundos en mostrar su contenido. Esta tarda {seg(nm['s'])}."
    if ad and nd and am.get("nota") is not None and nm.get("nota") is not None:
        line += f" En computadora, {B._n(round(ad['s'], 1))} contra {B._n(round(nd['s'], 1))}."
        d["m"] = dict(date=fecha_larga(met["fecha"]), mob=(round(am["s"], 1), round(nm["s"], 1), int(am["nota"]), int(nm["nota"])),
                      desk=(round(ad["s"], 1), round(nd["s"], 1), int(ad["nota"]), int(nd.get("nota") or 0)),
                      shift_desk=(ad.get("cls") or 0) > 0.1)
    d["line"] = line
    return d


def proposal_page(s, d):
    if d.get("after") is None:
        d = dict(d, after=0.0001)
        html = B.proposal(s, d)
        return html.replace('<em>0,0001 s</em>', '<em>midiendo</em>')
    return B.proposal(s, d)


def main():
    made = []
    # 1. a medida
    for s, body in B.SITES:
        d = ROOT / s["slug"]; d.mkdir(exist_ok=True)
        (d / "index.html").write_text(B.add_o3d(s["slug"], B.head(s) + body(s) + B.scripts(s["js"])), encoding="utf-8")
        pd = prop_data(s["slug"], B.PROP[s["slug"]]["host"], B.PROP[s["slug"]]) or B.PROP[s["slug"]]
        (d / "propuesta.html").write_text(proposal_page(s, pd), encoding="utf-8")
        made.append((s["slug"], s["name"], s.get("barrio", "Belgrano")))
    # 2. familias
    files = sorted((ROOT / "content").glob("*.json"))
    for i, f in enumerate(files):
        c = json.loads(f.read_text(encoding="utf-8"))
        theme, cc, html = F.page(c, i)
        if not c.get("theme"):  # fija la familia para que no cambie cuando entren leads nuevos
            c["theme"] = theme
            f.write_text(json.dumps(c, ensure_ascii=False, indent=1), encoding="utf-8")
        d = ROOT / c["slug"]; d.mkdir(exist_ok=True)
        (d / "index.html").write_text(html, encoding="utf-8")
        lead = load(ROOT / "data/leads" / f"{c['slug']}.json", {})
        pd = prop_data(c["slug"], lead.get("host") or c.get("old_host") or "tu-dominio.com.ar")
        if pd:
            (d / "propuesta.html").write_text(proposal_page(cc, pd), encoding="utf-8")
        made.append((c["slug"], c["name"], c.get("barrio", "")))
    hub(made)
    print("ok", len(made), "webs")


def hub(made):
    E = B.E
    rows = "".join(f'<li><a class="go" href="{s}/index.html"><span class="nm">{E(n)}</span><span class="hk">{E(b)}</span><span class="cta">Ver la web nueva</span></a><span class="lk"><a class="old" href="{s}/propuesta.html">Propuesta</a></span></li>' for s, n, b in made)
    page = f"""<!doctype html><html lang="es-AR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex"><title>Webs nuevas para escribanías · CAI Launch</title>
<style>@font-face{{font-family:"Fraunces";src:url("assets/fonts/fraunces.woff2") format("woff2");font-weight:100 900}}@font-face{{font-family:"Instrument Sans";src:url("assets/fonts/instrument-sans.woff2") format("woff2");font-weight:400 700}}
body{{margin:0;background:#101418;color:#EDEFF2;font-family:"Instrument Sans",system-ui,sans-serif;line-height:1.55}}
.w{{width:min(1040px,100% - 48px);margin:0 auto;padding:88px 0 96px}}
h1{{font-family:Fraunces,serif;font-weight:350;font-size:clamp(2.4rem,6vw,4.4rem);line-height:1.02;margin:0 0 18px;letter-spacing:-.02em}}
p.l{{color:#A9B2BD;max-width:60ch;margin:0 0 48px;font-size:1.08rem}}
ul{{list-style:none;margin:0;padding:0;border-top:1px solid #2A3139}}
li{{display:grid;grid-template-columns:1fr auto;align-items:center;gap:20px;border-bottom:1px solid #2A3139}}
.go{{display:grid;grid-template-columns:minmax(220px,1fr) 160px auto;gap:24px;align-items:center;padding:22px 0;text-decoration:none;color:inherit}}
.nm{{font-family:Fraunces,serif;font-size:1.4rem}}.hk{{color:#A9B2BD}}.cta{{color:#9FD3A8;white-space:nowrap}}
.go:hover .nm{{text-decoration:underline;text-underline-offset:5px}}.old{{color:#7D8793;font-size:.92rem;white-space:nowrap}}
@media (max-width:760px){{li,.go{{grid-template-columns:1fr}}.go{{gap:4px;padding-bottom:6px}}.old{{padding-bottom:20px}}}}
small{{display:block;color:#7D8793;margin-top:40px}}</style></head>
<body><main class="w"><h1>Webs nuevas para escribanías</h1>
<p class="l">{len(made)} vistas previas de rediseño. Cada una tiene su propuesta con la comparación de velocidad.</p>
<ul>{rows}</ul><small>Vistas previas de rediseño preparadas por CAI Launch. No son los sitios oficiales.</small></main></body></html>"""
    (ROOT / "index.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()
