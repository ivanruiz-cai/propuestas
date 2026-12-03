#!/usr/bin/env python3
"""Revisa content/*.json: campos, largos y que los datos sensibles figuren en la web vieja."""
import json, pathlib, re, sys, unicodedata

ROOT = pathlib.Path(__file__).resolve().parent.parent


def plain(s):
    return unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode()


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
    for k in ("name", "brand", "desc", "h1", "lead", "street", "wa", "facts", "groups", "chips", "tram_h2", "tram_lead", "process"):
        if not c.get(k): err.append(f"falta {k}")
    if err: return err
    if L and c["wa"] != L.get("whatsapp"): err.append("wa no coincide con data/leads")
    if len(c["h1"]) != 2 or any(len(x) > 26 for x in c["h1"]): err.append("h1: dos líneas de hasta 24 caracteres")
    if len(c["lead"]) > 190: err.append("lead muy largo")
    if len(c["brand"]) > 30: err.append("brand muy largo")
    if len(c["facts"]) != 4: err.append("facts: tienen que ser 4")
    if not 3 <= len(c["groups"]) <= 4: err.append("groups: 3 o 4")
    if len(c["process"].get("steps", [])) != 4: err.append("process: 4 pasos")
    if c.get("theme") and c["theme"] not in ("tinta", "bosque", "lacre", "cobalto", "ciruela"): err.append("theme desconocido")
    if raw:
        if c.get("registro") and c["registro"] not in rd: err.append(f"registro {c['registro']} no figura en su web")
        if c.get("email") and c["email"].lower() not in raw.lower(): err.append(f"correo {c['email']} no figura en su web")
        num = re.findall(r"\d{2,5}", c["street"])
        if num and num[0] not in raw: err.append(f"altura de la calle {num[0]} no figura en su web")
        for p in c.get("phones", []):
            if re.sub(r"\D", "", p)[-8:] not in rd: err.append(f"teléfono {p} no figura en su web")
        for w in re.findall(r"(\d+)\s*años", " ".join([c["lead"], c["desc"]] + [b for a, b in c["facts"]])):
            if w + " años" not in rp and w + " anos" not in rp: err.append(f"'{w} años' no figura en su web")
    else:
        err.append("no hay texto de su web (data/raw)")
    return err


def main():
    files = [pathlib.Path(a) for a in sys.argv[1:]] or sorted((ROOT / "content").glob("*.json"))
    bad = 0
    for f in files:
        e = check(f)
        if e:
            bad += 1
            print(f.name, "→", "; ".join(e))
    print(f"{len(files)} revisados, {bad} con errores")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
