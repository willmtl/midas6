#!/usr/bin/env python3
"""2 WEEKS BEFORE EARNINGS -> PRINT -> 2 WEEKS AFTER (user 2026-12-19: 'explore the 2 weeks before earnings,
if they are up or down before earnings, and the result after').

Events = SEC EDGAR earnings-release 8-K (Item 2.02) filing dates (EarningsEvent table was empty at run time).
t = first trading bar >= 8-K date. Per event:
  BEFORE = close[t-1]/close[t-11] - 1   (10 trading days = 2 weeks into the print)
  PRINT  = close[t+1]/close[t-1]  - 1   (2-day, absorbs BMO/AMC)
  AFTER  = close[t+11]/close[t+1] - 1   (2 weeks after the print)
  PRIOR  = close[t-11]/close[t-21] - 1  (the 2 weeks before BEFORE; second table: does PRIOR predict BEFORE?)
All also as SPY-excess. Bucketed by BEFORE sign (up/down) and quintile. CONTROL = same windows centred 30 bars
earlier (no print) -> separates earnings-specific behaviour from plain 2-week momentum/reversal.
ADV>=100M at t-11, price floor. Events file: argv[1] = JSON {ticker: [YYYY-MM-DD, ...]}.
Run: deck-stack exec backend -- python -u preearn_before_after.py <events.json>"""
import os, sys, json
sys.path.insert(0, "/app")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np, pandas as pd
from seq_fundamental_study import load_candles, MIN_BARS, _chunk
from core.models import Candle

K, H, SHIFT, LIQ, PRICE_FLOOR, NQ = 10, 10, 30, 100e6, 5.0, 5


def windows(close, spy, t):
    """(prior, before, print, after) raw and SPY-excess around bar t, or None if any bar is missing."""
    idx = [t - 2 * K - 1, t - K - 1, t - 1, t + 1, t + H + 1]
    if idx[0] < 0 or idx[-1] >= len(close):
        return None
    p, s = close[idx], spy[idx]
    if not (np.all(np.isfinite(p)) and np.all(p > 0) and np.all(np.isfinite(s))):
        return None
    r, rs = p[1:] / p[:-1] - 1, s[1:] / s[:-1] - 1
    return (*r, *(r - rs))


