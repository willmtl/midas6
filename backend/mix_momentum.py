"""Can intraday momentum tell a real 4% day from a false start? WATCH days (2nd dip set up, 2017+, Polygon 5-min bars) where the
stock trades +x% over the prior close. Buy at the close of the first 5-min bar that is >= +x% AND passes the momentum check
(above session VWAP, volume pace vs its 20d average, QQQ up on the day, not before a time). Keep as a 21d trade (+20% target,
no stop) if the day closes >= +3%, else sell at the close. Mix N=5 with idle cash in the momentum book. 2017-19 | 2020+."""
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
from engine import data
from mag7 import stats
from mix_beta import U, px, trades
from mix_gate import cal, mb
from swing_portfolio import sim
from swing_scanner import div2, rsi, within

KEEP = .03
ev = []
for t in U:
    b = px[t].dropna()
    c, C, v = b.Close.values, b.Close, b.Volume.values
    rs = rsi(C)
    dd = c / C.rolling(252, min_periods=1).max().values - 1
    d35, d30 = div2(c, rs, 35, 5, 30), div2(c, rs, 30, 5, 30)
    watch = (dd <= -.2) & (dd > -.5) & np.where(dd > -.4, within(d35, 10) & (rs <= 35), within(d30, 10) & (rs <= 30))
    v20 = pd.Series(v).rolling(20).mean().shift().values
    for i in np.flatnonzero(watch[:-1]) + 1:
        if b.index[i].year >= 2017 and i + 22 <= len(b) and b.High.values[i] >= c[i - 1] * 1.01:
            ev.append((t, i, b.index[i]))
print("WATCH days touching +1%:", len(ev))
with ThreadPoolExecutor(8) as ex:
    B = dict(zip([(t, d) for t, _, d in ev], ex.map(lambda q: data.bars_5m(q[0], f"{q[2]:%Y-%m-%d}"), ev)))
    QB = dict(zip(sorted({d for *_, d in ev}), ex.map(lambda d: data.bars_5m("QQQ", f"{d:%Y-%m-%d}"), sorted({d for *_, d in ev}))))


def feats(t, i, d):
    """per 5-min bar: return vs prior close, above VWAP, volume pace, QQQ return on the day (all in daily adjusted terms)"""
    b, m = px[t].dropna(), B[(t, d)]
    if len(m) < 20:
        return None
    k = b.Open.values[i] / m.open.iloc[0]                  # raw -> adjusted price factor
    pc = b.Close.values[i - 1]
    cl = m.close * k
    vw = (m[["high", "low", "close"]].mean(axis=1) * m.volume).cumsum() / m.volume.cumsum() * k
    pace = (m.volume / k).cumsum() / (pd.Series(b.Volume.values).rolling(20).mean().values[i - 1] * np.arange(1, len(m) + 1) / 78)
    q = QB[d]
    qr = (q.close / q.open.iloc[0] - 1).reindex(m.index).ffill() if len(q) else pd.Series(0., m.index)
    return pd.DataFrame(dict(r=cl / pc - 1, lo=m.low * k, vwap=cl > vw, pace=pace, qqq=qr, hm=m.index.hour * 100 + m.index.minute), m.index), pc, cl


R = {}
for t, i, d in ev:
    f = feats(t, i, d)
    if f is not None:
        R[(t, i, d)] = f


