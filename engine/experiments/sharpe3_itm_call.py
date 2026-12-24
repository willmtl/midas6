"""Sharpe-3 round 43, backlog 3: deep-ITM call as stock replacement for assigned shares. On the live stack's share-held days
(ttt_stack_legs.parquet 'held'), hold calls with the shares' delta instead: ~0.80 |delta|, ~60 DTE, rolled below 21 DTE or when the shares
go; marked at mid, entered and exited half the spread off mid plus $0.65 a contract; the freed cash (share value - premium) earns the T-bill.
shortcut: share count = wheel equity / spot at entry (the wheel is cash-secured at 1x, so held shares ~ its equity).
Writes the wheel-equivalent column (live wheel leg + calls - shares + interest) to _wheel_r43b.csv for backend/sharpe3_round41.py."""
import dataclasses
import numpy as np, pandas as pd
from engine.backtest import Backtest
from engine.config import Config

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
T = bt.t['QQQ']
L = pd.read_parquet('engine/.cache/studies/ttt_stack_legs.parquet')
e = (1 + L.wheel).cumprod()
held, S = L.held.astype(bool), L.S
pnl, pos = pd.Series(0.0, L.index), None
for d in L.index:
    if pos is not None:
        q = T.quote(d, 'C', pos['k'], pos['x'])
        mid = (q[0] + q[1]) / 2 if q and q[1] > 0 else max(S[d] - pos['k'], 0)
        pnl[d] += (mid - pos['m']) * 100 * pos['n'] - (S[d] - pos['s']) * pos['sh'] + pos['cash'] * bt.rate.get(d, 0) / 252
        pos['m'], pos['s'] = mid, S[d]
        if not held[d] or (pd.Timestamp(pos['x']) - d).days < 21:
            pnl[d] -= ((q[1] - q[0]) / 2 if q else 0) * 100 * pos['n'] + 0.65 * pos['n']
            pos = None
    if pos is None and held[d]:
        g = T.surface(d, 'C', bt.rate.get(d, 0))
        if g is None or not len(g):
            continue
        g = g[(g.bid > 0) & (g.delta > .6)]
        dte = (pd.to_datetime(g.expiration) - d).dt.days
        g = g[dte == dte.iloc[(dte - 60).abs().argmin()]]
        c = g.loc[(g.delta - .8).abs().idxmin()]
        sh = e.shift(1).bfill()[d] / S[d]
        n = sh / (100 * c.delta)
        m = (c.bid + c.ask) / 2
        pnl[d] -= (c.ask - c.bid) / 2 * 100 * n + 0.65 * n
        pos = dict(k=c.strike, x=c.expiration, m=m, s=S[d], n=n, sh=sh, cash=sh * S[d] - m * 100 * n)
r = pnl / e.shift(1).bfill()
print('held days', int(held.sum()), 'overlay ann ret IS', round(r[:'2022'].mean() * 252, 4), 'OOS', round(r['2023':].mean() * 252, 4), flush=True)
pd.DataFrame({'deep ITM call for shares': L.wheel + r}).to_csv('_wheel_r43b.csv')
