"""Quarterly depreciation & amortization (D&A) per ticker from SEC XBRL companyconcept, for EV/EBITDA (2026-12-26: "try ev/ebitda
in all our techniques"; FinancialReport has no D&A line, so EV/EBITDA was untestable before). Write-once JSON per ticker in
engine/.cache/edgar/da/<TK>.json: {period_end: [quarter D&A, filed date]}, YTD cash-flow values de-cumulated with the same code as
fetch_financial_history.py. Tickers: every core_financialreport ticker with a report since 2018 that is in SEC's current ticker map
(shortcut: names delisted before today have no CIK there and stay without D&A; coverage is printed by ev_ebitda.py).
Run: deck-stack exec backend -- python ev_ebitda_fetch.py"""
import os, json, time
from concurrent.futures import ThreadPoolExecutor
import django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
django.setup()
from django.db import connection
from fetch_financial_history import _get, _cik_map, _collect_flow, _collect_flow_cumulative

DA = ["DepreciationDepletionAndAmortization", "DepreciationAndAmortization", "DepreciationAmortizationAndAccretionNet", "Depreciation"]
OUT = "engine/.cache/edgar/da"                # /app/engine in the backend container
os.makedirs(OUT, exist_ok=True)

with connection.cursor() as c:
    c.execute("select distinct ticker from core_financialreport where avail_date >= '2018-01-01'")
    tks = sorted(r[0] for r in c.fetchall())
cik = _cik_map()
todo = [t for t in tks if t.upper() in cik and not os.path.exists(f"{OUT}/{t}.json")]
print(f"{len(tks)} tickers, {sum(t.upper() in cik for t in tks)} with a CIK, {len(todo)} to fetch", flush=True)


def one(it):
    i, t = it
    g, bad = {}, False
    for name in DA:
        if name == "Depreciation" and g:     # plain depreciation only when no D&A line exists (it misses amortization)
            break
        for wait in (0, 60, 300, 0):         # 429: SEC throttles the IP (other sessions too); back off, then give up
            try:
                g[name] = _get(f"https://data.sec.gov/api/xbrl/companyconcept/CIK{cik[t.upper()]:010d}/us-gaap/{name}.json"); e = None
            except Exception as e_:
                e = e_
            if getattr(e, "code", None) != 429:
                break
            time.sleep(wait)
        if e is not None:               # 404 = concept not filed; anything else: skip the ticker so a rerun retries it
            if getattr(e, "code", None) != 404:
                print(t, name, e, flush=True); bad = True
        time.sleep(.3)                       # 1 thread: 4 threads at .4s drew 429s from SEC
    if bad:
        return
    q = _collect_flow(g, DA) | _collect_flow_cumulative(g, DA)
    tmp = f"{OUT}/{t}.json.tmp"
    json.dump({k: list(v) for k, v in sorted(q.items())}, open(tmp, "w"))
    os.replace(tmp, f"{OUT}/{t}.json")
    if i % 250 == 0:
        print(i, t, len(q), flush=True)


with ThreadPoolExecutor(1) as ex:
    list(ex.map(one, enumerate(todo)))
print("done", flush=True)
