"""Classic volume indicators from the books, as SPY / QQQ timing, daily bars 2005-2026.
State signals (on at the close, hold the next session; off = cash): Fosback NVI > its 255-day EMA, PVI > its 255-day
EMA, Dormeier VPCI > 0, Klinger oscillator > its 13-day signal, Arms Ease of Movement(14) > 0, Chaikin money flow(20) > 0.
Per state: mean next-day return when on vs off (t of the difference), and a book (on = long, off = cash, 2 bp a switch)
vs buy-and-hold, [all | <=2021 | 2022+].
Event signals (5-day forward return vs all days, non-overlapping): MFI(14) < 20 / < 30, Elder force index EMA(2) < 0
while the close is above EMA(22) (Elder's buy setup).
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/volume_indicators.py"""
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.income_etfs import total_return

COST = 2e-4


def ema(s, n):
    return s.ewm(span=n, adjust=False).mean()


def stats(r):
    r = r.dropna()
    cagr = (1 + r).prod() ** (252 / len(r)) - 1
    eq = (1 + r).cumprod()
    return f"CAGR {cagr * 100:5.1f}% Shp {r.mean() / r.std() * 252 ** .5:.2f} DD {(eq / eq.cummax().clip(lower=1) - 1).min() * 100:5.1f}%"


for tk in ('SPY', 'QQQ'):
    b = data.bars(tk, '2004-01-01')
    f = b.adj_close / b.close
    c, h, l, v = b.adj_close, b.high * f, b.low * f, b.volume / f
    r = c.pct_change()
    rt = total_return(tk, "2004-01-01")[0].pct_change().reindex(c.index)   # book / buy-and-hold P&L with dividends (adj_close is split-only)
    nxt = rt.shift(-1)
    tp = (h + l + c) / 3
    nvi = (1 + r.where(v < v.shift(), 0)).cumprod()
    pvi = (1 + r.where(v > v.shift(), 0)).cumprod()
    vwma = lambda n: (c * v).rolling(n).sum() / v.rolling(n).sum()
    vpci = (vwma(50) - c.rolling(50).mean()) * (vwma(10) / c.rolling(10).mean()) * (v.rolling(10).mean() / v.rolling(50).mean())
    trend = np.sign(tp.diff()).replace(0, np.nan).ffill()
    dm = h - l
    cm = dm.copy()   # Klinger cumulative measurement: resets to the prior dm when the trend flips
    for i in range(1, len(c)):
        cm.iloc[i] = (cm.iloc[i - 1] if trend.iloc[i] == trend.iloc[i - 1] else dm.iloc[i - 1]) + dm.iloc[i]
    vf = v * (2 * (dm / cm) - 1).abs() * trend * 100
    kvo = ema(vf, 34) - ema(vf, 55)
    emv = (((h + l) / 2).diff() / ((v / 1e8) / (h - l))).rolling(14).mean()
    cmf = (((c - l) - (h - c)) / (h - l) * v).rolling(20).sum() / v.rolling(20).sum()
    S = {'NVI > EMA255': nvi > ema(nvi, 255), 'PVI > EMA255': pvi > ema(pvi, 255), 'VPCI > 0': vpci > 0,
         'Klinger > signal': kvo > ema(kvo, 13), 'EMV14 > 0': emv > 0, 'CMF20 > 0': cmf > 0}
    start = '2005-06-01'
    print(f"{tk} from {r[start:].index[0]:%Y-%m-%d}: {stats(r[start:])} buy-and-hold [all]; per state: next-day mean on/off bp (t diff) | book [all | <=2021 | 2022+]")
    for k, s in S.items():
        s = s[start:]; x = nxt[start:]
        on, off = x[s], x[~s]
        t = (on.mean() - off.mean()) / np.sqrt(on.var() / len(on) + off.var() / len(off))
        bk = (s.astype(float) * x - s.astype(int).diff().abs().fillna(0) * COST).shift().dropna()   # date the P&L on its day
        print(f"  {k:17s} on {on.mean() * 1e4:+5.1f} off {off.mean() * 1e4:+5.1f} (t {t:+4.1f}) {s.mean():4.0%} on | "
              f"{stats(bk)} | {stats(bk[:'2021'])} | {stats(bk['2022':])}")
    hold = rt[start:]
    print(f"  buy-and-hold      {stats(hold)} | {stats(hold[:'2021'])} | {stats(hold['2022':])}")
    f5 = c.shift(-5) / c - 1
    base = f5[start:].iloc[::5]
    mfi_raw = (tp * v).where(tp.diff() > 0, 0).rolling(14).sum() / (tp * v).where(tp.diff() < 0, 0).rolling(14).sum()
    mfi = 100 - 100 / (1 + mfi_raw)
    fi2 = ema(c.diff() * v, 2)
    E = {'MFI14 < 20': mfi < 20, 'MFI14 < 30': mfi < 30, 'Elder FI2 < 0 & close > EMA22': (fi2 < 0) & (c > ema(c, 22))}
    print(f"  5d fwd, all days (every 5th) {base.mean() * 100:+.2f}% n {len(base)}")
    for k, s in E.items():
        d = s[start:][s[start:]].index
        keep, last = [], None
        for x in d:   # non-overlapping: next event at least 5 sessions later
            if last is None or c.index.get_loc(x) - c.index.get_loc(last) >= 5:
                keep.append(x); last = x
        e = f5[keep].dropna()
        t = (e.mean() - base.mean()) / (e.std() / np.sqrt(len(e)))
        print(f"  {k:30s} {e.mean() * 100:+.2f}% (t vs all {t:+.1f}, n {len(e)}) | <=2021 {e[:'2021'].mean() * 100:+.2f}% n {len(e[:'2021'])} | 2022+ {e['2022':].mean() * 100:+.2f}% n {len(e['2022':])}")
