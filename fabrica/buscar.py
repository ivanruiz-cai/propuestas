#!/usr/bin/env python3
"""Busca candidatos en Google Maps (API de Places) y los suma a data/cola.json.

Necesita una clave de Google con "Places API (New)" habilitada, en la variable PLACES_KEY
(si no está, prueba con PSI_KEY, que es del mismo proyecto de Google Cloud).

Uso: python fabrica/buscar.py [--rubro escribania|abogados|odontologia|todos] [--barrios "Belgrano,Palermo"] [--max 40]

- Solo suma lugares con web propia (las fichas sin web quedan en salida/maps_sin_web.json para revisar a mano).
- Solo suma direcciones en los barrios pedidos y que no estén ya en la cola.
- Después hay que correr calificar.py (el workflow "Buscar candidatos" lo hace solo).
"""
import argparse, json, os, pathlib, re, sys, unicodedata, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
API = "https://places.googleapis.com/v1/places:searchText"
CAMPOS = "places.displayName,places.formattedAddress,places.websiteUri,places.nationalPhoneNumber,places.rating,places.userRatingCount,places.googleMapsUri,places.businessStatus,nextPageToken"
CONSULTAS = {
    "escribania": ["escribanía en {b}, CABA", "escribano en {b}, Buenos Aires"],
    "abogados": ["estudio jurídico en {b}, CABA", "abogado en {b}, Buenos Aires"],
    "odontologia": ["consultorio odontológico en {b}, CABA", "dentista en {b}, Buenos Aires"],
}
BARRIOS = ["Belgrano", "Palermo", "Núñez", "Colegiales", "Villa Urquiza", "Saavedra", "Coghlan", "Recoleta"]
NO_WEB = ("facebook.com", "instagram.com", "linktr.ee", "wa.me", "whatsapp.com", "google.com", "business.site", "negocio.site", "linkedin.com")


def plain(s):
    return unicodedata.normalize("NFKD", (s or "").lower()).encode("ascii", "ignore").decode()


def slugify(nombre, usados):
    t = plain(nombre)
    t = re.sub(r"\b(escribania|escribano|escribana|estudio|juridico|abogados?|asociados|consultorio|odontologi[ac]o?|odontologia|centro|clinica|dental|dra?|de|del|la|el|y|&)\b", " ", t)
    partes = [p for p in re.findall(r"[a-z0-9]+", t) if len(p) > 1] or re.findall(r"[a-z0-9]+", plain(nombre)) or ["lead"]
    base = "".join(partes[:2])[:18]
    s, i = base, 2
    while s in usados:
        s = f"{base}{i}"; i += 1
    return s


def host(u):
    return urllib.parse.urlparse(u if "//" in u else "//" + u).netloc.lower().replace("www.", "")


def buscar(clave, texto, paginas=2):
    out, token = [], None
    for _ in range(paginas):
        body = {"textQuery": texto, "languageCode": "es", "regionCode": "AR", "pageSize": 20}
        if token:
            body["pageToken"] = token
        req = urllib.request.Request(API, data=json.dumps(body).encode(), method="POST",
                                     headers={"Content-Type": "application/json", "X-Goog-Api-Key": clave, "X-Goog-FieldMask": CAMPOS})
        with urllib.request.urlopen(req, timeout=40) as r:
            j = json.load(r)
        out += j.get("places", [])
        token = j.get("nextPageToken")
        if not token:
            break
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rubro", default="todos")
    ap.add_argument("--barrios", default=",".join(BARRIOS))
    ap.add_argument("--max", type=int, default=40)
    a = ap.parse_args()
    clave = os.environ.get("PLACES_KEY") or os.environ.get("PSI_KEY")
    if not clave:
        sys.exit("Falta PLACES_KEY (clave de Google con Places API habilitada).")
    rubros = list(CONSULTAS) if a.rubro == "todos" else [a.rubro]
    barrios = [b.strip() for b in a.barrios.split(",") if b.strip()]
    cola_p = ROOT / "data/cola.json"
    cola = json.loads(cola_p.read_text(encoding="utf-8"))
    usados = {c["slug"] for c in cola} | {p.stem for p in (ROOT / "data/leads").glob("*.json")}
    hosts = {host(c["web"]) for c in cola if c.get("web")}
    nuevos, sin_web = [], []
    for rub in rubros:
        for b in barrios:
            for q in CONSULTAS[rub]:
                if len(nuevos) >= a.max:
                    break
                try:
                    lugares = buscar(clave, q.format(b=b))
                except Exception as e:
                    sys.exit(f"Places API falló ({e}). ¿Está habilitada 'Places API (New)' para esta clave?")
                for pl in lugares:
                    nombre = (pl.get("displayName") or {}).get("text", "")
                    dire = pl.get("formattedAddress", "")
                    if pl.get("businessStatus") not in (None, "OPERATIONAL"):
                        continue
                    if plain(b) not in plain(dire) and not re.search(r"C?1(4[12][4-9]|43[01])", dire):
                        continue  # Maps a veces devuelve lugares de otros barrios
                    web = pl.get("websiteUri", "")
                    if not web or any(x in web for x in NO_WEB):
                        sin_web.append(dict(nombre=nombre, rubro=rub, barrio=b, direccion=dire, telefono=pl.get("nationalPhoneNumber", ""),
                                            maps=pl.get("googleMapsUri", ""), nota=pl.get("rating"), resenas=pl.get("userRatingCount")))
                        continue
                    h = host(web)
                    if h in hosts:
                        continue
                    s = slugify(nombre, usados)
                    usados.add(s); hosts.add(h)
                    nuevos.append(dict(slug=s, nombre=nombre, barrio=b, web=web, rubro=rub, fuente="maps",
                                       direccion=dire, google=dict(nota=pl.get("rating"), resenas=pl.get("userRatingCount"))))
                    if len(nuevos) >= a.max:
                        break
    cola += nuevos
    cola_p.write_text(json.dumps(cola, ensure_ascii=False, indent=1), encoding="utf-8")
    (ROOT / "salida").mkdir(exist_ok=True)
    vistos, unicos = set(), []
    for x in sin_web:
        if x["maps"] not in vistos:
            vistos.add(x["maps"]); unicos.append(x)
    (ROOT / "salida/maps_sin_web.json").write_text(json.dumps(unicos, ensure_ascii=False, indent=1), encoding="utf-8")
    for n in nuevos:
        print(f"+ {n['slug']:18} {n['rubro']:11} {n['barrio']:13} {n['web']}")
    print(f"{len(nuevos)} candidatos nuevos en la cola · {len(unicos)} fichas sin web en salida/maps_sin_web.json")


if __name__ == "__main__":
    main()
