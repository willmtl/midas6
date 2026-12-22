#!/usr/bin/env python3
"""DELISTED INDUSTRY (survivorship, themes): EODHD fundamentals?filter=General for every name in delisted_gic.json ->
{ticker: {gic_ind, gic_sub, ind}} so sector_pe_bottom_scan can put dead names into THEMES (Biotech, Regional Banks...),
not only GICS sectors. Resumable: names already in OUT are skipped.
Run: deck-stack exec backend -- sh -c 'DATA_IN=/app/_in IND_OUT=/app/_ind.json python -u fetch_delisted_industry.py'"""
import os, json
from concurrent.futures import ThreadPoolExecutor
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
from api.tasks import _eodhd_get
from core.models import DelistedCompany

OUT = os.environ.get("IND_OUT", "/app/.data/delisted_industry.json")
res = json.load(open(OUT)) if os.path.exists(OUT) else {}
gic = json.load(open(f"{os.environ.get('DATA_IN', '/app/.data')}/delisted_gic.json"))
sym = dict(DelistedCompany.objects.filter(ticker__in=list(gic)).values_list("ticker", "eodhd_symbol"))
todo = [t for t in gic if t in sym and t not in res]
print(f"names {len(gic)}  with symbol {len(sym)}  todo {len(todo)}", flush=True)


def one(t):
    g = _eodhd_get(f"fundamentals/{sym[t]}", filter="General")
    return t, dict(gic_ind=g.get("GicIndustry"), gic_sub=g.get("GicSubIndustry"), ind=g.get("Industry")) if isinstance(g, dict) else None


with ThreadPoolExecutor(3) as ex:  # 8 threads hit EODHD 429s
    for i, (t, r) in enumerate(ex.map(one, todo), 1):
        if r is not None:  # failed (429) -> retried on the next run
            res[t] = r
        if i % 300 == 0:
            json.dump(res, open(str(OUT) + ".tmp", "w")); os.replace(str(OUT) + ".tmp", OUT); print(f"  {i}/{len(todo)}", flush=True)
_tmp = str(OUT) + ".tmp"
json.dump(res, open(_tmp, "w"))
os.replace(_tmp, OUT)
print(f"wrote {OUT}: {sum(bool(v.get('gic_ind') or v.get('ind')) for v in res.values())} of {len(res)} with an industry", flush=True)
