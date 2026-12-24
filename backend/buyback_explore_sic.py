#!/usr/bin/env python3
"""SIC code per CIK in _bb/buyback_panel.csv from SEC submissions, cached in _bb/sic.json (for the sector-neutral book).
Run: deck-stack exec backend -- python -u buyback_explore_sic.py"""
import os, json, time, csv, urllib.request
from concurrent.futures import ThreadPoolExecutor

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "engine/.cache/backend/bb")
UA = {"User-Agent": "rotation-research william2@webisoft.com"}
p = os.path.join(D, "sic.json")
out = json.load(open(p)) if os.path.exists(p) else {}
ciks = sorted({r["cik"] for r in csv.DictReader(open(os.path.join(D, "buyback_panel.csv")))} - set(out))


def get(c):
    time.sleep(0.5)  # 4 threads x 2/s < SEC's 10 req/s
    try:
        with urllib.request.urlopen(urllib.request.Request(
                f"https://data.sec.gov/submissions/CIK{int(c):010d}.json", headers=UA), timeout=30) as r:
            return c, json.load(r).get("sic") or ""
    except Exception:
        return c, None


with ThreadPoolExecutor(4) as ex:
    for i, (c, s) in enumerate(ex.map(get, ciks)):
        if s is not None:
            out[c] = s
        if i % 500 == 0:
            print(i, len(out), flush=True)
            json.dump(out, open(p, "w"))
json.dump(out, open(p, "w"))
print("done", len(out))
