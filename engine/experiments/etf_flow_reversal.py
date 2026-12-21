"""ETF non-fundamental demand reverses (Brown, Davies & Ringgenberg 2021, RF "ETF arbitrage, non-fundamental demand, and
return predictability"): ETFs with large share creations (inflows) underperform over the following weeks. No
creation/redemption data here, so the flow proxy is volume: signed abnormal volume = sign of the 5-day return in excess
of SPY x log(5-day mean volume / prior 60-day mean). 17 sector / thematic ETFs (sector-ratio study set), daily bars.
Weekly (every 5 days): long the 3 with the most negative proxy (outflows), vs the equal-weight basket of all 17 and the
3 with the most positive (inflows); 2 bp per unit traded. Also plain 5-day excess return (no volume) as the control.
CAGR / Sharpe [all | <=2021 | 2022+].
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/etf_flow_reversal.py"""
import numpy as np
import pandas as pd
from engine import data

ETFS = 'XLK XLF XLV XLE XLI XLY XLP XLU XLB XLRE XLC SMH XBI KRE ITB GDX XME'.split()
COST, N = 2e-4, 3
b = {tk: data.bars(tk, '2016-01-01') for tk in ETFS + ['SPY']}
c = pd.DataFrame({tk: x.adj_close for tk, x in b.items()}).dropna(how='all')
v = pd.DataFrame({tk: x.volume * x.close / x.adj_close for tk, x in b.items()}).reindex(c.index)
ex5 = c[ETFS].pct_change(5).sub(c.SPY.pct_change(5), axis=0)
av = np.log(v[ETFS].rolling(5).mean() / v[ETFS].shift(5).rolling(60).mean())
nxt = c[ETFS].pct_change().shift(-1)


def book(sig, low=True):
    rk = sig.rank(axis=1, ascending=low)
    w = (rk <= N).astype(float).div(N).where(sig.notna().sum(1).ge(10), np.nan, axis=0)
    w = w.iloc[::5].reindex(c.index).ffill()
    return ((w * nxt).sum(1) - w.diff().abs().sum(1) * COST)['2016-12-30':].iloc[:-1]


def show(x):
    x = x.set_axis(c.index[c.index.get_indexer(x.index) + 1])   # label each next-day return by its own date, not the signal's
    def one(s):
        return f"CAGR {((1 + s).prod() ** (252 / len(s)) - 1) * 100:+6.1f}% Shp {s.mean() / s.std() * 252 ** .5:+.2f}"
    return ' | '.join(one(s) for s in (x, x[:'2021'], x['2022':]))


print("[all | <=2021 | 2022+]")
print(f"  EW 17 ETFs                {show(nxt.mean(1)['2016-12-30':].iloc[:-1])}")
print(f"  SPY                       {show(c.SPY.pct_change().shift(-1)['2016-12-30':].iloc[:-1])}")
for lab, sig in (('signed abnormal volume', np.sign(ex5) * av), ('abnormal volume x excess', ex5 * av.clip(lower=0)),
                 ('5d excess return (control)', ex5)):
    print(f"  {lab}: outflow 3 {show(book(sig))}")
    print(f"  {' ' * len(lab)}  inflow 3  {show(book(sig, False))}")
