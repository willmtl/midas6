"""Wheel batch 7 on the final QQQ wheel (batch 6's patched wheel, mid fills, 2020-03 to 2026-12). New ideas only; the
rest of the user's list was already tested (see RESEARCH_LOG).
  3 split    calls: a share of the lots at a second, farther strike (0.25 delta) or left uncovered, the rest at 0.50;
             partial call-aways keep the far lots' shares for the next cycle.
  4 tmr      put delta recomputed at the next session's open (today's spot and IV, T minus the overnight gap) before
             picking the 0.20 strike; matters before weekends and holidays.
  7 partial  wing (put spread) on only a share h of the put lots, leverage raised so the loss at a QQQ gap of -X% below
             the strike equals the base's (lev 1, no wing).
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore -m engine.experiments.wheel_ideas_batch7 [tests]
"""
import sys

import numpy as np
import pandas as pd

from engine import vol
from engine.experiments import wheel as WH
from engine.experiments import wheel_ideas_batch6 as B6

SRC = B6.SRC
REP = [
    ('''            elif short["right"] == "C" and S[d] > k:''',
     '''            elif short["right"] == "C" and "k3" in short:
                a, b = S[d] > k, S[d] > short["k3"]; m = n * a + short["n3"] * b
                cash += (k * n * a + short["k3"] * short["n3"] * b) * 100; sh -= 100 * m; xp = xp and not m
                if m: log.append((d, "called away" if not sh else "partial"))
            elif short["right"] == "C" and S[d] > k:'''),
    ("row = choose6(right, basis, badj, lastP, t.surface(f, right, bt.rate[f]), dl,",
     "row = choose6(right, basis, badj, lastP, tmr(t.surface(f, right, bt.rate[f]), right, f, sess, bt.rate[f]), dl,"),
    ('''                        if right == "C" and XCS:''',
     '''                        if right == "C" and SPLIT and n >= 2:
                            short, c_ = split(t, bt, f, row, short, fill); cash += c_
                        if right == "C" and XCS:'''),
    ("* 100 * n; long = dict(strike=w.strike, n=n,", "* 100 * round(n * HF); long = dict(strike=w.strike, n=round(n * HF),"),
    ("+ sum(hval(t, d, h) for h in hz)\n",
     "+ sum(hval(t, d, h) for h in hz) - (max(S[d] - short['k3'], 0) * 100 * short['n3'] if short and 'k3' in short else 0)\n"),
]
for a, b in REP:
    assert SRC.count(a) == 1, a
    SRC = SRC.replace(a, b)
exec(SRC, WH.__dict__)
TMRLOG = []


def split(t, bt, f, row, short, fill):
    """Move a share of the call lots to the strike nearest the far delta (None: leave them uncovered)."""
    fr, dl = WH.SPLIT; n = short["n"]; m = int(round(n * fr))
    px = lambda r: r.bid + fill * (r.ask - r.bid)
    if dl is None:
        return short | dict(n=n - m, k3=1e9, n3=0), -px(row) * 100 * m
    g = t.surface(f, "C", bt.rate[f]); g = g[(g.expiration == row.expiration) & (g.strike > row.strike)]
    if not len(g):
        return short, 0
    w = g.iloc[(g.delta - dl).abs().argmin()]
    return short | dict(n=n - m, k3=w.strike, n3=m), (px(w) - px(row)) * 100 * m


def tmr(surf, right, f, sess, rate):
    if not WH.TMR or right != "P" or surf is None:
        return surf
    j = sess.index(f)
    if j + 1 >= len(sess):
        return surf
    gap = ((sess[j + 1] - f).days * 24 - 6.5) * 3600 / vol.YEAR_SECONDS      # f's 16:00 close to the next 09:30 open
    if WH.TMR == "gap" and (sess[j + 1] - f).days <= 1:
        return surf
    g = surf.copy(); T = (g["T"] - gap).clip(lower=1e-4)
    g["delta"] = vol.bs_delta(g.spot, g.strike, T, g["iv"], "P", rate)
    old, new = surf.iloc[(surf.delta.abs() - 0.20).abs().argmin()], g.iloc[(g.delta.abs() - 0.20).abs().argmin()]
    TMRLOG.append(dict(f=f, days=(sess[j + 1] - f).days, k0=old.strike, k1=new.strike, spot=old.spot))
    return g


EXTRA = dict(SPLIT=None, TMR=None, HF=1.0)


def run(bt, name, **kw):
    return B6.run(bt, name, **(EXTRA | kw))


def main():
    what = sys.argv[1:] or ["split", "tmr", "partial"]
    B6.PICK = WH.pick = B6.tied(lambda a, b: a if B6.spread(a) <= B6.spread(b) else b)
    bt = B6.Backtest(B6.dataclasses.replace(B6.Config(), universe=("SPY", "QQQ")), "2020-03-02")
    B6.BLK = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
    WH.__dict__.update(choose6=B6.choose, wsel=B6.wsel, xcs=B6.xcs, hedge=B6.hedge, hval=B6.hval, hexit=B6.hexit,
                       split=split, tmr=tmr, **B6.FLAGS, **EXTRA)
    print(f"{'run':36s} {'CAGR':>6s} {'Shp':>5s} {'DD':>7s} {'20-22':>6s} {'23+':>6s} {'2022':>6s} {'2024':>6s}")
    run(bt, "base")
    if "split" in what:
        print("-- 3 split calls (rest at 0.50 delta)")
        for fr in (0.25, 0.5, 0.75):
            for dl in (0.25, 0.10, None):
                _, l = run(bt, f"{fr:.0%} of lots {'uncovered' if dl is None else f'at {dl:.2f}'}", SPLIT=(fr, dl))
                print(f"    partial call-aways {sum(a[1] == 'partial' for a in l)}")
        run(bt, "all at 0.25", SPLIT=(1.0, 0.25))
    if "tmr" in what:
        print("-- 4 tomorrow-open delta for puts")
        for m in ("all", "gap"):
            TMRLOG.clear(); run(bt, f"tomorrow delta ({m})", TMR=m)
            g = pd.DataFrame(TMRLOG); ch = g[g.k0 != g.k1]
            print(f"    {len(g)} puts, strike changed {len(ch)} ({(ch.days > 1).sum()} before a weekend/holiday), "
                  f"mean shift {((ch.k1 - ch.k0) / ch.spot).mean() * 100:+.2f}% of spot")
    if "partial" in what:
        print("-- 7 wing on a share h of the lots, leverage matched on the loss at a -X% gap below the strike")
        on = pd.Series(True, bt.t["QQQ"].close.index)
        for w in (0.03, 0.05):
            for X in (0.10, 0.20):
                for h in (0.25, 0.5, 0.75, 1.0):
                    lev = X / ((1 - h) * X + h * w)
                    run(bt, f"wing -{w:.0%} on {h:.0%}, -{X:.0%} lev {lev:.2f}", wing=(w, on), HF=h, lev=lev)
        for lev in (1.25, 1.5):
            run(bt, f"plain lev {lev}", lev=lev)


if __name__ == "__main__":
    main()
