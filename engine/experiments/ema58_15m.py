"""EMA 5/8 crossover on 15m index ETFs (video RqrE532m-MY, "simple EMA crossover, hundreds of trades over 5 years"), 2026-12-23.
Claim (S&P 500 15m, 2020-2025, long only, 2% risk a trade): base 22.5%/yr DD 35%; entries only in the first 2 hours: 46%/yr, DD 22%,
win 55%, beats buy & hold. Rules: EMA5 crosses above EMA8 at a bar's close, buy the next open, stop = lowest low of the last 10 bars,
target 1:1, held to stop or target (overnight allowed; variant: exit at the day's close). Stop checked first inside a bar, gaps fill
at the open. One position at a time. Cost 1 bp a side. Control: the same stop/target entered at the open of every eligible bar.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/ema58_15m.py"""
import numpy as np
import pandas as pd
from engine.experiments.vwap_fade import bars1

COST = .0001


def sim(b, sig, tp, eod, last):
    o, h, l, c = (b[k].to_numpy() for k in ('open', 'high', 'low', 'close'))
    lo10 = b.low.rolling(10).min().to_numpy()
    ts = b.index
    d = ts.normalize().to_numpy()
    mins = (ts.hour * 60 + ts.minute).to_numpy()
    lastbar = np.r_[d[1:] != d[:-1], True]
    out, t, n = [], 10, len(o)
    while t < n - 1:
        if not sig[t] or d[t + 1] != d[t] or mins[t + 1] > last:
            t += 1
            continue
        e, stop = o[t + 1], lo10[t]
        risk = e - stop
        if risk <= 0:
            t += 1
            continue
        tgt, x, j = e + tp * risk, None, t + 1
        while j < n:
            if l[j] <= stop:
                x = min(o[j], stop) if j > t + 1 else stop
                break
            if h[j] >= tgt:
                x = max(o[j], tgt) if j > t + 1 else tgt
                break
            if eod and lastbar[j]:
                x = c[j]
                break
            j += 1
        if x is None:
            break
        out.append((ts[t + 1], (x - e) / risk - 2 * COST * e / risk, x / e - 1 - 2 * COST))
        t = j
    return pd.DataFrame(out, columns=['t', 'R', 'ret']).set_index('t')


def st(tr, lab):
    if len(tr) < 5:
        return f"  {lab:34s} n {len(tr)}"
    R = tr.R
    eq = (1 + .02 * R).cumprod()
    yrs = (tr.index[-1] - tr.index[0]).days / 365.25
    k = max(1, int(len(R) * .05))
    s = R.sort_values()
    f = lambda x: f"{x.mean():+.3f}R n{len(x)}" if len(x) else '-'
    return (f"  {lab:34s} n {len(R):4d} win {(R > 0).mean():.0%} mean {R.mean():+.3f}R (t {R.mean() / R.std() * len(R) ** .5:+.1f}) "
            f"ret/trade {tr.ret.mean() * 1e4:+.1f}bp | 2%risk CAGR {eq.iloc[-1] ** (1 / yrs) - 1:+.1%} DD {(eq / eq.cummax() - 1).min():.0%} | "
            f"IS20-23 {f(R[:'2023'])} OOS24+ {f(R['2024':])} | top5% {s[-k:].sum():+.0f}R rest {s[:-k].sum():+.0f}R")


out = [__doc__.split('\n')[0]]
for tk in ('SPY', 'QQQ', 'IWM'):
    b = bars1(tk)
    b = b.groupby(b.index.date, group_keys=False).apply(lambda d: d.resample('15min', origin='start_day', offset='9h30min').agg(
        {'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last'}).dropna())
    e5, e8 = b.close.ewm(span=5, adjust=False).mean(), b.close.ewm(span=8, adjust=False).mean()
    cross = ((e5 > e8) & (e5.shift() <= e8.shift())).to_numpy()
    every = np.ones(len(b), bool)
    dc = b.close.groupby(b.index.date).last()
    out.append(f"\n{tk} {b.index[0]:%Y-%m}..{b.index[-1]:%Y-%m}; buy & hold {dc.iloc[-1] / dc.iloc[0] - 1:+.0%}, "
               f"CAGR {(dc.iloc[-1] / dc.iloc[0]) ** (365.25 / (dc.index[-1] - dc.index[0]).days) - 1:+.1%}")
    for eod in (False, True):
        for last, ll in ((15 * 60 + 45, 'all day'), (11 * 60 + 30, 'first 2h')):
            for tp in (1, 1.5, 2):
                lab = f"{'EOD exit' if eod else 'hold'} {ll} tp{tp}"
                out.append(st(sim(b, cross, tp, eod, last), lab))
                if tp == 1:
                    out.append(st(sim(b, every, tp, eod, last), lab + ' CONTROL'))
    print('\n'.join(out[-14:]), flush=True)
open('engine/reports/ema58_15m.txt', 'w').write('\n'.join(out) + '\n')
