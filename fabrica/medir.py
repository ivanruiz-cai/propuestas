#!/usr/bin/env python3
"""Mide con PageSpeed las webs nuevas publicadas que todavía no tienen medición."""
import json, pathlib, datetime, sys
from concurrent.futures import ThreadPoolExecutor
import psi

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = "https://ivanruiz-cai.github.io/propuestas/"


def main():
    met = json.loads((ROOT / "data/metrics.json").read_text(encoding="utf-8"))
    todos = "--todos" in sys.argv
    slugs = [p.parent.name for p in ROOT.glob("*/index.html") if p.parent.name not in ("assets", "fabrica", "data", "content")]
    falta = [s for s in sorted(slugs) if todos or not (met.get(s) or {}).get("mob") or (met[s]["mob"].get("nota") is None)]
    def m(s):
        r = psi.ambos(BASE + s + "/")
        return s, r
    with ThreadPoolExecutor(4) as ex:
        for s, r in ex.map(m, falta):
            if r.get("mob"):
                met[s] = dict(r, fecha=datetime.date.today().isoformat())
            print(s, r)
    (ROOT / "data/metrics.json").write_text(json.dumps(met, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
