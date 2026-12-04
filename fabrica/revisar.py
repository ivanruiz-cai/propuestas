#!/usr/bin/env python3
"""Revisión visual de las webs generadas, antes de subirlas.

Abre cada web en compu (1280 px) y celular (390 px) con Playwright y revisa:
- errores de JavaScript en la consola,
- que no haya scroll horizontal en celular,
- que el título (h1) no ocupe más de 4 renglones en celular,
- que el objeto 3D del inicio cargue.
Guarda capturas en salida/revision/ y una hoja de contactos salida/revision/index.html.

Uso: python fabrica/revisar.py [slug ...]   (sin slugs: las webs del lote más reciente)
Sale con código 1 si alguna web tiene problemas.
"""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "salida/revision"


def slugs_por_defecto():
    cs = [json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "content").glob("*.json")]
    if not cs:
        return []
    ult = max(c.get("lote", "") for c in cs)
    return sorted(c["slug"] for c in cs if c.get("lote", "") == ult)


def main():
    from playwright.sync_api import sync_playwright
    slugs = [a for a in sys.argv[1:] if not a.startswith("-")] or slugs_por_defecto()
    OUT.mkdir(parents=True, exist_ok=True)
    filas, malos = [], 0
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--allow-file-access-from-files"])
        for s in slugs:
            page_path = ROOT / s / "index.html"
            if not page_path.exists():
                print(s, "→ no está generada (corré generar.py)")
                malos += 1
                continue
            probs = []
            for w, h, tag in ((1280, 800, "compu"), (390, 844, "celu")):
                pg = b.new_page(viewport={"width": w, "height": h})
                errs = []
                pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
                pg.on("console", lambda m: errs.append(m.text[:160]) if m.type == "error" else None)
                pg.goto(page_path.as_uri())
                pg.wait_for_timeout(1200)
                pg.mouse.move(w // 2, h // 2)
                pg.mouse.move(w // 2 + 30, h // 2 + 20)
                pg.wait_for_timeout(3500)
                info = pg.evaluate("""() => {
                  const h1 = document.querySelector('h1');
                  let lines = 0;
                  if (h1) { const lh = parseFloat(getComputedStyle(h1).lineHeight) || 1; lines = Math.round(h1.getBoundingClientRect().height / lh); }
                  return { over: document.documentElement.scrollWidth - window.innerWidth, lines,
                           o3d: !!document.querySelector('.o3d-on canvas') || !document.querySelector('[data-o3d]') };
                }""")
                pg.screenshot(path=str(OUT / f"{s}-{tag}.png"))
                pg.close()
                if errs: probs.append(f"{tag}: error de JS ({errs[0]})")
                if tag == "celu" and info["over"] > 2: probs.append(f"celu: scroll horizontal de {info['over']} px")
                if tag == "celu" and info["lines"] > 4: probs.append(f"celu: el h1 ocupa {info['lines']} renglones")
                if not info["o3d"]: probs.append(f"{tag}: no cargó el 3D")
            print(s, "→", "; ".join(probs) if probs else "ok")
            malos += bool(probs)
            filas.append((s, probs))
        b.close()
    cards = "".join(f'<figure><figcaption><b>{s}</b> {"⚠ " + "; ".join(pr) if pr else "ok"}</figcaption>'
                    f'<div class="r"><img src="{s}-compu.png" loading="lazy"><img class="m" src="{s}-celu.png" loading="lazy"></div></figure>' for s, pr in filas)
    (OUT / "index.html").write_text(f"""<!doctype html><meta charset="utf-8"><title>Revisión visual</title>
<style>body{{font:15px system-ui;margin:24px;background:#f4f4f2}}figure{{margin:0 0 32px}}figcaption{{margin-bottom:8px}}
.r{{display:flex;gap:12px;align-items:flex-start}}img{{width:640px;border:1px solid #ddd}}img.m{{width:195px}}</style>
<h1>Revisión visual · {len(filas)} webs</h1>{cards}""", encoding="utf-8")
    print(f"{len(filas)} revisadas, {malos} con problemas · capturas en salida/revision/")
    sys.exit(1 if malos else 0)


if __name__ == "__main__":
    main()
