"""Buy or sell a 7-day put + call on QQQ, trade by trade, in the earnings window (earnings_block) vs outside it: is the
window's bigger move priced in? Entry at the next session's quotes (buy at the ask, sell at the bid), settled at intrinsic
on the expiry close, P&L in % of spot. Non-overlapping trades.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/strangle_window.py"""
import dataclasses, numpy as np, pandas as pd
from engine.backtest import Backtest, pick
from engine.config import Config
from engine.experiments.wheel import earnings_block

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
t = bt.t['QQQ']; S = t.close; sess = [d for d in bt.sessions if d in S.index]
blk = earnings_block(pd.DatetimeIndex(sess))
rows = []
for delta, name in ((0.50, 'straddle 0.50'), (0.20, 'strangle 0.20')):
    i = 0
    while i + 1 < len(sess):
        f = sess[i + 1]; legs = [pick(t.surface(f, r, bt.rate[f]), delta, 7, (delta - 0.1, delta + 0.1), bt.cfg.costs) for r in 'PC']
        if any(l is None for l in legs) or legs[0].expiration != legs[1].expiration or legs[0].expiration > sess[-1] \
                or any(f <= s <= legs[0].expiration for s in t.splits):     # unsettled expiry / split in the hold
            i += 1; continue
        k = np.searchsorted(sess, legs[0].expiration, side='right') - 1; x = S[sess[k]]
        intr = max(legs[0].strike - x, 0) + max(x - legs[1].strike, 0)
        rows.append(dict(kind=name, window=bool(blk[sess[i]]), long=(intr - legs[0].ask - legs[1].ask) / S[f] * 100,
                         short=(legs[0].bid + legs[1].bid - intr) / S[f] * 100, cost=(legs[0].ask + legs[1].ask) / S[f] * 100))
        i = max(k, i + 1)
r = pd.DataFrame(rows)
g = r.groupby(['kind', 'window'])
print(pd.concat([g.size().rename('trades'), g[['cost', 'long', 'short']].mean().round(3),
                 g['long'].apply(lambda s: (s > 0).mean() * 100).round(1).rename('long win %')], axis=1).to_string())
