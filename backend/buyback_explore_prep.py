#!/usr/bin/env python3
"""Inputs for buyback_explore.py, cached in engine/.cache/backend/bb/:
ni_frames.json (SEC XBRL NetIncomeLoss CY2008-2025 annual frames, for earnings yield),
sectors.json (ticker -> sector from the Fundamental table; current names only, dead names stay unknown),
etf_px.json (SPLV, USMV, SPY month-end adjusted closes from EODHD).
Run: deck-stack exec backend -- python -u buyback_explore_prep.py"""
import os, json, time, urllib.request
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
from api.tasks import _eodhd_get
from core.models import Fundamental

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "engine/.cache/backend/bb")
UA = {"User-Agent": "rotation-research william2@webisoft.com"}

p = os.path.join(D, "ni_frames.json")
if not os.path.exists(p):
    out = {}
    for y in range(2008, 2026):
        time.sleep(0.15)  # SEC fair access < 10 req/s
        with urllib.request.urlopen(urllib.request.Request(
                f"https://data.sec.gov/api/xbrl/frames/us-gaap/NetIncomeLoss/USD/CY{y}.json", headers=UA), timeout=60) as r:
            out[str(y)] = {str(x["cik"]): x["val"] for x in json.load(r)["data"]}
        print(y, len(out[str(y)]), flush=True)
    json.dump(out, open(p, "w"))

sec = {}
for t, s in Fundamental.objects.exclude(sector__isnull=True).exclude(sector="").order_by("date").values_list("ticker", "sector"):
    sec[t] = s
json.dump(sec, open(os.path.join(D, "sectors.json"), "w"))
print("sectors", len(sec))

etf = {}
for t in ("SPLV", "USMV", "SPY"):
    rows = _eodhd_get(f"eod/{t}.US", period="m", **{"from": "2009-01-01"}) or []
    etf[t] = {r["date"]: r["adjusted_close"] for r in rows}
    print(t, len(etf[t]), min(etf[t], default=None))
json.dump(etf, open(os.path.join(D, "etf_px.json"), "w"))
