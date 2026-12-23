"""Long QQQ ~7-day ATM straddle bought in the mega-cap earnings window vs other weeks: edge = |move at expiry| - premium, % spot. Daily entries into ~7-day straddles overlap, so t uses n / 5 effective observations."""
import dataclasses, numpy as np, pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
t, blk, rows = bt.t['QQQ'], WH.earnings_block(bt.sessions), []
for d in bt.sessions:
    c, p = t.surface(d, 'C', bt.rate[d]), t.surface(d, 'P', bt.rate[d])
    if c is None or p is None or c.empty or p.empty or d not in t.close.index: continue
    S = t.close[d]; ex = c.expiration.iloc[(c.dte - 7).abs().argmin()]
    if abs((ex - d).days - 7) > 3: continue
    cc, pp = c[c.expiration == ex], p[p.expiration == ex]
    k = cc.strike.iloc[(cc.strike - S).abs().argmin()]; a, b = cc[cc.strike == k], pp[pp.strike == k]
    later = t.close.index[t.close.index <= ex]
    if b.empty or ex > t.close.index[-1] or later[-1] <= d: continue   # expiry past the data end: payoff unknown
    mv = abs(t.close[later[-1]] - k)
    ask, mid = a.ask.iloc[0] + b.ask.iloc[0], (a.bid.iloc[0] + a.ask.iloc[0] + b.bid.iloc[0] + b.ask.iloc[0]) / 2
    rows.append(dict(d=d, win=bool(blk[d]), iv=a.iv.iloc[0], long_ask=(mv - ask) / S * 100, long_mid=(mv - mid) / S * 100,
                     short_bid=(a.bid.iloc[0] + b.bid.iloc[0] - mv) / S * 100, rr=(a.bid.iloc[0] - b.ask.iloc[0] - (t.close[later[-1]] - k)) / S * 100, ret=(t.close[later[-1]] / S - 1) * 100, put_bid=(b.bid.iloc[0] - max(k - t.close[later[-1]], 0)) / S * 100))
v = pd.DataFrame(rows); v['y23'] = pd.DatetimeIndex(v.d).year >= 2023
f = lambda g: pd.Series(dict(n=len(g), iv=g.iv.mean(), long_ask=g.long_ask.mean(), long_mid=g.long_mid.mean(), t_mid=g.long_mid.mean() / g.long_mid.std() * (len(g) / 5) ** .5,
                             win_pct=(g.long_ask > 0).mean() * 100, short_put_bid=g.put_bid.mean(), short_bid=g.short_bid.mean(), t_short=g.short_bid.mean() / g.short_bid.std() * (len(g) / 5) ** .5,
                             rr=g.rr.mean(), t_rr=g.rr.mean() / g.rr.std() * (len(g) / 5) ** .5, ret=g.ret.mean(), worst=g.short_bid.min(), p5=g.short_bid.quantile(.05)))
print(v.groupby('win').apply(f).round(3).to_string()); print(v.groupby(['y23', 'win']).apply(f).round(3).to_string())
