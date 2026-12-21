"""Price action on the 4% day playbook (PIT top 100, no hindsight, START=2017): bar patterns at the signal close, the sequence before it,
and the entry day's own bars (known after day 1-3, usable as an early exit). Tails, not means: bad = <= -10%, big = >= +20%, by period."""
import numpy as np, pandas as pd
from mix_pit import BARSP as BARS, play, book, stats  # padded: delisted trades exit at last price, not dropped
from swing_portfolio import sim

P = []
for e, x, rk, t, r, path in play:
    b = BARS[t]; o, h, l, c = (b[k].values for k in ("Open", "High", "Low", "Close"))
    i = b.index.get_loc(e) - 1; rg = h - l + 1e-9; ar = rg[i - 20:i].mean()
    dn = 0
    while c[i - 1 - dn] < c[i - 2 - dn]: dn += 1
    E = o[i + 1]
    P.append(dict(
        r=r, y=b.index[i].year,
        green=c[i] > o[i], hammer=(min(o[i], c[i]) - l[i] >= 2 * abs(c[i] - o[i])) & ((c[i] - l[i]) / rg[i] > .6),
        engulf=(c[i] > o[i]) & (c[i - 1] < o[i - 1]) & (c[i] >= o[i - 1]) & (o[i] <= c[i - 1]),
        inside=(h[i] <= h[i - 1]) & (l[i] >= l[i - 1]), outside=(h[i] > h[i - 1]) & (l[i] < l[i - 1]),
        above_prior_high=c[i] > h[i - 1], gap_down_open=o[i] < l[i - 1], gap_up_open=o[i] > h[i - 1],
        new_20d_low_today=l[i] <= l[i - 20:i].min(), higher_low=l[i] > l[i - 1], wide_bar=rg[i] > 2 * ar,
        prior_nr7=rg[i - 1] <= rg[i - 7:i].min(), upper_wick_big=(h[i] - max(o[i], c[i])) / rg[i] > .4,
        down_streak_3plus=dn >= 3, down_days_10_7plus=(np.diff(c[i - 10:i]) < 0).sum() >= 7,
        lower_lows_3=(l[i - 1] < l[i - 2]) & (l[i - 2] < l[i - 3]) & (l[i - 3] < l[i - 4]),
        low_52w_last5=l[i - 5:i + 1].min() <= l[i - 251:i - 5].min(), near_20d_low=c[i] / l[i - 20:i + 1].min() - 1 < .06,
        retest_double_bottom=(l[i - 20:i + 1].min() / l[i - 60:i - 10].min() - 1 > -.03) & (l[i - 20:i + 1].min() / l[i - 60:i - 10].min() - 1 < .03),
        entry_gap_up=E > c[i], entry_gap_up_2pct=E > 1.02 * c[i], entry_gap_down=E < c[i],
        d1_green=c[i + 1] > E, d1_close_below_signal_low=c[i + 1] < l[i], d1_close_down_3=c[i + 1] < .97 * E,
        d1_close_above_signal_high=c[i + 1] > h[i], d3_below_entry=c[i + 3] < E, d3_up_5=c[i + 3] > 1.05 * E))
P = pd.DataFrame(P)
P["per"] = pd.cut(P.y, [0, 2019, 2023, 9999], labels=["2017-19", "2020-23", "2024+"])


def cell(g):
    return f"{len(g):3} {100 * (g.r <= -.1).mean():3.0f}/{100 * (g.r >= .199).mean():3.0f} {100 * g.r.median():+4.0f}" if len(g) else f"{'-':>15}"


def early(k, cond):
    """exit at day k's close when cond(c, E, ...) holds and the trade is still open (target not hit yet)"""
    out = []
    for e, x, rk, t, r, path in play:
        b = BARS[t]; i = b.index.get_loc(e) - 1
        if len(path) > k and cond(b, i):
            c = b.Close.values; out.append((e, b.index[i + k], rk, t, c[i + k] / b.Open.values[i + 1] - 1, path.iloc[:k]))
        else:
            out.append((e, x, rk, t, r, path))
    return out


if __name__ == "__main__":
    print(f"{len(P)} trades. cell = n bad%/big% median%; pattern TRUE vs FALSE, by period")
    print(f"{'':28} {'2017-19 true':16}{'2020-23 true':16}{'2024+ true':16}|  {'2017-19 false':16}{'2020-23 false':16}{'2024+ false':16}")
    for f in [k for k in P if P[k].dtype == bool]:
        print(f"{f:28} " + "".join(f"{cell(P[(P[f] == v) & (P.per == p)]):16}" for v in (True, False) for p in P.per.cat.categories).replace(" " * 16 + "|", "|"))
    B = {N: (1 + book(N)).cumprod() for N in (10, 20)}
    o_ = lambda b, i: b.Open.values[i + 1]
    EX = {"none (base)": play,
          "d1 close below signal low": early(1, lambda b, i: b.Close.values[i + 1] < b.Low.values[i]),
          "d1 close down 3%": early(1, lambda b, i: b.Close.values[i + 1] < .97 * o_(b, i)),
          "d3 close below entry": early(3, lambda b, i: b.Close.values[i + 3] < o_(b, i)),
          "d5 close below entry": early(5, lambda b, i: b.Close.values[i + 5] < o_(b, i)),
          "d5 close down 5%": early(5, lambda b, i: b.Close.values[i + 5] < .95 * o_(b, i)),
          "d10 close below entry": early(10, lambda b, i: b.Close.values[i + 10] < o_(b, i))}
    per = lambda r: " | ".join(stats(r[a:z]) for a, z in (("2018", None), ("2018", "2019"), ("2020", "2023"), ("2024", None)))
    print("\nearly exits: trade tails 2017-19 / 2020-23 / 2024+, then mix N=10 2018+ | 2018-19 | 2020-23 | 2024+")
    for lab, tr in EX.items():
        R = pd.DataFrame({"r": [q[4] for q in tr], "y": [q[0].year for q in tr]})
        s = "".join(f"{cell(R[(R.y >= a) & (R.y <= z)]):16}" for a, z in ((2017, 2019), (2020, 2023), (2024, 9999)))
        for N, mb in B.items():
            eq = sim(tr, 10, .002, mb.index.to_series(), mb, True)[3].pct_change().fillna(0)
            print(f"{lab:28} {s if N == 10 else '':48} PIT{N}: {per(eq)}")
