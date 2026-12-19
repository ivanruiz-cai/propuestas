"""Puntaje para ordenar a quién escribirle primero (0 a ~110).

- Qué tan mal anda su web hoy (hasta 50): segundos en celular y nota de Google. Sin web: 34. Web caída: 30.
- Rubro (hasta 20): odontología 20, escribanía 14, abogados 12.
- WhatsApp confiable (20, o 6 si tiene alertas).
- Señales de que cuida su imagen (hasta 13): Instagram, reseñas en Google, web a medida.
- Zona núcleo (Belgrano, Palermo, Núñez): 4.
"""
RUBRO = {"odontologia": 20, "escribania": 14, "abogados": 12}
ZONA = ("Belgrano", "Palermo", "Núñez", "Belgrano/Nunez", "Belgrano R")


def puntaje(L, content=None):
    c = content or {}
    m = ((L.get("antes") or {}).get("mob")) or {}
    s, nota = m.get("s"), m.get("nota")
    if s:
        dolor = min(40, s * 2.2) + (max(0, 80 - nota) / 2 if nota is not None else 0)
    elif L.get("sin_web"):
        dolor = 34
    else:
        dolor = 30
    dolor = min(dolor, 50)
    al = L.get("alertas") or []
    senales = (5 if c.get("instagram") else 0) + (6 if ((L.get("google") or {}).get("resenas") or 0) >= 40 else 0) \
        + (2 if len(c.get("groups") or []) >= 4 else 0) + (6 if L.get("a_medida") else 0)
    return round(dolor + RUBRO.get(L.get("rubro", "escribania"), 12) + (6 if al else 20) + senales + (4 if L.get("barrio") in ZONA else 0))
