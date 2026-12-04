#!/usr/bin/env python3
"""Ubica un lead por el texto de su web: barrio de la zona, fuera de zona o a revisar.

- Barrio de la zona: lo nombra su web (no como calle: "Av. Belgrano 687" no cuenta).
- Fuera de zona: su dirección está en otra ciudad o provincia, o en una calle del centro
  con altura de centro ("Viamonte 1479", "Perú 345", "Av. de Mayo 1370").
- A revisar: no dice el barrio, o nombra la zona y también otro lugar (dos sedes).

Uso: python fabrica/zona.py [slug ...]   → muestra qué detecta en data/raw/<slug>.txt
"""
import pathlib, re, sys, unicodedata
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parent.parent

ZONA = {
    "Belgrano": ["belgrano r", "belgrano c", "bajo belgrano", "belgrano"],
    "Palermo": ["palermo chico", "palermo soho", "palermo hollywood", "las canitas", "palermo"],
    "Núñez": ["nunez"],
    "Colegiales": ["colegiales"],
    "Villa Urquiza": ["villa urquiza"],
    "Saavedra": ["saavedra"],
    "Coghlan": ["coghlan"],
    "Recoleta": ["recoleta", "barrio norte"],
}
# Otras ciudades y provincias (sin palabras ambiguas como "retiro", "once" o "flores")
CIUDADES = ["la plata", "rosario", "comodoro rivadavia", "chubut", "san luis", "neuquen", "mar del plata",
            "bahia blanca", "quilmes", "lomas de zamora", "lanus", "moron", "san isidro", "vicente lopez", "olivos",
            "munro", "san justo", "la matanza", "ramos mejia", "banfield", "adrogue", "temperley", "berazategui",
            "provincia de cordoba", "cordoba capital", "cordoba, argentina", "provincia de santa fe", "santa fe, argentina",
            "provincia de mendoza", "mendoza, argentina", "salta, argentina", "tucuman, argentina", "patagonia"]
# Calles del centro: (calle, altura máxima que sigue siendo centro)
CENTRO = [("viamonte", 2000), ("parana", 1000), ("uruguay", 1000), ("talcahuano", 1000), ("tucuman", 2000),
          ("lavalle", 2000), ("peru", 1500), ("florida", 1100), ("maipu", 1000), ("esmeralda", 1000),
          ("suipacha", 1500), ("hipolito yrigoyen", 2000), ("av. de mayo", 1500), ("avenida de mayo", 1500),
          ("de mayo", 1500), ("peron", 2500), ("sarmiento", 2000), ("bartolome mitre", 2000), ("reconquista", 1100),
          ("25 de mayo", 800), ("corrientes", 2400), ("cordoba", 2000), ("libertad", 1300), ("cerrito", 1500),
          ("carlos pellegrini", 1300), ("montevideo", 1000), ("rodriguez pena", 1000), ("chacabuco", 1500),
          ("piedras", 1500), ("bernardo de irigoyen", 1500), ("lima", 1500), ("belgrano", 1800), ("alsina", 1500),
          ("moreno", 1500), ("rivadavia", 2000), ("diagonal norte", 2000), ("san martin", 1200), ("leandro n. alem", 1500),
          ("madero", 1500)]


# Códigos postales de CABA (C1 + 3 dígitos) que caen en la zona
CP_ZONA = {"414", "425", "426", "427", "428", "429", "430", "431", "113", "115", "116", "117", "118", "119", "121", "123", "124", "125", "126", "127", "128", "129"}


def plain(s):
    return unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode()


def _cuerpo(raw):
    return "\n".join(l for l in plain(raw).splitlines() if not l.startswith(("web:", "whatsapp:", "correos:", "instagram:", "telefonos:")))


def barrios(t):
    c = Counter()
    for nombre, vars_ in ZONA.items():
        for v in vars_:
            for m in re.finditer(r"(?<![a-z])" + re.escape(v) + r"(?![a-z])", t):
                antes, despues = t[max(0, m.start() - 22):m.start()], t[m.end():m.end() + 8]
                if re.search(r"(av\.?|avda\.?|avenida|calle|gral\.?|general|manuel|rotary club|universidad de|colegio|club)\s*$", antes):
                    continue  # "Av. Belgrano", "General Belgrano", "Rotary Club Belgrano"
                if re.match(r"\s*(n[°ºo.]*\s*)?\d", despues):
                    continue  # "Belgrano 1460": calle
                c[nombre] += 1
            t = re.sub(r"(?<![a-z])" + re.escape(v) + r"(?![a-z])", " ", t)  # que "belgrano r" no cuente dos veces
    return c


def fuera(t):
    for ciudad in CIUDADES:
        if re.search(r"(?<![a-z])" + re.escape(ciudad) + r"(?![a-z])", t):
            # solo cuenta si aparece cerca de una dirección (calle con altura o "dirección")
            for m in re.finditer(re.escape(ciudad), t):
                ctx = t[max(0, m.start() - 90):m.end() + 40]
                if re.search(r"direcci|domicilio|oficina|sede|estamos|atendemos|ubicad|piso|\d\s?[°º]|\bc\.?p\.?\b|consultorio|local\b", ctx):
                    return ciudad.split(",")[0]
    for calle, tope in CENTRO:
        for m in re.finditer(r"(?<![a-z])" + re.escape(calle) + r"\s+(?:n[°ºo.]*\s*)?(\d{2,4})\b", t):
            antes = t[max(0, m.start() - 12):m.start()]
            if calle in ("belgrano", "cordoba", "corrientes", "san martin", "de mayo") and not re.search(r"(av\.?|avda\.?|avenida)\s*$", antes):
                if calle != "de mayo":
                    continue  # solo la avenida (calle Belgrano o Córdoba hay en todos lados)
            if int(m.group(1)) <= tope:
                return f"{calle} {m.group(1)} (centro)"
    return None


def veredicto(raw):
    """("ok", barrio) | ("fuera", lugar) | ("revisar", motivo)"""
    t = _cuerpo(raw)
    b = barrios(t)
    f = fuera(t)
    top = b.most_common(1)[0][0] if b else None
    if not top:
        m = re.search(r"\bc\s?1(\d{3})[a-z]{0,3}\b", t)
        if m and m.group(1) in CP_ZONA:
            top = f"zona (CP C1{m.group(1)})"
    if top and not f:
        return "ok", top
    if top and f:
        return "revisar", f"su web nombra {top} y también {f}"
    if f:
        return "fuera", f
    return "revisar", "su web no dice el barrio"


if __name__ == "__main__":
    slugs = sys.argv[1:] or sorted(p.stem for p in (ROOT / "data/raw").glob("*.txt"))
    for s in slugs:
        f = ROOT / "data/raw" / f"{s}.txt"
        if f.exists():
            v, x = veredicto(f.read_text(encoding="utf-8"))
            print(f"{s:20} {v:8} {x}")
