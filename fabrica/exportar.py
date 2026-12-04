#!/usr/bin/env python3
"""Arma salida/leads.json para el dashboard: un registro por lead calificado,
con web vieja, web nueva, mediciones, mensaje y link directo de WhatsApp."""
import json, pathlib, urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = "https://ivanruiz-cai.github.io/propuestas/"
TPL = (ROOT / "fabrica/mensaje.txt").read_text(encoding="utf-8").strip()
TPL_SINWEB = (ROOT / "fabrica/mensaje_sin_web.txt").read_text(encoding="utf-8").strip()
TPL_CAIDA = (ROOT / "fabrica/mensaje_web_caida.txt").read_text(encoding="utf-8").strip()


def n(x):
    return f"{x:g}".replace(".", ",")


def main():
    met = json.loads((ROOT / "data/metrics.json").read_text(encoding="utf-8"))
    out = []
    for f in sorted((ROOT / "data/leads").glob("*.json")):
        L = json.loads(f.read_text(encoding="utf-8"))
        if L.get("estado") != "califica":
            continue
        s = L["slug"]
        hecha = (ROOT / s / "index.html").exists()
        m = met.get(s) or {}
        a = L.get("antes") or {}
        am, ad = a.get("mob") or {}, a.get("desk") or {}
        nm, nd = m.get("mob") or {}, m.get("desk") or {}
        prop = BASE + s + "/propuesta.html" if hecha else ""
        msg = link = ""
        if hecha and nm and am.get("s") and L.get("whatsapp"):
            msg = TPL.format(nombre=L["nombre"], segundos=n(round(am["s"], 1)), propuesta=prop)
        elif hecha and nm and L.get("sin_web") and L.get("whatsapp"):
            msg = TPL_SINWEB.format(nombre=L["nombre"], propuesta=prop)
        elif hecha and nm and not am and L.get("whatsapp"):
            msg = TPL_CAIDA.format(nombre=L["nombre"], propuesta=prop)
        if msg:
            link = f"https://wa.me/{L['whatsapp']}?text=" + urllib.parse.quote(msg)
        content = ROOT / "content" / f"{s}.json"
        al = [a for a in (L.get("alertas") or []) if not (content.exists() and a.startswith("Revisar zona"))]
        lote = json.loads(content.read_text(encoding="utf-8")).get("lote", "") if content.exists() else ("2026-12-02" if L.get("a_medida") else "")
        out.append(dict(
            slug=s, nombre=L["nombre"], rubro={"abogados": "Abogados", "odontologia": "Odontología"}.get(L.get("rubro"), "Escribanía"), barrio=L.get("barrio", ""), web_vieja=L.get("web", ""), whatsapp=L.get("whatsapp", ""),
            cel_antes_s=am.get("s"), cel_antes_nota=am.get("nota"), compu_antes_s=ad.get("s"), compu_antes_nota=ad.get("nota"),
            web_nueva=BASE + s + "/" if hecha else "", propuesta=prop,
            cel_despues_s=nm.get("s"), compu_despues_s=nd.get("s"),
            estado_web=("Publicada" if msg else "Midiendo" if hecha else "Por hacer"),
            nota_web=" · ".join([L.get("motivo", "")] + al), alertas=al, mensaje=msg, link_whatsapp=link, lote=lote))
    (ROOT / "salida").mkdir(exist_ok=True)
    (ROOT / "salida/leads.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    listos = sum(1 for x in out if x["mensaje"])
    print(f"{len(out)} leads, {listos} listos para enviar")


if __name__ == "__main__":
    main()
