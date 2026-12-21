"""Defined-risk multi-leg QQQ trades (7-day), trade by trade, in the earnings window (earnings_block) vs outside it.
Legs (right, delta, +1 long / -1 short); buy at the ask, sell at the bid at the next session, settle at intrinsic on
the expiry close. P&L in % of spot and in % of the max loss (risk). Non-overlapping trades.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/spreads_window.py"""
import dataclasses, sys, numpy as np, pandas as pd
from engine.backtest import Backtest, pick
from engine.config import Config
from engine.experiments.wheel import earnings_block

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
t = bt.t['QQQ']; S = t.close; sess = [d for d in bt.sessions if d in S.index]
blk = earnings_block(pd.DatetimeIndex(sess))
STRUCT = {'iron condor 0.20 / 0.10': [('P', .20, -1), ('C', .20, -1), ('P', .10, 1), ('C', .10, 1)],
          'iron butterfly 0.50 / 0.20': [('P', .50, -1), ('C', .50, -1), ('P', .20, 1), ('C', .20, 1)],
          'bear call spread 0.20 / 0.10': [('C', .20, -1), ('C', .10, 1)],
          'bull call spread 0.50 / 0.20': [('C', .50, 1), ('C', .20, -1)],
          'bear put spread 0.50 / 0.20': [('P', .50, 1), ('P', .20, -1)],
          'bear put spread 0.30 / 0.10': [('P', .30, 1), ('P', .10, -1)],
          'risk reversal (short 0.20 put, long 0.20 call)': [('P', .20, -1), ('C', .20, 1)],
          'collar (shares, long 0.20 put, short 0.20 call)': [('S', 0, 1), ('P', .20, 1), ('C', .20, -1)]}
STRUCT = {k: v for k, v in STRUCT.items() if not sys.argv[1:] or any(a in k for a in sys.argv[1:])}
rows = []
for name, legs in STRUCT.items():
    i = 0
    while i + 1 < len(sess):
        f = sess[i + 1]
        q = [pick(t.surface(f, r, bt.rate[f]), dl, 7, (dl - 0.08, dl + 0.08), bt.cfg.costs) for r, dl, _ in legs if r != 'S']
        if legs[0][0] == 'S':   # 100 shares at the fill close (strike 0 call: value = price, cost = price)
            q = [pd.Series(dict(strike=0.0, bid=S[f], ask=S[f], expiration=q[0].expiration if q and q[0] is not None else None))] + q
        if any(x is None for x in q) or len({x.expiration for x in q}) > 1 or f in t.splits or q[-1].expiration > sess[-1]:   # expiry past the data end: unsettled, skip
            i += 1; continue
        k = np.searchsorted(sess, q[0].expiration, side='right') - 1; x = S[sess[k]]
        val = lambda px: sum(sg * (max(o.strike - px, 0) if r == 'P' else max(px - o.strike, 0)) for (r, _, sg), o in zip(legs, q))
        prem = sum(-sg * (o.bid if sg < 0 else o.ask) for (_, _, sg), o in zip(legs, q))   # credit received (> 0)
        grid = np.linspace(0.5 * S[f], 1.5 * S[f], 401)
        risk = -min(val(p) + prem for p in grid)
        pnl = val(x) + prem
        rows.append(dict(kind=name, window=bool(blk[sess[i]]), credit=prem / S[f] * 100, pnl=pnl / S[f] * 100,
                         on_risk=pnl / risk * 100 if risk > 0 else np.nan, win=pnl > 0))
        i = max(k, i + 1)
r = pd.DataFrame(rows); g = r.groupby(['kind', 'window'])
print(pd.concat([g.size().rename('trades'), g[['credit', 'pnl', 'on_risk']].mean().round(3), (g['win'].mean() * 100).round(1).rename('win %'),
                 g['on_risk'].min().round(1).rename('worst % risk')], axis=1).to_string())
