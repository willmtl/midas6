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

BUFFERS = (0.20,)                 # call strike +B% above the reference price (fixed for the runup sweep)
RUNUPS = (0.15, 0.30, 0.50, 1.00)  # sell the call only AFTER the position is up +G% — sweep the "move is spent" point
FRIC = 0.05                        # premium haircut (bid/ask), as cc_top20_study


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
        if e.get("fill_date") and hd:       # scanner fills the session after the signal; hold_days counts from the signal bar
            hd -= 1
        if not hd or hd <= 0:
            continue
        tr.append(dict(ticker=e["ticker"], entry=str(e.get("fill_date") or e["date"])[:10], hold_days=int(hd)))
    return tr


def overlay(trades, label):
    names = sorted(set(t["ticker"] for t in trades))
    cds = load_candles(names)
    rv_cache = {}
    rows = []
    dend = max((d.index[-1] for d in cds.values() if d is not None and not d.empty), default=None)   # data end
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
        if xi > n - 1 and idx[-1] >= dend:   # hold runs past the data end: still open, not a finished trade
            continue
        xi = min(xi, n - 1)                  # delisted mid-hold: exit at the last bar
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
        win = arr[ei + 1: xi + 1]
        upfrac = win / entry - 1.0
        for B in BUFFERS:
            for G in RUNUPS:
                up = np.where(upfrac >= G)[0]
                if len(up) == 0:
                    cov = raw                               # never reached +G -> no call sold, just hold
                    reached = False
                else:
                    r = ei + 1 + int(up[0]); leg1 = arr[r] / entry - 1.0
                    if r >= xi:                             # +G first hit on the exit bar: no time left to sell a call
                        rows.append(dict(B=B, G=G, raw=raw, cov=raw, reached=True)); continue
                    T2 = (xi - r) / 252.0
                    v2 = rvv[r] if np.isfinite(rvv[r]) else vol   # vol when the call is sold, not at entry
                    prem2 = _bs_call(1.0, 1.0 + B, T2, v2) * (1 - FRIC)
                    cov = (1 + leg1) * (1 + min(arr[xi] / arr[r] - 1.0, B) + prem2) - 1.0
                    reached = True
                rows.append(dict(B=B, G=G, raw=raw, cov=cov, reached=reached))
    v = pd.DataFrame(rows)
    if v.empty:
        print(f"{label}: no trades"); return {}
    ntr = int((v["G"] == RUNUPS[0]).sum() / len(BUFFERS))
    out = {}
    print(f"\n=== {label}: sell call ONLY after position is up +G% (strike +20%) — n={ntr} trades ===", flush=True)
    print(f"  {'+G runup':10}{'raw%':>8}{'covered%':>10}{'cov-raw%':>10}{'reached+G%':>12}", flush=True)
    for G in RUNUPS:
        sub = v[(v["B"] == 0.20) & (v["G"] == G)]
        raw = float(sub["raw"].mean()) * 100
        cv = float(sub["cov"].mean()) * 100
        reach = float(sub["reached"].mean()) * 100
        out[f"G{int(G*100)}"] = dict(raw=round(raw, 2), covered=round(cv, 2),
                                     cov_minus_raw=round(cv - raw, 2), reached_pct=round(reach, 1))
        flag = "  <-- ADDS" if cv - raw > 0 else ""
        print(f"  +{int(G*100):>3}%     {raw:>8.2f}{cv:>10.2f}{cv-raw:>10.2f}{reach:>12.1f}{flag}", flush=True)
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
                          payload=json.loads(json.dumps(dict(strategy=strat, runup=list(RUNUPS), result=res,
                              note="Covered call on strategy positions, synthetic BS call off realized vol "
                                   "(conservative). cov@entry caps whole hold; cov@runup sells call after "
                                   "+15% then caps remainder. vs raw strategy return."), default=str))))
        print(f"saved BacktestResult[covered_overlay_{strat}]", flush=True)
    except Exception as e:
        print("DB save failed:", e, flush=True)


if __name__ == "__main__":
    main()
