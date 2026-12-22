#!/usr/bin/env python3
"""OPRA price cache for the wheel backtest. For each underlying/entry-anchor/DTE, list the real
option chain as-of the entry date and fetch a strike band's daily closes through expiry into a
resumable per-ticker JSONL. The simulator reads delta-matched strikes from this cache — pricing
is always REAL OPRA closes, never BS-from-atm_iv.
Run (stocks):  MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python -u /app/wheel_data.py --limit 5

NOTE (verified 2026-10-11): Polygon OPRA daily-aggs on our plan return HTTP 403 for 2022-09 and
earlier (confirmed on AAPL + AA; AA works fine from 2023-06 onward). Effective coverage starts
~2022-10, so the default window starts 2022-10-01, NOT the 2022-09 OptionSnapshot IV start.
Full-universe cost warning: each name/anchor/dte/right fetches a whole strike band (~15-20 aggs
calls); 829 names x ~40 months x 6 => millions of calls. Narrow BAND or the strike set before a
full run. The sim tolerates empty bands (skips those legs), so partial caches are safe to use."""
import os, sys, json, datetime as dt
sys.path.insert(0, "/app")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import pandas as pd
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from api.tasks import _polygon_get, _polygon_paginate
from seq_fundamental_study import load_candles

CACHE_DIR = Path("/app/.data/studies/wheel_opra")
BAND = 0.50              # fetch strikes within +/-50% of spot (covers 0.10..0.30 delta at all DTEs)


def bar_series(opt_ticker, d0, d1):
    """Real daily closes for one option contract over [d0, d1]."""
    d = _polygon_get(f"/v2/aggs/ticker/{opt_ticker}/range/1/day/{d0}/{d1}", adjusted="true", limit=5000)
    out = []
    if d and d.get("results"):
        for b in d["results"]:
            day = dt.date.fromtimestamp(b["t"] / 1000).isoformat()
            out.append([day, float(b["c"])])
    return out


def _anchors(index, start, end):
    """First trading day of each month in [start, end]."""
    s = pd.Series(index, index=index)
    s = s[(s.index.date >= start) & (s.index.date <= end)]   # filter FIRST, then group on the filtered index
    if s.empty:
        return []
    months = s.groupby([s.index.year, s.index.month]).min()
    return [ts.date() for ts in months]


def build_cache(tickers, start, end, dtes=(7, 30, 45), workers=10, band_pct=BAND):
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    candles = load_candles(list(tickers))
    for tk in tickers:
        sdf = candles.get(tk)
        if sdf is None or sdf.empty:
            print(f"  {tk}: no candles, skip", flush=True); continue
        close = sdf["Close"]
        fp = CACHE_DIR / f"{tk}.jsonl"
        done = set()
        if fp.exists():
            for line in fp.read_text().splitlines():
                try:
                    r = json.loads(line)
                    if r["band"]:   # empty = maybe a failed call (403/timeout): retried next run
                        done.add((r["entry_date"], r["dte"], r["right"]))
                except Exception:
                    pass
        fh = fp.open("a")
        for anchor in _anchors(close.index, start, end):
            spot = float(close.asof(pd.Timestamp(anchor)))
            if not spot or spot <= 0:
                continue
            for dte in dtes:
                for right in ("put", "call"):
                    if (anchor.isoformat(), dte, right) in done:
                        continue
                    exp_lo = anchor + dt.timedelta(days=max(1, dte - 4))
                    exp_hi = anchor + dt.timedelta(days=dte + 7)
                    # one-sided band per right: 0.10-0.30-delta puts sit BELOW spot, calls ABOVE.
                    # Only fetch the relevant side (+ a small cushion past ATM) — ~halves the strikes.
                    if right == "put":
                        lo, hi = round(spot * (1 - band_pct), 1), round(spot * 1.03, 1)
                    else:
                        lo, hi = round(spot * 0.97, 1), round(spot * (1 + band_pct), 1)
                    contracts = _polygon_paginate(
                        "/v3/reference/options/contracts", cap=2000,
                        underlying_ticker=tk, as_of=anchor.isoformat(), limit=1000,
                        contract_type=right,
                        **{"expiration_date.gte": exp_lo.isoformat(),
                           "expiration_date.lte": exp_hi.isoformat(),
                           "strike_price.gte": lo, "strike_price.lte": hi})
                    if not contracts:
                        fh.write(json.dumps(dict(ticker=tk, entry_date=anchor.isoformat(),
                                 expiry=None, dte=dte, right=right, band=[])) + "\n")
                        continue
                    exps = sorted(set(c["expiration_date"] for c in contracts),
                                  key=lambda e: abs((dt.date.fromisoformat(e) - anchor).days - dte))
                    exp = exps[0]
                    cands = [c for c in contracts if c["expiration_date"] == exp]

                    def one(c):
                        ser = bar_series(c["ticker"], anchor.isoformat(), exp)
                        return dict(strike=float(c["strike_price"]), series=ser) if ser else None
                    with ThreadPoolExecutor(max_workers=workers) as ex:
                        band = [b for b in ex.map(one, cands) if b]
                    fh.write(json.dumps(dict(ticker=tk, entry_date=anchor.isoformat(),
                             expiry=exp, dte=dte, right=right, band=band)) + "\n")
            fh.flush()
        fh.close()
        print(f"  {tk}: cache written -> {fp}", flush=True)


def load_cache(ticker):
    fp = CACHE_DIR / f"{ticker}.jsonl"
    if not fp.exists():
        return []
    out = []
    for l in fp.read_text().splitlines():
        if not l.strip():
            continue
        try:                       # tolerate a half-written trailing line while a build is appending
            out.append(json.loads(l))
        except Exception:
            continue
    return out


if __name__ == "__main__":
    from core.models import OptionSnapshot
    lim = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
    names = list(OptionSnapshot.objects.values_list("ticker", flat=True).distinct())
    if lim:
        names = sorted(names)[:lim]
    print(f"building OPRA cache for {len(names)} names", flush=True)
    build_cache(names, dt.date(2022, 10, 1), dt.date(2026, 1, 1))   # OPRA aggs 403 before ~2022-10
