"""Intraday price action (Polygon 5-min bars) on the no-hindsight playbook (PIT top 100, START=2017; mix = PIT top 10/20 book, N=10, 2018+).
1) signal-day features known by 15:50: when the low came, bounce off the low, last-hour / first-30-min move, close vs VWAP,
   volume share of the last hour and first 30 min. Quintile tails (bad <= -10% / big >= +20%) by period.
2) entry-day alternatives to the open: 10:00, opening-range (30 min) breakout, first close above VWAP, -2% dip limit, 15:55;
   then the same +20% / 21-session bracket. Intraday prices are raw, so each entry is scaled to the adjusted daily open."""
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
from engine import data
from price_action2 import B, per, play, BARS, cell
from swing_portfolio import sim

ev = [(t, BARS[t].index[BARS[t].index.get_loc(e) - 1], e) for e, x, rk, t, r, _ in play]
with ThreadPoolExecutor(8) as ex:
    S = list(ex.map(lambda q: data.bars_5m(q[0], f"{q[1]:%Y-%m-%d}"), ev))
    D = list(ex.map(lambda q: data.bars_5m(q[0], f"{q[2]:%Y-%m-%d}"), ev))

F = []
for (t, sd, e), s, (_, _, _, _, r, _) in zip(ev, S, play):
    f = dict(y=e.year, r=r)
    if len(s) >= 70:
        s = s.iloc[:-1]                                    # known at 15:50: drop the 15:55 bar
        o, h, l, c, v = (s[k].values for k in ("open", "high", "low", "close", "volume"))
        vw = np.cumsum(v * (h + l + c) / 3) / np.cumsum(v)
        k = l.argmin()
        f.update(low_hour=s.index[k].hour + s.index[k].minute / 60, off_low=c[-1] / l.min() - 1, last_hour=c[-1] / c[-13] - 1,
                 first30=c[5] / o[0] - 1, vs_vwap=c[-1] / vw[-1] - 1, vol_last_hour=v[-12:].sum() / v.sum(), vol_first30=v[:6].sum() / v.sum(),
                 close_in_range=(c[-1] - l.min()) / (h.max() - l.min() + 1e-9))
    F.append(f)
F = pd.DataFrame(F)
F["per"] = pd.cut(F.y, [0, 2019, 2023, 9999], labels=["2017-19", "2020-23", "2024+"])


def entry(d, how):
    """index of the 5-min bar and raw price of the entry on day 1, or None (no fill)"""
    if len(d) < 70:
        return None
    o, h, l, c, v = (d[k].values for k in ("open", "high", "low", "close", "volume"))
    if how == "10:00":
        return 5, c[5]
    if how == "15:55":
        return len(d) - 1, c[-1]
    if how == "ORB30":
        k = np.flatnonzero(h[6:] > h[:6].max())
        return (k[0] + 6, max(h[:6].max(), o[k[0] + 6])) if k.size else None
    if how == "VWAP":
        vw = np.cumsum(v * (h + l + c) / 3) / np.cumsum(v)
        k = np.flatnonzero((c[6:] > vw[6:]) & (c[5:-1] <= vw[5:-1]))
        return (k[0] + 6, c[k[0] + 6]) if k.size else None
    if how == "dip 2%":
        k = np.flatnonzero(l <= o[0] * .98)
        return (k[0], min(o[0] * .98, o[k[0]])) if k.size else None


def trades(how):
    out = []
    for (t, sd, e), d, (_, _, rk, _, _, _) in zip(ev, D, play):
        q = entry(d, how)
        b = BARS[t]; s = b.index.get_loc(e)
        if q is None or s + 21 > len(b):
            continue
        k, p = q
        E = b.Open.values[s] * p / d.open.values[0]          # raw -> adjusted via the day-1 open
        hi_after = d.high.values[k + 1:].max() * b.Open.values[s] / d.open.values[0] if k + 1 < len(d) else 0
        hh, oo, cc = b.High.values, b.Open.values, b.Close.values
        if hi_after >= E * 1.2:
            n, r = s, .2
        else:
            up = np.flatnonzero(hh[s + 1:s + 21] >= E * 1.2)
            n = s + 1 + up[0] if up.size else s + 20
            r = max(.2, oo[n] / E - 1) if up.size else cc[n] / E - 1
        out.append((e, b.index[n], rk, t, r, pd.Series(cc[s:n + 1] / E, b.index[s:n + 1])))
    return out


if __name__ == "__main__":
    print(f"{F.low_hour.notna().sum()} of {len(F)} signal days with 5-min bars; quintile cells: n bad/big median, 2017-19 | 2020-23 | 2024+")
    for f in ["low_hour", "off_low", "last_hour", "first30", "vs_vwap", "vol_last_hour", "vol_first30", "close_in_range"]:
        G = F.dropna(subset=[f]); q = G.loc[G.y <= 2023, f].quantile([.2, .4, .6, .8]).values; G = G.assign(b=np.searchsorted(q, G[f].values))
        print(f"{f:15} edges {' '.join(f'{x:+.3g}' for x in q)}")
        for k in range(5):
            print(f"   q{k + 1}  " + " | ".join(cell(G[(G.b == k) & (G.per == p)]) for p in ("2017-19", "2020-23", "2024+")))
    print("\nentry on day 1 (then +20% / 21 sessions): trade cells, then mix N=10 2018+ | 2018-19 | 2020-23 | 2024+")
    for how in ["open", "10:00", "ORB30", "VWAP", "dip 2%", "15:55"]:
        tr = trades(how) if how != "open" else [q for q, d in zip(play, D) if len(d) >= 70]
        R = pd.DataFrame({"r": [q[4] for q in tr], "y": [q[0].year for q in tr]})
        s = " ".join(f"{cell(R[(R.y >= a) & (R.y <= z)]):14}" for a, z in ((2017, 2019), (2020, 2023), (2024, 9999)))
        for N, mb in B.items():
            eq = sim(sorted(tr, key=lambda q: q[0]), 10, .002, mb.index.to_series(), mb, True)[3].pct_change().fillna(0)
            print(f"{how:8} {s if N == 10 else '':46} PIT{N}: {per(eq)}")
