"""Final QQQ wheel, new puts only when one of 10 conditions holds vs only when it does not (both read at the close):
MACD hist, Bollinger(20,2) breaks, VXN vs 1y median, VIX/VIX3M backwardation, put IV rank (wheel_iv.py), weekly HA,
daily floor pivot, Chaikin A/D vs EMA20, QQQ 60d beta to SPY vs 1y median, 120d up-minus-down beta vs 1y median.
Warm-up days (condition unknown) keep puts on both sides. IS <= 2023, OOS 2024+.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/wheel_gates10.py"""
import dataclasses
import numpy as np
import pandas as pd
from engine import data
from engine.backtest import Backtest, pick
from engine.config import Config
from engine.indicators import ema, macd_hist
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
t = bt.t['QQQ']; x, b = t.ind, t.bars
c, h, l, v = x.adj, b['adj_high'], b['adj_low'], b['volume']
skip = pd.Series(earnings_block(bt.sessions), sess)
base = dict(calls=rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~skip)
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
run = lambda **k: (lambda e: f"{f(e)} | {f(e[IS])} | {f(e[OOS])}")(wheel(bt, 'QQQ', **(base | k))[0].reindex(sess))
med = lambda s: s > s.rolling(252, min_periods=126).median()
nan = lambda m, *src: m.where(pd.concat(src, axis=1).notna().all(axis=1))   # unknown -> NaN

def beta(y, z, m=None, n=60):
    m = pd.Series(1.0, y.index) if m is None else m.astype(float)
    S = lambda s: (s * m).rolling(n).sum()
    k = S(1); return (S(y * z) - S(y) * S(z) / k) / (S(z * z) - S(z) ** 2 / k)

rq, rs = c.pct_change(), bt.t['SPY'].ind.adj.reindex(c.index).pct_change()
bu, bd = beta(rq, rs, rs > 0, 120), beta(rq, rs, rs < 0, 120)
mid = c.rolling(20).mean(); sd = c.rolling(20).std()
mh = macd_hist(c)
vxn = data.fred('VXNCLS').reindex(sess).ffill().shift(1)   # FRED VXN/VIX close at 16:15, after the 16:00 decision: prior day's
ts = (data.fred('VIXCLS') / data.fred('VXVCLS')).reindex(sess).ffill().shift(1)
iv = pd.Series({d: getattr(pick(t.surface(d, 'P', bt.rate[d]), 0.5, 7, (0.4, 0.6), bt.cfg.costs), 'iv', np.nan) for d in bt.sessions}).ffill()
rank = iv.rolling(252, min_periods=60).rank(pct=True)
piv = ((h + l + c) / 3).shift(1)
ad = (((c - l) - (h - c)) / (h - l).replace(0, np.nan)).fillna(0).mul(v).cumsum()
b60 = beta(rq, rs)
asym = bu - bd
C = {'MACD hist > 0': nan(mh > 0, mh),
     'close > upper BB': nan(c > mid + 2 * sd, sd), 'close < lower BB': nan(c < mid - 2 * sd, sd),
     'VXN > 1y median': nan(med(vxn), vxn.rolling(252, min_periods=126).median()),
     'VIX > VIX3M (backwardation)': nan(ts > 1, ts),
     'IV rank > 0.5': nan(rank > .5, rank),
     'weekly HA green': nan(x.wha_w > 0, x.wha_w),
     'close > floor pivot': nan(c > piv, piv),
     'Chaikin A/D > EMA20': nan(ad > ema(ad, 20), ad.iloc[20:]),
     'QQQ 60d beta > 1y median': nan(med(b60), b60.rolling(252, min_periods=126).median()),
     'asym beta 120d > 1y median': nan(med(asym), asym.rolling(252, min_periods=126).median())}
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
print(f"  {'final':34s} {run()}")
for k, m in C.items():
    m = m.reindex(sess)
    yes, no = (m == 1) | m.isna(), (m == 0) | m.isna()
    print(f"  {'puts only ' + k:40s} {run(puts=~skip & yes)}   ({(m == 1).mean() * 100:.0f}% of days)")
    print(f"  {'puts only NOT ' + k:40s} {run(puts=~skip & no)}")
