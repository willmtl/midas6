"""Implied expected move vs actual move: every session, ~7-day ATM straddle per name. Sell-straddle edge = bid premium - |move| at expiry."""
import dataclasses, numpy as np, pandas as pd
from engine.backtest import Backtest
from engine.config import Config
N = ('QQQ', 'QLD', 'TQQQ', 'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA', 'TSLA', 'RKLB')
bt = Backtest(dataclasses.replace(Config(), universe=('SPY',) + N), '2021-09-01')
rows = []
for tk in N:
    t, x = bt.t[tk], bt.t[tk].ind
    rv = x.adj.pct_change().rolling(20).std() * 252 ** .5
    for d in bt.sessions:
        c, p = t.surface(d, 'C', bt.rate[d]), t.surface(d, 'P', bt.rate[d])
        if c is None or p is None or c.empty or d not in t.close.index: continue
        S = t.close[d]; ex = c.expiration.iloc[(c.dte - 7).abs().argmin()]
        if abs((ex - d).days - 7) > 3: continue
        cc, pp = c[c.expiration == ex], p[p.expiration == ex]
        k = cc.strike.iloc[(cc.strike - S).abs().argmin()]; a, b = cc[cc.strike == k], pp[pp.strike == k]
        later = t.close.index[t.close.index <= ex]
        if b.empty or ex > t.close.index[-1] or later[-1] <= d or any(s in t.splits for s in t.close.index[(t.close.index > d) & (t.close.index <= ex)]): continue   # expiry past the data end: no settlement close
        Sx = t.close[later[-1]]; em = a.iv.iloc[0] * np.sqrt(a['T'].iloc[0]) * S
        bid = a.bid.iloc[0] + b.bid.iloc[0]; mid = (a.bid.iloc[0] + a.ask.iloc[0] + b.bid.iloc[0] + b.ask.iloc[0]) / 2
        mv = abs(Sx - k)
        rows.append(dict(tk=tk, ratio=abs(Sx - S) / em, over=abs(Sx - S) > em, edge_bid=(bid - mv) / S * 100, edge_mid=(mid - mv) / S * 100,
                         ivrv=a.iv.iloc[0] / rv[d], up=Sx > S, dd=x.isortino[d]))
v = pd.DataFrame(rows)
g = v.groupby('tk').agg(n=('ratio', 'size'), move_vs_em=('ratio', 'mean'), pct_over=('over', 'mean'), edge_bid=('edge_bid', 'mean'), edge_mid=('edge_mid', 'mean'))
g.loc['ALL'] = [len(v), v.ratio.mean(), v.over.mean(), v.edge_bid.mean(), v.edge_mid.mean()]
print(g.round(3).to_string())
for f in ('ivrv', 'dd'):
    q = pd.qcut(v[f], 3, labels=['low', 'mid', 'high'])
    print(f, v.groupby(q, observed=True)[['ratio', 'edge_mid', 'edge_bid']].mean().round(3).to_string().replace('\n', ' | '))
