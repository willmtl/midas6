#!/usr/bin/env python3
"""MONTHLY PRICE HISTORY for sector_pe_bottom_scan (user: "longer history"). Candles start 2015-11, so the scan only had
2018-12.. after MIN_HIST. EODHD eod period=m from 2003 for every scan member (incl. delisted) + sector/factor ETFs ->
{ticker: {month_end: [split_close, adj_close]}}. split_close = raw close / later splits: market cap without the dividend
adjustment that makes Candle.close (adjusted_close) understate old P/E. adj_close = total return, for ETF returns.
Resumable: names already in OUT are skipped.
Run: deck-stack exec backend -- sh -c 'DATA_IN=/app/_in MEMBERS=/app/_o0/sector_pe_bottom_members.json PX_OUT=/app/_px.json python -u fetch_monthly_history.py'"""
import os, json
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import config
from api.tasks import _eodhd_get, _eodhd_sym
from core.models import DelistedCompany

OUT = os.environ.get("PX_OUT", "/app/.data/monthly_px.json")
res = json.load(open(OUT)) if os.path.exists(OUT) else {}
members = json.load(open(os.environ.get("MEMBERS", "/app/.data/sector_pe_bottom_members.json")))
etfs = set(config.SECTOR_ETFS.values()) | {"BJK", "AIQ", "ROBO", "DRNZ", "JEDI", "WCLD", "SPY", "VTV", "VUG", "MTUM", "EEM", "IWM"}
tks = sorted({t for v in members.values() for t in v} | etfs)
dead = dict(DelistedCompany.objects.filter(ticker__in=tks).exclude(eodhd_symbol=None).values_list("ticker", "eodhd_symbol"))
todo = [t for t in tks if t not in res]
print(f"tickers {len(tks)}  delisted symbols {len(dead)}  todo {len(todo)}", flush=True)


def one(t):
    s = dead.get(t) or _eodhd_sym(t)
    bars = _eodhd_get(f"eod/{s}", period="m", **{"from": "2003-01-01"})
    spl = _eodhd_get(f"splits/{s}", **{"from": "2003-01-01"})
    if not isinstance(bars, list) or not isinstance(spl, list):
        return t, None                                    # failed (429, unknown symbol) -> retried on the next run
    sp = [(pd.Timestamp(x["date"]), float(a) / float(b)) for x in spl
          for a, b in [x["split"].split("/")] if float(a) > 0 and float(b) > 0]
    out = {}
    for b in bars:                                        # monthly bar dated the month's first trading day, close = month-end
        d = pd.Timestamp(b["date"])
        f = 1.0
        for sd, r in sp:
            if sd > d + pd.offsets.MonthEnd(0):
                f *= r
        if b.get("close") and b.get("adjusted_close") and d + pd.offsets.MonthEnd(0) < pd.Timestamp.today().normalize():   # partial month: not a month-end close (and the cache never refreshes it)
            out[str((d + pd.offsets.MonthEnd(0)).date())] = [round(b["close"] / f, 6), round(b["adjusted_close"], 6)]
    return t, out


with ThreadPoolExecutor(3) as ex:                         # 8 threads hit EODHD 429s
    for i, (t, r) in enumerate(ex.map(one, todo), 1):
        if r is not None:
            res[t] = r
        if i % 300 == 0:
            json.dump(res, open(str(OUT) + ".tmp", "w")); os.replace(str(OUT) + ".tmp", OUT); print(f"  {i}/{len(todo)}", flush=True)
_tmp = str(OUT) + ".tmp"
json.dump(res, open(_tmp, "w"))
os.replace(_tmp, OUT)
print(f"wrote {OUT}: {len(res)} names, {sum(bool(v) for v in res.values())} with bars", flush=True)