def main():
    edates = json.load(open(sys.argv[1]))
    spy = pd.DataFrame(list(Candle.objects.filter(ticker="SPY", interval="1d").values_list("date", "close")),
                       columns=["d", "c"])
    spy_c = spy.assign(d=pd.to_datetime(spy["d"])).set_index("d")["c"].astype(float).sort_index()
    ev, ctl = [], []
    for ch in _chunk(sorted(edates), 40):
        for tk, sdf in load_candles(ch).items():
            if len(sdf) < MIN_BARS:
                continue
            close = sdf["Close"].values.astype(float)
            dvol20 = pd.Series(close * sdf["Volume"].values).rolling(20, min_periods=10).mean().values
            spy_al = spy_c.reindex(sdf.index).ffill().values
            di = sdf.index.values
            for rd in edates[tk]:
                t = int(np.searchsorted(di, np.datetime64(rd), side="left"))
                a = t - K - 1
                if a < 0 or close[a] < PRICE_FLOOR or not dvol20[a] >= LIQ:
                    continue
                w = windows(close, spy_al, t)
                if w:
                    ev.append((sdf.index[t].year, *w))
                    c = windows(close, spy_al, t - SHIFT)
                    if c:
                        ctl.append((sdf.index[t].year, *c))
    out = {}
    for name, rows in (("EARNINGS", ev), ("CONTROL(-30 bars)", ctl)):
        a = np.array(rows, float)
        yr, pri, b, pr, af, prix, bx, prx, afx = a.T
        print(f"\n=== {name}  n={len(a)}  ({int(yr.min())}-{int(yr.max())})  2w BEFORE -> PRINT(t-1..t+1) -> 2w AFTER, %"
              f"\n  {'bucket':10}{'n':>7}{'before':>8}{'print':>8}{'prWin':>7}{'prExSPY':>9}{'after':>8}{'afWin':>7}"
              f"{'afExSPY':>9}{'t(afEx)':>8}")
        qe = np.quantile(b, np.linspace(0, 1, NQ + 1))
        qi = np.clip(np.searchsorted(qe, b, side="right") - 1, 0, NQ - 1)
        cells = {}
        buckets = [("UP", b > 0), ("DOWN", b <= 0), ("ALL", b == b)] + [(f"Q{q+1}", qi == q) for q in range(NQ)]
        for lab, m in buckets:
            x = afx[m]
            tt = x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))
            c = dict(n=int(m.sum()), before=b[m].mean() * 100, print=pr[m].mean() * 100, print_win=(pr[m] > 0).mean() * 100,
                     print_ex=prx[m].mean() * 100, after=af[m].mean() * 100, after_win=(af[m] > 0).mean() * 100,
                     after_ex=x.mean() * 100, t_after_ex=tt)
            cells[lab] = {k: round(float(v), 3) for k, v in c.items()}
            print(f"  {lab:10}{c['n']:>7}{c['before']:>8.2f}{c['print']:>8.3f}{c['print_win']:>7.1f}{c['print_ex']:>9.3f}"
                  f"{c['after']:>8.3f}{c['after_win']:>7.1f}{c['after_ex']:>9.3f}{tt:>8.2f}")
        print(f"  corr(before, print)={np.corrcoef(b, pr)[0, 1]:+.4f}  corr(before, after)={np.corrcoef(b, af)[0, 1]:+.4f}"
              f"  corr(print, after)={np.corrcoef(pr, af)[0, 1]:+.4f}")
        if name == "EARNINGS":
            print("  by year, SPY-excess %: UP->print | DOWN->print | UP->after | DOWN->after")
            for y in np.unique(yr):
                u, d = (yr == y) & (b > 0), (yr == y) & (b <= 0)
                print(f"   {int(y)} n={int((yr == y).sum()):>5}  {prx[u].mean()*100:+.2f} | {prx[d].mean()*100:+.2f} | "
                      f"{afx[u].mean()*100:+.2f} | {afx[d].mean()*100:+.2f}")
        qp = np.clip(np.searchsorted(np.quantile(pri, np.linspace(0, 1, NQ + 1)), pri, side="right") - 1, 0, NQ - 1)
        print(f"  -- PRIOR 2w (t-21..t-11) -> BEFORE 2w (t-11..t-1), %\n  {'bucket':10}{'n':>7}{'prior':>8}{'before':>8}"
              f"{'bfWin':>7}{'bfExSPY':>9}{'t(bfEx)':>8}")
        for lab, m in [("UP", pri > 0), ("DOWN", pri <= 0)] + [(f"Q{q+1}", qp == q) for q in range(NQ)]:
            x = bx[m]
            tt = x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))
            cells["prior_" + lab] = dict(n=int(m.sum()), prior=round(pri[m].mean() * 100, 3), before=round(b[m].mean() * 100, 3),
                                         before_ex=round(x.mean() * 100, 3), t=round(float(tt), 2))
            print(f"  {lab:10}{int(m.sum()):>7}{pri[m].mean()*100:>8.2f}{b[m].mean()*100:>8.3f}{(b[m] > 0).mean()*100:>7.1f}"
                  f"{x.mean()*100:>9.3f}{tt:>8.2f}")
        print(f"  corr(prior, before)={np.corrcoef(pri, b)[0, 1]:+.4f}  corr(priorExSPY, beforeExSPY)={np.corrcoef(prix, bx)[0, 1]:+.4f}")
        if name == "EARNINGS":
            print("  by year, before-vs-SPY %: prior UP | prior DOWN")
            for y in np.unique(yr):
                u, d = (yr == y) & (pri > 0), (yr == y) & (pri <= 0)
                print(f"   {int(y)}  {bx[u].mean()*100:+.2f} | {bx[d].mean()*100:+.2f}")
        out[name] = cells
    print("\nJSON " + json.dumps(out))


if __name__ == "__main__":
    main()
