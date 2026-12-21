"""Follow-ups to price_action.py on the no-hindsight mix (PIT 100 playbook, idle cash in the PIT top 10/20 book, N=10, 2018+):
washout signal bar (red, new low, no reclaim of the prior high, gap-down open) as a filter or as entry priority,
and confirmation entries at the day-1 close."""
import pandas as pd
from price_action import P, cell, play, BARS, book, stats
from swing_portfolio import sim

P["wash"] = (~P.green).astype(int) + (~P.higher_low) + (~P.above_prior_high) + P.gap_down_open
per = lambda r: f"{stats(r)} | {stats(r[:'2019'])} | {stats(r['2020':'2023'])} | {stats(r['2024':])}"
B = {N: (1 + book(N)).cumprod() for N in (10, 20)}


def d1(only_green, j=0):
    """enter at the close of day j+1 (j=-1: the signal close) instead of the day-1 open (only if day 1 closed green), same +20% / 21d bracket from there"""
    out = []
    for e, x, rk, t, r, path in play:
        b = BARS[t]; o, h, l, c = (b[k].values for k in ("Open", "High", "Low", "Close")); i = b.index.get_loc(e) + j
        if (only_green and c[i - j] <= o[i - j]) or i + 21 >= len(b):
            continue
        E = c[i]; up = (h[i + 1:i + 22] >= E * 1.2).nonzero()[0]
        n = up[0] + 1 if up.size else 21
        r2 = max(.2, o[i + n] / E - 1) if up.size else c[i + n] / E - 1
        out.append((b.index[i + 1], b.index[i + n], rk, t, r2, pd.Series(c[i + 1:i + n + 1] / E, b.index[i + 1:i + n + 1])))
    return sorted(out, key=lambda q: q[0])


if __name__ == "__main__":
    for k in range(5):
        g = P[P.wash == k]; print(f"wash={k}: " + "  ".join(f"{p} {cell(g[g.per == p])}" for p in ("2017-19", "2020-23", "2024+")))
    EX = {"base": play, **{f"wash >= {k}": [q for q, w in zip(play, P.wash) if w >= k] for k in (1, 2, 3)},
          "priority: higher wash first": [(e, x, -w, t, r, p) for (e, x, _, t, r, p), w in zip(play, P.wash)],
          "enter signal close": d1(False, -1), "enter day-1 close (all)": d1(False), "enter day-2 close": d1(False, 1), "enter day-3 close": d1(False, 2), "enter day-1 close if day 1 green": d1(True)}
    for lab, tr in EX.items():
        R = pd.DataFrame({"r": [q[4] for q in tr], "y": [q[0].year for q in tr]})
        s = " ".join(f"{cell(R[(R.y >= a) & (R.y <= z)]):14}" for a, z in ((2017, 2019), (2020, 2023), (2024, 9999)))
        for N, mb in B.items():
            eq = sim(tr, 10, .002, mb.index.to_series(), mb, True)[3].pct_change().fillna(0)
            print(f"{lab:32} {s if N == 10 else '':46} PIT{N}: {per(eq)}")
