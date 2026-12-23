"""Dynamic factor allocation via momentum regime switching (Quantpedia #1266, 2025: factor ETFs, monthly, hold the factors
with the best trailing return; Sharpe 0.66 vs 0.59 equal weight 1998-2025). US iShares factor ETFs MTUM/VLUE/QUAL/USMV/SIZE
plus IWM (size) and SPY; each month-end hold the top-1/top-2 by trailing 3/6/12-month return, equal-weight and SPY/QQQ
buy-and-hold as benchmarks, total return (dividends in). CAGR / Sharpe / DD [all | <=2021 | 2022+].
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/factor_etf_rotation.py"""
import pandas as pd
from engine.experiments.income_etfs import total_return

T = ['MTUM', 'VLUE', 'QUAL', 'USMV', 'SIZE', 'IWM', 'SPY']
px = pd.DataFrame({t: total_return(t, '2014-01-01')[0] for t in T + ['QQQ']}).dropna()   # total return: factor ETF yields differ (USMV/VLUE ~2% vs MTUM/QQQ <1%)
r = px.pct_change()
me = px.resample('ME').last()
mon = r.index.to_period('M')


def show(z):
    eq = (1 + z).cumprod()
    return f"{(eq.iloc[-1] ** (252 / len(z)) - 1) * 100:5.1f} / {z.mean() / z.std() * 252 ** .5:.2f} / {(eq / eq.cummax().clip(lower=1) - 1).min() * 100:5.1f}"


def book(w):   # month-end weights held over the next month
    w = w.shift().reindex(mon.to_timestamp(how='end').normalize()).set_axis(r.index)
    w.index = r.index
    return (r[T] * w.values).sum(1)


def row(lab, z):
    z = z['2016':]
    print(f"{lab:28s} {show(z)} | {show(z[:'2021'])} | {show(z['2022':])}")


me.index = me.index.normalize()
row('SPY buy-and-hold', r.SPY); row('QQQ buy-and-hold', r.QQQ); row('equal weight 7', r[T].mean(1))
for lb in (3, 6, 12):
    mom = me[T].pct_change(lb)
    for k in (1, 2):
        w = mom.rank(axis=1, ascending=False).le(k).astype(float) / k
        row(f'top {k} by {lb}m', book(w))
