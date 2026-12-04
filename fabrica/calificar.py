#!/usr/bin/env python3
"""Revisa la cola: baja cada web vieja, busca WhatsApp, guarda el texto y la mide.

Califica si tiene WhatsApp y la web es lenta en celular (nota < 80 o más de 4 s).
Uso: python fabrica/calificar.py [máximo]
"""
import json, pathlib, re, sys, datetime, html as H
import urllib.request, urllib.parse
from html.parser import HTMLParser
from concurrent.futures import ThreadPoolExecutor
import psi, zona, alertas

ROOT = pathlib.Path(__file__).resolve().parent.parent
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
KEYS = ("contact", "servicio", "tramite", "trámite", "nosotros", "estudio", "quienes", "quiénes", "escriban", "equipo", "faq", "preguntas", "tratamiento", "especialidad", "area", "área", "practica", "práctica", "profesional", "staff", "abogad", "odontolog", "turno")


class Text(HTMLParser):
    def __init__(self):
        super().__init__(); self.out = []; self.skip = 0; self.links = []; self.title = ""; self._t = False
    def handle_starttag(self, tag, a):
        a = dict(a)
        if tag in ("script", "style", "noscript", "svg"): self.skip += 1
        if tag == "title": self._t = True
        if tag == "a" and a.get("href"): self.links.append(a["href"])
        if tag == "meta" and a.get("name", "").lower() == "description": self.out.append("[descripción] " + (a.get("content") or ""))
        if tag in ("p", "div", "li", "br", "h1", "h2", "h3", "h4", "tr", "section"): self.out.append("\n")
        if tag in ("h1", "h2", "h3"): self.out.append("## ")
    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg"): self.skip = max(0, self.skip - 1)
        if tag == "title": self._t = False
    def handle_data(self, d):
        if self._t: self.title += d
        elif not self.skip: self.out.append(d)


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "es-AR,es;q=0.9"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.geturl(), r.read(2_000_000).decode(r.headers.get_content_charset() or "utf-8", "replace")


def wa_nums(s):
    s = urllib.parse.unquote(s)
    out = set(re.findall(r"wa\.me/\+?(\d{10,15})", s)) | set(re.findall(r"whatsapp\.com/send/?\?phone=\+?(\d{10,15})", s))
    return sorted(out)


def norm_ar(n):
    n = re.sub(r"\D", "", n)
    if n.startswith("54") and not n.startswith("549") and len(n) == 12: n = "549" + n[2:]
    return n


