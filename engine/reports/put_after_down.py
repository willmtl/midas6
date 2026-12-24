"""QQQ 0.20-delta ~7-day put sold at the close (bid), by that day's QQQ move: edge = bid - payoff at expiry, % strike. Daily entries into ~7-day puts overlap, so t uses n / 5 effective observations."""
import dataclasses, pandas as pd
from engine.backtest import Backtest
from engine.config import Config
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
t, rows = bt.t['QQQ'], []
ret = t.close.pct_change() * 100
for d in bt.sessions:
    p = t.surface(d, 'P', bt.rate[d])
    if p is None or p.empty or d not in t.close.index or pd.isna(ret.get(d)): continue
    ex = p.expiration.iloc[(p.dte - 7).abs().argmin()]
    if abs((ex - d).days - 7) > 3: continue
    q = p[p.expiration == ex]; r = q.iloc[(q.delta.abs() - .20).abs().argmin()]
    later = t.close.index[t.close.index <= ex]
    if ex > t.close.index[-1] or later[-1] <= d: continue   # expiry past the data end: payoff unknown
    pay = max(r.strike - t.close[later[-1]], 0)
    rows.append(dict(d=d, ret=ret[d], edge=(r.bid - pay) / r.strike * 100, prem=r.bid / r.strike * 100, itm=pay > 0))
v = pd.DataFrame(rows); v['bucket'] = pd.cut(v.ret, [-99, -1, 0, 1, 99], labels=['<-1%', '-1..0', '0..1', '>1%'])
f = lambda g: pd.Series(dict(n=len(g), prem=g.prem.mean(), edge=g.edge.mean(), t=g.edge.mean() / g.edge.std() * (len(g) / 5) ** .5, itm_pct=g.itm.mean() * 100, worst=g.edge.min()))
print(v.groupby('bucket', observed=True).apply(f).round(3).to_string())
v['y23'] = pd.DatetimeIndex(v.d).year >= 2023
print(v.groupby(['y23', 'bucket'], observed=True).apply(f).round(3).to_string())
