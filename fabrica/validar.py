#!/usr/bin/env python3
"""Revisa content/*.json: campos, largos y que los datos sensibles figuren en la web vieja."""
import json, pathlib, re, sys, unicodedata

ROOT = pathlib.Path(__file__).resolve().parent.parent


def plain(s):
    return unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode()


PROHIBIDAS = ["garantizado", "garantizada", "garantizamos", "el mejor", "la mejor", "los mejores", "las mejores", "lideres", "100%",
              "ganamos", "exito asegurado", "sin dolor", "resultados garantizados", "numero uno", "n.? ?1"]
BARRIOS = {"Belgrano", "Belgrano R", "Belgrano C", "Bajo Belgrano", "Palermo", "Palermo Chico", "Las Cañitas", "Núñez", "Colegiales",
           "Villa Urquiza", "Saavedra", "Coghlan", "Recoleta", "Barrio Norte", "Villa Crespo", "Villa Ortúzar", "Chacarita"}


def check(f):
    err = []
    c = json.loads(f.read_text(encoding="utf-8"))
    s = c.get("slug")
    if s != f.stem: err.append("slug distinto del nombre del archivo")
    lead = ROOT / "data/leads" / f"{s}.json"
    L = json.loads(lead.read_text(encoding="utf-8")) if lead.exists() else {}
    rawf = ROOT / "data/raw" / f"{s}.txt"
    raw = rawf.read_text(encoding="utf-8") if rawf.exists() else ""
    rp, rd = plain(raw), re.sub(r"\D", "", raw)
    for k in ("name", "brand", "desc", "h1", "lead", "wa", "facts", "groups", "chips", "tram_h2", "tram_lead", "process"):
        if not c.get(k): err.append(f"falta {k}")
    if err: return err
    if L and c["wa"] != L.get("whatsapp"): err.append("wa no coincide con data/leads")
    if len(c["h1"]) != 2 or any(len(x) > 20 for x in c["h1"]): err.append("h1: dos líneas de hasta 20 caracteres")
    if len(c["lead"]) > 190: err.append("lead muy largo")
    if len(c["brand"]) > 30: err.append("brand muy largo")
    if len(c["facts"]) != 4: err.append("facts: tienen que ser 4")
    if not 3 <= len(c["groups"]) <= 4: err.append("groups: 3 o 4")
    if len(c["process"].get("steps", [])) != 4: err.append("process: 4 pasos")
    if c.get("theme") and c["theme"] not in ("tinta", "bosque", "lacre", "cobalto", "ciruela"): err.append("theme desconocido")
    if raw:
        if c.get("registro") and c["registro"] not in rd: err.append(f"registro {c['registro']} no figura en su web")
        if c.get("email") and c["email"].lower() not in raw.lower(): err.append(f"correo {c['email']} no figura en su web")
        num = re.findall(r"\d{2,5}", c.get("street", ""))
        if num and num[0] not in raw: err.append(f"altura de la calle {num[0]} no figura en su web")
        for p in c.get("phones", []):
            if re.sub(r"\D", "", p)[-8:] not in rd: err.append(f"teléfono {p} no figura en su web")
        for w in re.findall(r"(\d+)\s*años", " ".join([c["lead"], c["desc"]] + [b for a, b in c["facts"]])):
            if w + " años" not in rp and w + " anos" not in rp: err.append(f"'{w} años' no figura en su web")
    else:
        err.append("no hay texto de su web (data/raw)")
    rub = c.get("rubro") or "escribania"
    if L and (L.get("rubro") or "escribania") != rub: err.append(f"rubro {rub} distinto del lead ({L.get('rubro') or 'escribania'})")
    texto = plain(" ".join(str(x) for x in [c.get("desc"), c.get("lead"), c.get("h1"), c.get("tram_h2"), c.get("tram_lead"), c.get("process"), c.get("facts"), c.get("contact_h2"), c.get("kicker_hero")]))
    for w in PROHIBIDAS:
        if re.search(r"(?<![a-z])" + w + r"(?![a-z])", texto): err.append(f"promesa o superlativo prohibido: '{w}'")
    if rub != "escribania" and re.search(r"escriban|escritura numero", texto): err.append("menciona escribanía en una web de otro rubro")
    if c.get("barrio") and c["barrio"] not in BARRIOS: err.append(f"barrio {c['barrio']} fuera de la zona (si es correcto, sumalo a BARRIOS en validar.py)")
    return err


def avisos(f, todos):
    """Cosas que no frenan la publicación pero conviene mirar."""
    c = json.loads(f.read_text(encoding="utf-8"))
    out = []
    h1 = plain(" ".join(c.get("h1", [])))
    for g in todos:
        if g.stem != f.stem and plain(" ".join(json.loads(g.read_text(encoding="utf-8")).get("h1", []))) == h1:
            out.append(f"h1 repetido con {g.stem}")
    if (c.get("rubro") or "escribania") != "escribania" and not c.get("kicker_hero"): out.append("conviene poner kicker_hero")
    if not c.get("street"): out.append("sin dirección: la web muestra solo el barrio")
    for p in c.get("phones", []):
        if re.sub(r"\D", "", p).startswith(("15", "11")) and len(re.sub(r"\D", "", p)) >= 10: out.append(f"{p} parece un celular: va en wa o en el texto, no en phones")
    return out


def main():
    files = [pathlib.Path(a) for a in sys.argv[1:] if not a.startswith("-")] or sorted((ROOT / "content").glob("*.json"))
    bad = 0
    todos = sorted((ROOT / "content").glob("*.json"))
    for f in files:
        e = check(f)
        if e:
            bad += 1
            print(f.name, "→", "; ".join(e))
        a = avisos(f, todos)
        if a and "-q" not in sys.argv:
            print(f.name, "(aviso)", "; ".join(a))
    print(f"{len(files)} revisados, {bad} con errores")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
