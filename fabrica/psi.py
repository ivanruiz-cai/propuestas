"""Medición con PageSpeed Insights (clave en la variable PSI_KEY)."""
import json, os, time, urllib.parse, urllib.request

API = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"


def medir(url, strategy, tries=3):
    q = dict(url=url, strategy=strategy, category="performance")
    if os.environ.get("PSI_KEY"):
        q["key"] = os.environ["PSI_KEY"]
    last = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(API + "?" + urllib.parse.urlencode(q), timeout=150) as r:
                j = json.load(r)
            lh = j["lighthouseResult"]
            a = lh["audits"]
            return dict(s=round(a["largest-contentful-paint"]["numericValue"] / 1000, 1),
                        nota=round((lh["categories"]["performance"]["score"] or 0) * 100),
                        cls=round(a["cumulative-layout-shift"]["numericValue"], 3))
        except Exception as e:  # noqa
            last = e
            time.sleep(10 * (i + 1))
    print("PSI falló", url, strategy, last)
    return None


def ambos(url):
    return dict(mob=medir(url, "mobile"), desk=medir(url, "desktop"))
