#!/usr/bin/env python3
"""Alertas de un lead para revisar antes de mandar el mensaje (se muestran en el dashboard).

Uso: python fabrica/alertas.py   → recalcula "alertas" en todos los data/leads/*.json
"""
import json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent


def wa(num):
    """Alertas sobre el número de WhatsApp (formato internacional sin +)."""
    n = re.sub(r"\D", "", num or "")
    if not n:
        return ["Sin WhatsApp"]
    out = []
    if not n.startswith("549"):
        out.append("WhatsApp cargado como línea fija (sin el 9): puede que no abra el chat")
    elif not n.startswith("54911"):
        cod = n[3:6] if n[3] in "23" else n[3:5]
        out.append(f"WhatsApp de otra zona (código {cod}): confirmá que es el suyo")
    if re.search(r"0000$|1234567|(\d)\1{6}", n):
        out.append("WhatsApp con pinta de número de relleno: probalo antes de mandar")
    return out


def de_lead(L):
    out = []
    if L.get("estado") in ("califica", "pendiente"):
        out += [a for a in wa(L.get("whatsapp")) if a != "Sin WhatsApp"]
    z = L.get("zona") or {}
    if z.get("veredicto") == "revisar" and L.get("estado") == "califica":
        out.append("Revisar zona: " + z.get("detalle", ""))
    return out


def main():
    import zona
    n = 0
    for f in sorted((ROOT / "data/leads").glob("*.json")):
        L = json.loads(f.read_text(encoding="utf-8"))
        raw = ROOT / "data/raw" / f"{f.stem}.txt"
        if raw.exists() and "zona" not in L:
            v, det = zona.veredicto(raw.read_text(encoding="utf-8"))
            L["zona"] = dict(veredicto=v, detalle=det)
            # si ya tiene web hecha, el barrio lo confirmó quien escribió el contenido
            if (ROOT / "content" / f"{f.stem}.json").exists() and v == "revisar":
                L["zona"]["veredicto"] = "ok"
        nuevo = de_lead(L)
        if nuevo != L.get("alertas"):
            L["alertas"] = nuevo
            n += 1
        f.write_text(json.dumps(L, ensure_ascii=False, indent=1), encoding="utf-8")
    print(n, "leads con alertas actualizadas")


if __name__ == "__main__":
    main()
