#!/usr/bin/env python3
"""BUY THE CALL BACK AT A PROFIT (user: "you can buy back in positive and make money"). Top-20, real Polygon OPRA daily
closes (wheel_opra cache, 2022-10..2025-12, monthly anchors, 30/45 DTE): sell a +B% call at the anchor, then
  expiry   hold the call to expiry (baseline)
  take50   buy it back the first day its close <= 50% of the premium, stay uncovered to expiry
  resell   same, then sell a new +B% call (same expiry, off that day's raw spot) and repeat
Excess = option P&L / S0 (covered minus hold). FRIC haircut on every sale and on every buyback.
Run:  deck-stack exec celery-worker -- env OPRA_DIR=/app/.opra_all RAW_DIR=/app/.raw_close python -u /app/cc_takeprofit_study.py
"""
import os, sys, json
sys.path.insert(0, "/app")
import numpy as np, pandas as pd
from cc_top20_study import TOP20, FRIC, OPRA_DIR, bs_call, rv, raw_close, option_spots
from core.models import Candle

BUFS = (0.0, 0.05, 0.10)
TAKE = 0.5


def run(quotes, days, spot, S0, ST, B, K, prem, resell):
    """Option P&L in $ per share. quotes: {strike: {date: close}}."""
    pnl, sold = prem * (1 - FRIC), prem
    buys = 0
    for d in days:
        q = quotes[K].get(d)
        if K is None or q is None or q > TAKE * sold:
            continue
        pnl -= q * (1 + FRIC)
        buys += 1
        K = None
        if resell:
            ks = [k for k in quotes if d in quotes[k] and abs(k / spot[d] - 1 - B) <= 0.025]
            if ks:
                K = min(ks, key=lambda k: abs(k - spot[d] * (1 + B)))
                sold = quotes[K][d]
                pnl += sold * (1 - FRIC)
        if K is None:
            break
    if K is not None:
        pnl -= max(ST - K, 0)
    return pnl, buys


def main():
    rows = []
    for tk in TOP20:
        fp = os.path.join(OPRA_DIR, f"{tk}.jsonl")
        if not os.path.exists(fp):
            continue
        s = pd.Series(dict(Candle.objects.filter(ticker=tk, interval="1d").values_list("date", "close"))).sort_index().astype(float)
        dates, c = pd.to_datetime(s.index), s.to_numpy()
        v63 = rv(c, 63)
        rs = raw_close(tk)
        raw = rs.reindex(dates).to_numpy(float)
        spot = {str(d.date()): v for d, v in rs.items()}
        for l in open(fp):
            r = json.loads(l)
            if r["right"] != "call" or r["dte"] not in (30, 45) or not r["band"]:
                continue
            i = int(dates.searchsorted(pd.Timestamp(r["entry_date"])))
            x = int(dates.searchsorted(pd.Timestamp(r["expiry"]), side="right")) - 1
            if i < 63 or x <= i or x >= len(c) or pd.Timestamp(r["expiry"]) > dates[-1]:   # expiry past the data: unsettled
                continue
            sp = option_spots(c, i, x, raw)
            if not sp:
                continue
            S0, ST = sp
            d0 = str(dates[i].date())
            quotes = {b["strike"]: dict(b["series"]) for b in r["band"]}
            days = [str(d.date()) for d in dates[i + 1:x + 1]]
            T = (pd.Timestamp(r["expiry"]) - pd.Timestamp(r["entry_date"])).days / 365
            for B in BUFS:
                ks = [k for k in quotes if d0 in quotes[k] and abs(k / S0 - 1 - B) <= 0.025]
                if not ks:
                    continue
                K = min(ks, key=lambda k: abs(k - S0 * (1 + B)))
                prem = quotes[K][d0]
                if prem > bs_call(S0, K, T, 3 * v63[i]):          # stale prints
                    continue
                row = dict(tk=tk, month=r["entry_date"][:7], dte=r["dte"], B=B, hold=c[x] / c[i] - 1, called=ST > K)
                for name, mode in (("expiry", None), ("take50", False), ("resell", True)):
                    pnl, buys = (prem * (1 - FRIC) - max(ST - K, 0), 0) if mode is None else run(quotes, days, spot, S0, ST, B, K, prem, mode)
                    row[name], row[name + "_n"] = pnl / S0, buys
                rows.append(row)
    df = pd.DataFrame(rows)
    print(f"cycles {len(df)}  names {df.tk.nunique()}  {df.month.min()}..{df.month.max()}")
    for (dte, B), g in df.groupby(["dte", "B"]):
        print(f"\n== {dte}d call +{B:.0%}: n={len(g)}  hold {100*g.hold.mean():.2f}%/cycle  called (if held) {100*g.called.mean():.0f}%")
        for m in ("expiry", "take50", "resell"):
            mm = g.groupby("month")[m].mean()
            print(f"   {m:7s} excess {100*g[m].mean():6.2f}pp  t={mm.mean()/(mm.std()/np.sqrt(len(mm))):5.1f}  "
                  f"win {100*(g[m]>0).mean():3.0f}%  worst {100*g[m].min():6.1f}  bought back {100*(g[m+'_n']>0).mean():3.0f}%  "
                  f"buybacks/cycle {g[m+'_n'].mean():.2f}")


if __name__ == "__main__":
    main()