def leer(web):
    final, html = get(web)
    pages = [(final, html)]
    p = Text(); p.feed(html)
    host = urllib.parse.urlparse(final).netloc
    seen = {final.rstrip("/")}
    for href in p.links:
        u = urllib.parse.urljoin(final, href).split("#")[0]
        if urllib.parse.urlparse(u).netloc != host or u.rstrip("/") in seen: continue
        if not any(k in u.lower() for k in KEYS) or re.search(r"\.(pdf|jpe?g|png|docx?)$", u, re.I): continue
        seen.add(u.rstrip("/"))
        try: pages.append(get(u))
        except Exception: pass
        if len(pages) >= 6: break
    alltext, raw_all = [], ""
    for u, h in pages:
        t = Text(); t.feed(h); raw_all += h
        txt = re.sub(r"[ \t\r\f\v]+", " ", H.unescape("".join(t.out)))
        txt = re.sub(r"\n\s*\n+", "\n", txt).strip()
        alltext.append(f"=== {u} ({t.title.strip()}) ===\n{txt}")
    emails = sorted(e for e in set(re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", raw_all)) if not re.search(r"sentry|wixpress|example\.|\.(png|jpe?g|webp|svg)$", e))
    ig = sorted(set(re.findall(r"https?://(?:www\.)?instagram\.com/[A-Za-z0-9_.]+", raw_all)))
    tels = sorted(set(re.findall(r"tel:([+\d\s()-]{8,})", raw_all)))
    head = f"WEB: {final}\nWHATSAPP: {', '.join(wa_nums(raw_all))}\nCORREOS: {', '.join(emails[:5])}\nINSTAGRAM: {', '.join(ig[:3])}\nTELÉFONOS: {', '.join(t.strip() for t in tels[:5])}\n\n"
    return final, wa_nums(raw_all), (head + "\n\n".join(alltext))[:30000]


def uno(c):
    slug = c["slug"]
    f = ROOT / "data/leads" / f"{slug}.json"
    L = json.loads(f.read_text(encoding="utf-8")) if f.exists() else dict(slug=slug, nombre=c["nombre"], barrio=c.get("barrio", ""), web=c["web"], whatsapp=c.get("whatsapp", ""), rubro=c.get("rubro", "escribania"), estado="pendiente")
    raw = ROOT / "data/raw" / f"{slug}.txt"
    raw.parent.mkdir(parents=True, exist_ok=True)
    try:
        final, nums, text = leer(c["web"])
        raw.write_text(text, encoding="utf-8")
        L["host"] = urllib.parse.urlparse(final).netloc.replace("www.", "")
        if not L.get("whatsapp") and nums: L["whatsapp"] = norm_ar(nums[0])
    except Exception as e:
        print(slug, "no se pudo leer:", repr(e)[:200])
        if L.get("estado") == "pendiente":
            L.update(estado="sin_web", motivo=f"La web no abre: {type(e).__name__}")
        f.write_text(json.dumps(L, ensure_ascii=False, indent=1), encoding="utf-8")
        return slug, L["estado"]
    v, det = zona.veredicto(text)
    L["zona"] = dict(veredicto=v, detalle=det)
    if v == "ok" and not L.get("barrio") and not det.startswith("zona"):
        L["barrio"] = det
    L["alertas"] = alertas.de_lead(L)
    if L.get("estado") == "califica" and not (L.get("antes") or {}).get("desk"):
        a = psi.ambos(final)
        if a.get("mob") and a.get("desk"):
            L["antes"] = dict(a, fecha=datetime.date.today().isoformat())
    if L.get("estado") == "pendiente" and not L.get("whatsapp"):
        L.update(estado="descartado", motivo="Sin WhatsApp")  # sin medir: ahorra PageSpeed
    elif L.get("estado") == "pendiente" and v == "fuera":
        L.update(estado="descartado", motivo=f"Fuera de zona: {det}")
    elif L.get("estado") == "pendiente":
        a = psi.ambos(final)
        a["fecha"] = datetime.date.today().isoformat()
        L["antes"] = a
        mob = a.get("mob")
        if not mob:
            L.update(estado="pendiente", motivo="No se pudo medir; se reintenta")
        elif mob["nota"] < 80 or mob["s"] > 4:
            L.update(estado="califica", motivo=f"Celular: {mob['s']} s, nota {mob['nota']}")
        else:
            L.update(estado="descartado", motivo=f"Web rápida (celular {mob['s']} s, nota {mob['nota']})")
    L["alertas"] = alertas.de_lead(L)
    f.write_text(json.dumps(L, ensure_ascii=False, indent=1), encoding="utf-8")
    return slug, L["estado"]


def main():
    tope = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    cola = json.loads((ROOT / "data/cola.json").read_text(encoding="utf-8"))
    hacer = []
    for c in cola:
        f = ROOT / "data/leads" / f"{c['slug']}.json"
        L = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        falta_texto = L.get("estado") == "califica" and not (ROOT / "data/raw" / f"{c['slug']}.txt").exists() and not L.get("a_medida")
        sin_compu = L.get("estado") == "califica" and not L.get("a_medida") and not (L.get("antes") or {}).get("desk")
        if not L or L.get("estado") == "pendiente" or falta_texto or sin_compu:
            hacer.append(c)
    hacer = hacer[:tope]
    with ThreadPoolExecutor(4) as ex:
        for slug, est in ex.map(uno, hacer):
            print(slug, est)
    print(len(hacer), "revisados")


if __name__ == "__main__":
    main()