def run(x, cond, stop=None):
    """stop: sell the same day at -stop from the entry (5-min lows), or "vwap": at the first 5-min close below VWAP"""
    tr = [q for q in trades(21) if q[2] == -2 and q[0].year >= 2017]
    for (t, i, d), (F, pc, cl) in R.items():
        ok = (F.r >= x) & cond(F)
        if not ok.any():
            continue
        j = ok.idxmax()
        e = cl[j]
        b = px[t].dropna()
        o, h, c = b.Open.values, b.High.values, b.Close.values
        A = F[F.index > j]
        out = (~A.vwap) if stop == "vwap" else A.lo <= e * (1 - stop) if stop else A.r < -9
        if out.any():
            q = out.idxmax()
            r = cl[q] / e - 1 if stop == "vwap" else -stop
            tr.append((b.index[i], b.index[i], 1, t, r, pd.Series([1 + r], b.index[i:i + 1])))
            continue
        if c[i] < pc * (1 + KEEP):
            tr.append((b.index[i], b.index[i], 1, t, c[i] / e - 1, pd.Series([c[i] / e], b.index[i:i + 1])))
            continue
        hit = np.flatnonzero(h[i + 1:i + 22] >= e * 1.2)
        n = hit[0] + 1 if hit.size else 21
        r = max(.2, o[i + n] / e - 1) if hit.size else c[i + 21] / e - 1
        tr.append((b.index[i], b.index[i + n], 0, t, r, pd.Series(c[i:i + n + 1] / e, b.index[i:i + n + 1])))
    return sorted(tr, key=lambda q: q[0])


C2 = {"none": lambda F: F.r > -9,
      "above VWAP": lambda F: F.vwap,
      "volume pace >= 1.5x": lambda F: F.pace >= 1.5,
      "QQQ up": lambda F: F.qqq > 0,
      "VWAP + pace 1.5x": lambda F: F.vwap & (F.pace >= 1.5),
      "VWAP + pace 1.5x + QQQ up": lambda F: F.vwap & (F.pace >= 1.5) & (F.qqq > 0),
      "VWAP + pace 2x": lambda F: F.vwap & (F.pace >= 2),
      "VWAP + pace 1.5x, from 10:00": lambda F: F.vwap & (F.pace >= 1.5) & (F.hm >= 1000),
      "VWAP + pace 1.5x, from 14:00": lambda F: F.vwap & (F.pace >= 1.5) & (F.hm >= 1400),
      "from 15:00 (no momentum check)": lambda F: F.hm >= 1500}
if __name__ == "__main__":
    c17 = cal["2017":]
    base = [q for q in trades(21) if q[0].year >= 2017]
    e = sim(base, 5, .002, c17, mb, True)[3].pct_change().fillna(0)
    print(f"{'base: next open after the 4% close':40} {'':40} {stats(e)} | {stats(e[:'2019'])} | {stats(e['2020':])}")
    print(f"{'':40} buys/yr, kept %, same-day mean, kept mean        mix N=5: 2017+ | 2017-19 | 2020+")
    for x in (.01, .02):
        for lab, cond in C2.items():
            T = run(x, cond)
            s = np.array([q[4] for q in T if q[2] == 1])
            k = np.array([q[4] for q in T if q[2] == 0])
            e = sim(T, 5, .002, c17, mb, True)[3].pct_change().fillna(0)
            print(f"+{x:.0%} {lab:35} {(len(s) + len(k)) / 9.9:4.0f} {100 * len(k) / max(1, len(s) + len(k)):3.0f}% {100 * s.mean() - .2:+5.2f}% {100 * k.mean():5.1f}%   "
                  f"{stats(e)} | {stats(e[:'2019'])} | {stats(e['2020':])}")
    print("same-day stop after the buy (stopped = sold that day, no keep)")
    for x, lab in ((.01, "VWAP + pace 2x"), (.02, "VWAP + pace 1.5x, from 10:00"), (.02, "none")):
        for stop in (.005, .01, .02, "vwap"):
            T = run(x, C2[lab], stop)
            s = np.array([q[4] for q in T if q[2] == 1])
            k = np.array([q[4] for q in T if q[2] == 0])
            e = sim(T, 5, .002, c17, mb, True)[3].pct_change().fillna(0)
            print(f"+{x:.0%} {lab:29} stop {stop!s:5} {(len(s) + len(k)) / 9.9:4.0f} {100 * len(k) / max(1, len(s) + len(k)):3.0f}% {100 * s.mean() - .2:+5.2f}% {100 * k.mean():5.1f}%   "
                  f"{stats(e)} | {stats(e[:'2019'])} | {stats(e['2020':])}")
