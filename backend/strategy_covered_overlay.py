#!/usr/bin/env python3
"""Does selling COVERED CALLS on our strategy positions add or subtract return? Tested on tail-driven
books (flagship value, Sortino high-vol smallcaps) where the edge is a few huge winners — covered
calls cap exactly those. Two timings per trade (synthetic BS call off realized vol, CONSERVATIVE):
  covered_entry : sell a call at +B% above entry (cap the whole hold).
  covered_runup : ride uncapped until the position is +G% up, THEN sell a +B% call (cap only the late
                  leg) — the "sell after the move" timing that helped on blue-chip dips.
vs the raw strategy return. Candles-only.
Run:  MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python -u /app/strategy_covered_overlay.py --strategy flagship
"""
import os, sys, json
sys.path.insert(0, "/app")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np, pandas as pd
from pathlib import Path
from seq_fundamental_study import load_candles
from bluechip_dip_stock import _bs_call

BUFFERS = (0.10, 0.20, 0.30)      # call strike +B% above the reference price
RUNUP = 0.15                      # covered_runup: sell the call once the position is +15% up


def flagship_trades():
    """One trade per pick per month from flagship_history.json; hold = date -> ndate."""
    H = json.load(open("/app/.data/studies/flagship_history.json"))
    tr = []
    for mo in H.get("months", []):
        d = mo.get("date"); nd = mo.get("ndate")
        if not d:
            continue
        for p in (mo.get("picks") or []):
            if p.get("ticker"):
                tr.append(dict(ticker=p["ticker"], entry=str(d)[:10],
                               exit=str(nd)[:10] if nd else None, w=float(p.get("weight", 1.0))))
    return tr


def sortino_trades(tuned_only=True):
    """Sortino trip log dumped by sortino_dd_scanner.py (DUMP_ENTRIES=1). tuned=True = the actual
    tail-targeted book. hold_days = Pine-exit hold."""
    rows = json.load(open("/app/.data/studies/sortino_entries.json"))
    tr = []
    for e in rows:
        if tuned_only and not e.get("tuned"):
            continue
        if not e.get("ticker") or not e.get("date"):
            continue
        hd = e.get("hold_days")
        if not hd or hd <= 0:
            continue
        tr.append(dict(ticker=e["ticker"], entry=str(e["date"])[:10], hold_days=int(hd)))
    return tr


def overlay(trades, label):
    names = sorted(set(t["ticker"] for t in trades))
    cds = load_candles(names)
    rv_cache = {}
    rows = []
    for t in trades:
        s = cds.get(t["ticker"])
        if s is None or s.empty:
            continue
        c = s["Close"]; arr = c.values; idx = c.index; n = len(arr)
        ei = idx.searchsorted(pd.Timestamp(t["entry"]))
        if ei >= n:
            continue
        # exit index: by hold_days if given, else explicit exit date, else 21 trading days
        if t.get("hold_days"):
            xi = ei + int(t["hold_days"])
        elif t.get("exit"):
            xi = idx.searchsorted(pd.Timestamp(t["exit"]))
        else:
            xi = ei + 21
        xi = min(xi, n - 1)
        if xi <= ei:
            continue
        entry = arr[ei]
        if not (entry > 0):
            continue
        if t["ticker"] not in rv_cache:
            rv_cache[t["ticker"]] = (c.pct_change().rolling(63, min_periods=20).std() * np.sqrt(252)).values
        rvv = rv_cache[t["ticker"]]
        vol = rvv[ei] if (ei < len(rvv) and np.isfinite(rvv[ei])) else 0.6
        Hd = xi - ei; T = Hd / 252.0
        raw = arr[xi] / entry - 1.0
        for B in BUFFERS:
            prem = _bs_call(1.0, 1.0 + B, T, vol)
            cov_entry = min(raw, B) + prem
            # covered_runup: ride to +RUNUP, then sell +B% call on the remainder
            win = arr[ei + 1: xi + 1]
            up = np.where(win / entry - 1.0 >= RUNUP)[0]
            if len(up) == 0:
                cov_runup = raw
            else:
                r = ei + 1 + int(up[0]); leg1 = arr[r] / entry - 1.0
                T2 = max(xi - r, 1) / 252.0
                prem2 = _bs_call(1.0, 1.0 + B, T2, vol)
                cov_runup = (1 + leg1) * (1 + min(arr[xi] / arr[r] - 1.0, B) + prem2) - 1.0
            rows.append(dict(B=B, raw=raw, cov_entry=cov_entry, cov_runup=cov_runup))
    v = pd.DataFrame(rows)
    if v.empty:
        print(f"{label}: no trades"); return {}
    out = {}
    print(f"\n=== {label}: covered calls on strategy positions (mean per-trade return) — n={len(v)//len(BUFFERS)} trades ===", flush=True)
    print(f"  {'strike':8}{'raw%':>8}{'cov@entry%':>12}{'entry-raw':>11}{'cov@runup%':>12}{'runup-raw':>11}", flush=True)
    for B in BUFFERS:
        sub = v[v["B"] == B]
        raw = float(sub["raw"].mean()) * 100
        ce = float(sub["cov_entry"].mean()) * 100
        cr = float(sub["cov_runup"].mean()) * 100
        out[f"B{int(B*100)}"] = dict(raw=round(raw, 2), cov_entry=round(ce, 2),
                                     entry_minus_raw=round(ce - raw, 2), cov_runup=round(cr, 2),
                                     runup_minus_raw=round(cr - raw, 2))
        print(f"  +{int(B*100):>3}%  {raw:>8.2f}{ce:>12.2f}{ce-raw:>11.2f}{cr:>12.2f}{cr-raw:>11.2f}", flush=True)
    return out


def main():
    strat = sys.argv[sys.argv.index("--strategy") + 1] if "--strategy" in sys.argv else "flagship"
    if strat == "flagship":
        trades = flagship_trades()
    elif strat == "sortino":
        trades = sortino_trades(tuned_only=True)
    else:
        print(f"unknown strategy {strat}"); return
    print(f"strategy={strat}  trades={len(trades)}", flush=True)
    res = overlay(trades, strat)
    try:
        from core.models import BacktestResult
        from django.utils import timezone
        BacktestResult.objects.update_or_create(kind=f"covered_overlay_{strat}",
            defaults=dict(computed_at=timezone.now(),
                          payload=json.loads(json.dumps(dict(strategy=strat, runup=RUNUP, result=res,
                              note="Covered call on strategy positions, synthetic BS call off realized vol "
                                   "(conservative). cov@entry caps whole hold; cov@runup sells call after "
                                   "+15% then caps remainder. vs raw strategy return."), default=str))))
        print(f"saved BacktestResult[covered_overlay_{strat}]", flush=True)
    except Exception as e:
        print("DB save failed:", e, flush=True)


if __name__ == "__main__":
    main()
