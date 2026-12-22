"""Country equity index ETFs (Asness, Moskowitz & Pedersen 2013, JF "Value and momentum everywhere": cross-country 12-1
momentum; Richards 1997 / Balvers, Wu & Gilliland 2000: long-horizon country reversal; Moskowitz, Ooi & Pedersen 2012
TSMOM). 28 iShares/other country ETFs + SPY, monthly, 2017+ daily bars (split-adjusted, not dividend-adjusted).
Books: top 5 by 12-1 momentum, bottom 5 by 1-month return (short-term reversal), bottom 5 by 36-13 (long reversal,
starts ~2020), each equal weight, 5 bp per unit traded; EW of all ETFs and SPY as benchmarks. CAGR / Sharpe / DD
[all | <=2021 | 2022+].
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/country_etfs.py"""
import numpy as np
import pandas as pd
from engine import data

ETFS = ('EWJ EWG EWU EWC EWA EWZ EWW EWH EWS EWT EWY EWQ EWI EWP EWL EWN EWD EWM EZA INDA MCHI FXI TUR EIDO THD EPOL '
        'ECH EPHE').split()
c = pd.DataFrame({tk: data.bars(tk, '2016-12-01').adj_close for tk in ETFS + ['SPY']})
if c.index[-1] < c.index[-1] + pd.offsets.BMonthEnd(0):   # partial last month (data ends mid-month): drop it
    c = c[c.index < c.index[-1].to_period('M').to_timestamp()]
c = c.resample('ME').last()
r = c.pct_change()
lc = np.log(c[ETFS])
nxt = r[ETFS].shift(-1)


def book(sig, n=5, low=False):
    rk = sig.rank(axis=1, ascending=low)
    w = (rk <= n).astype(float).div(n).where(sig.notna().sum(1) >= 15, 0, axis=0)
    return ((w * nxt).sum(1) - w.diff().abs().sum(1) * 5e-4).where(sig.notna().sum(1) >= 15).dropna().iloc[:-1]


def show(z):
    z = z.set_axis(z.index + pd.offsets.MonthEnd(1))   # label each return by its holding month, not the signal month
    def one(s):
        eq = (1 + s).cumprod()
        return f"CAGR {(eq.iloc[-1] ** (12 / len(s)) - 1) * 100:+5.1f}% Shp {s.mean() / s.std() * 12 ** .5:.2f} DD {(eq / eq.cummax().clip(lower=1) - 1).min() * 100:+.0f}%"
    return ' | '.join(one(s) for s in (z, z[:'2021'], z['2022':])) + f"  ({z.index[0]:%Y-%m}+)"


print("[all | <=2021 | 2022+]")
print(f"  {'EW countries':24s} {show(nxt.mean(1).dropna()['2017-12':])}")
print(f"  {'SPY':24s} {show(r.SPY.shift(-1).dropna()['2017-12':])}")
for lab, sig, low in (('12-1 momentum top 5', lc.shift(1) - lc.shift(12), False), ('6-1 momentum top 5', lc.shift(1) - lc.shift(6), False),
                      ('1m losers 5', lc - lc.shift(1), True), ('36-13 losers 5', lc.shift(12) - lc.shift(36), True),
                      ('12-1 momentum bottom 5', lc.shift(1) - lc.shift(12), True)):
    print(f"  {lab:24s} {show(book(sig, low=low))}")
ts = (lc - lc.shift(12)) > 0   # TSMOM: each ETF held when its own 12m return > 0, equal weight over the held ones
w = ts.astype(float).div(ts.sum(1).replace(0, np.nan), axis=0).fillna(0)
print(f"  {'TSMOM 12m, held ones':24s} {show(((w * nxt).sum(1) - w.diff().abs().sum(1) * 5e-4)['2017-12':].iloc[:-1])}")
