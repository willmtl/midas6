#!/usr/bin/env python3
"""Per-pick stop-loss on the flagship books, from daily closes (same books and price index as rebal_timing_score.py).
A pick that closes `stop` below its entry (fixed) or below its running high since entry (trailing) is sold at that close;
the money sits in cash until the next rebalance. Cost per side x traded weight, at rebalances and at stop exits.
Run: deck-stack exec backend -- python -u pick_stop_score.py"""
import os
import numpy as np, pandas as pd
from rebal_timing_score import books_of, load_px, stats


def simulate_stop(books, px, stop=None, trail=False, cost=0.0):
    days = px.index
    sw = [(int(days.searchsorted(d, side="right")) - 1, w) for d, w in books]
    sw = [(i, w) for i, w in sw if 0 <= i < len(days) - 1]
    eq, v, prev, n_stop = pd.Series(np.nan, index=days), 1.0, {}, 0
    for k, (i0, w) in enumerate(sw):
        i1 = sw[k + 1][0] if k + 1 < len(sw) else len(days) - 1
        if i1 <= i0:
            continue
        v0 = v
        v *= 1 - cost * sum(abs(w.get(t, 0) - prev.get(t, 0)) for t in set(w) | set(prev))
        seg = px.iloc[i0:i1 + 1]
        rel = pd.Series(0.0, index=seg.index)
        for t, wt in w.items():
            if t not in seg or pd.isna(seg[t].iloc[0]):
                rel += wt; continue                       # no price at entry: cash
            p = seg[t].ffill() / seg[t].iloc[0]
            if stop is not None:
                ref = p.cummax() if trail else 1.0
                hit = (p <= ref * (1 - stop)).to_numpy().nonzero()[0]
                if len(hit) and hit[0] < len(p) - 1:      # stopped before the rebalance: freeze at that close, pay the exit
                    j = hit[0]; n_stop += 1
                    p = p.copy(); p.iloc[j:] = p.iloc[j] * (1 - cost)
            rel += wt * p
        eq.iloc[i0:i1 + 1] = v * rel.values
        eq.iloc[i0] = v0                                    # switch-day close is pre-trade: the cost lands in the next day's return (incl. the first entry)
        v, prev = v * float(rel.iloc[-1]), w                # shortcut: next turnover vs the target book, not the post-stop book
    return eq.dropna(), n_stop


if __name__ == "__main__":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
    import django; django.setup()
    books = books_of("flagship_history.json")
    px = load_px(books, books[0][0])
    arms = [("no stop", None, False)] + [(f"fixed -{s:.0%}", s, False) for s in (0.10, 0.15, 0.20, 0.25, 0.30)] + \
           [(f"trailing -{s:.0%}", s, True) for s in (0.15, 0.20, 0.25)]
    print(f"{books[0][0].date()} to {px.index[-1].date()}, daily closes")
    for c in (0.0, 0.0025):
        print(f"\ncost {c * 1e4:.0f} bps per side")
        print(f"{'arm':16}{'stops':>6}{'total':>10}{'CAGR':>8}{'Sharpe':>8}{'DD':>8}{'H1':>9}{'H2':>9}")
        for lab, s, tr in arms:
            eq, n = simulate_stop(books, px, s, tr, c)
            m = stats(eq)
            print(f"{lab:16}{n:>6}{m['total']:>+10.0%}{m['cagr']:>+8.1%}{m['sharpe']:>8.2f}{m['dd']:>8.1%}{m['h1']:>+9.0%}{m['h2']:>+9.0%}")
