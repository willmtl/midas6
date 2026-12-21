"""Buying during the 4% day at +2% / +3% intraday (limit at prior close x 1.02 / 1.03, or the open if it gaps above), as the user trades it.
Setup known before the day: yesterday was a WATCH (2nd dip divergence, RSI <= 35 / 30, drop band). Taken whether or not the day then
closes +4% with RSI back above 35 (false starts count). RSI first < 25 stays a next-open buy. +20% target, 21d, no stop;
mix N=5 with idle cash in the momentum book. 2013+ | 2013-19 | 2020+."""
import numpy as np, pandas as pd
from mix_beta import U, px, trades
from mix_gate import cal, mb, f
from mag7 import stats
from swing_portfolio import sim
from swing_scanner import div2, rsi, within


def intraday(x, only_signals=False, bail=False):
    """bail: a WATCH day that isn't a 4% day signal by the close is sold at that close"""
    sig = {(q[3], q[0]) for q in trades(21)}   # actual 4% day signals, keyed by next-open entry date
    tr = [q for q in trades(21) if q[2] == -2]   # RSI first < 25 (rank -2) unchanged
    for t in U:
        b = px[t].dropna()
        o, h, c, C = b.Open.values, b.High.values, b.Close.values, b.Close
        rs = rsi(C)
        dd = c / C.rolling(252, min_periods=1).max().values - 1
        d35, d30 = div2(c, rs, 35, 5, 30), div2(c, rs, 30, 5, 30)
        watch = (dd <= -.2) & (dd > -.5) & np.where(dd > -.4, within(d35, 10) & (rs <= 35), within(d30, 10) & (rs <= 30))
        for i in np.flatnonzero(watch[:-1]) + 1:
            lim = c[i - 1] * (1 + x)
            if b.index[i].year < 2013 or i + 22 > len(b) or (x >= 0 and h[i] < lim):
                continue
            ok = (t, b.index[i + 1]) in sig
            if only_signals and not ok:
                continue
            e = c[i] if x < 0 else max(o[i], lim)
            if bail and not ok:
                tr.append((b.index[i], b.index[i], 0, t, c[i] / e - 1, pd.Series([c[i] / e], b.index[i:i + 1])))
                continue
            hit = np.flatnonzero(h[i + 1:i + 22] >= e * 1.2)
            n = hit[0] + 1 if hit.size else 21
            r = max(.2, o[i + n] / e - 1) if hit.size else c[i + 21] / e - 1
            tr.append((b.index[i], b.index[i + n], 0, t, r, pd.Series(c[i:i + n + 1] / e, b.index[i:i + n + 1])))
    return sorted(tr, key=lambda q: q[0])


if __name__ == "__main__":
    print(f"{'':44} trades (rebound rules): n mean win worst 2013-19 | 2020+        mix N=5: 2013+ | 2013-19 | 2020+")
    for lab, T in [("base: buy next open after the 4% close", trades(21))] + \
                  [(f"buy at +{x:.0%} intraday, only days that closed 4%", intraday(x, True)) for x in (.02, .03)] + \
                  [(f"buy at +{x:.0%} intraday, every WATCH day (real)", intraday(x)) for x in (.02, .03)] + \
                  [(f"buy at +{x:.0%}, sell at close if no 4% signal", intraday(x, bail=True)) for x in (.02, .03)] + \
                  [("buy at the 4% day close (15:50)", intraday(-1, True))]:
        r = pd.Series([q[4] for q in T if q[2] != -2], [q[0] for q in T if q[2] != -2])
        e = sim(T, 5, .002, cal, mb, True)[3].pct_change().fillna(0)
        print(f"{lab:44} {f(r[:'2019'])} | {f(r['2020':])}   {stats(e)} | {stats(e[:'2019'])} | {stats(e['2020':])}")


def scalp(x=.01, keep=.03, out=None, sig_only=False):
    """buy at +x intraday after a WATCH day; keep as a 21d trade if the day closes >= +keep (sig_only: only if it is a 4% day signal),
    else sell at the close, or at +out if the high reached it (shortcut: daily bars can't tell if +out came after the fill, optimistic)"""
    sig = {(q[3], q[0]) for q in trades(21)}
    tr = [q for q in trades(21) if q[2] == -2]
    for t in U:
        b = px[t].dropna()
        o, h, c, C = b.Open.values, b.High.values, b.Close.values, b.Close
        rs = rsi(C)
        dd = c / C.rolling(252, min_periods=1).max().values - 1
        d35, d30 = div2(c, rs, 35, 5, 30), div2(c, rs, 30, 5, 30)
        watch = (dd <= -.2) & (dd > -.5) & np.where(dd > -.4, within(d35, 10) & (rs <= 35), within(d30, 10) & (rs <= 30))
        for i in np.flatnonzero(watch[:-1]) + 1:
            lim = c[i - 1] * (1 + x)
            if b.index[i].year < 2013 or i + 22 > len(b) or h[i] < lim:
                continue
            e = max(o[i], lim)
            if not ((t, b.index[i + 1]) in sig if sig_only else c[i] >= c[i - 1] * (1 + keep)):
                xp = c[i - 1] * (1 + out) if out and h[i] >= c[i - 1] * (1 + out) and o[i] < c[i - 1] * (1 + out) else c[i]
                tr.append((b.index[i], b.index[i], 1, t, xp / e - 1, pd.Series([c[i] / e], b.index[i:i + 1])))
                continue
            hit = np.flatnonzero(h[i + 1:i + 22] >= e * 1.2)
            n = hit[0] + 1 if hit.size else 21
            r = max(.2, o[i + n] / e - 1) if hit.size else c[i + 21] / e - 1
            tr.append((b.index[i], b.index[i + n], 0, t, r, pd.Series(c[i:i + n + 1] / e, b.index[i:i + n + 1])))
    return sorted(tr, key=lambda q: q[0])
