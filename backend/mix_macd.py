"""RSI < 35, then MACD (12/26/9) turns green (crosses its signal) within 5 sessions, with a +4% close-to-close day in the last 4.
Buy the next open, +20% / 21d / no stop, mix N=5 with idle cash in the momentum book, ST list 2013+. vs the 4% day playbook."""
import numpy as np, pandas as pd
from exits import bracket, days
from mag7 import stats
from mix_beta import U, px, trades
from mix_gate import cal, mb
from swing_portfolio import sim
from swing_scanner import rsi


def macd_trades(L=35, w=5, k=4, day=.04, drop=0, fs=(12, 26, 9), ddw=252, so=None, H=21, at_close=False, bars=None, live=None, start=2013):
    """fs: MACD fast/slow/signal; ddw: drop vs the ddw-session high; so=(n, lo, hi): the stock's n-session Sortino at the signal within [lo, hi];
    at_close: buy at the signal day's close (15:50 proxy) instead of the next open;
    bars: {ticker: OHLC frame} (default: the ST list); live(t, date): universe membership at the signal"""
    tr = []
    for t, b in (bars or {t: px[t].dropna() for t in U}).items():
        o, h, l, c = (b[x].values for x in ("Open", "High", "Low", "Close"))
        C = b.Close
        m = C.ewm(span=fs[0], adjust=False).mean() - C.ewm(span=fs[1], adjust=False).mean()
        g = (m > m.ewm(span=fs[2], adjust=False).mean()).values
        rs = pd.Series(rsi(C)).rolling(w + 1, min_periods=1).min().values
        big = pd.Series(C.pct_change().values).rolling(k, min_periods=1).max().values
        dd = c / C.rolling(ddw, min_periods=1).max().values - 1
        sig = g & ~np.r_[True, g[:-1]] & (rs < L) & (big >= day) & (pd.Series(dd).rolling(w + 1, min_periods=1).min().values <= drop)
        if so:
            r = C.pct_change()
            x = (r.rolling(so[0]).mean() / r.clip(upper=0).pow(2).rolling(so[0]).mean().pow(.5) * 252 ** .5).values
            sig &= (x >= so[1]) & (x <= so[2])
        for i in np.flatnonzero(sig):
            if b.index[i].year >= start and i + H + 1 <= len(b) and (live is None or live(t, b.index[i])):
                if at_close:
                    hit = np.flatnonzero(h[i + 1:i + H + 1] >= c[i] * 1.2)
                    n = hit[0] + 1 if hit.size else H
                    r = max(.2, o[i + n] / c[i] - 1) if hit.size else c[i + H] / c[i] - 1
                    tr.append((b.index[i], b.index[i + n], 0, t, r, pd.Series(c[i:i + n + 1] / c[i], b.index[i:i + n + 1])))
                    continue
                n = days(o, h, l, i, H, .2, -9)
                tr.append((b.index[i + 1], b.index[i + n], 0, t, bracket(o, h, l, c, i, H, .2, -9), pd.Series(c[i + 1:i + n + 1] / o[i + 1], b.index[i + 1:i + n + 1])))
    return sorted(tr, key=lambda q: q[0])


if __name__ == "__main__":
    f = lambda T: f"{len(T) / 13.9:4.0f}/yr mean {100 * np.mean([q[4] for q in T]):5.1f}% win {100 * np.mean([q[4] > 0 for q in T]):3.0f}%"
    print(f"{'':44} {'trades':28} mix N=5 2013+ | 2013-19 | 2020+")
    for lab, T in [("4% day playbook (base)", trades(21))] + [(f"RSI<35, MACD green <=5d, 4% day <=4d, drop {d:.0%}", macd_trades(drop=d)) for d in (0, -.1, -.2)] \
            + [("same, RSI<30, drop -20%", macd_trades(30, drop=-.2)), ("same, no 4% day, drop -20%", macd_trades(day=-1, drop=-.2)),
               ("MACD green <=6d, 4% day <=6d, drop -20%", macd_trades(w=6, k=6, drop=-.2))]:
        e = sim(T, 5, .002, cal, mb, True)[3].pct_change().fillna(0)
        print(f"{lab:44} {f(T)}  {stats(e)} | {stats(e[:'2019'])} | {stats(e['2020':])}")
