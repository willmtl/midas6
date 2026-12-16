"""Two book structures not yet tested on 7-day QQQ options (spreads_window.py harness: real closing bid/ask, sell at
the bid / buy at the ask the next session, settle at intrinsic on the expiry close, non-overlapping trades):
- put ratio spread / 1x2 "front spread" (Natenberg, "Option Volatility and Pricing", ch. on ratio spreads; Sinclair,
  "Positional Option Trading"): long 1 put 0.30 delta, short 2 puts 0.15 delta; and 0.40 / 2 x 0.20;
- jade lizard (tastytrade): short put 0.20 + short call 0.20 + long call 0.10 (no upside risk when the credit exceeds
  the call spread width);
vs the plain short put 0.20 (the wheel's put leg) and short strangle 0.20. P&L in % of spot per trade, annualised
Sharpe of per-trade P&L (about 52 trades a year), worst trade [all | 2020-03..2021 | 2022+].
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/ratio_lizard.py"""
import dataclasses, sys, numpy as np, pandas as pd
from engine.backtest import Backtest, pick
from engine.config import Config

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
t = bt.t['QQQ']; S = t.close; sess = [d for d in bt.sessions if d in S.index]
STRUCT = {'put ratio 1x0.30 / 2x0.15': [('P', .30, 1), ('P', .15, -2)],
          'put ratio 1x0.40 / 2x0.20': [('P', .40, 1), ('P', .20, -2)],
          'jade lizard P0.20 C0.20/0.10': [('P', .20, -1), ('C', .20, -1), ('C', .10, 1)],
          'short put 0.20': [('P', .20, -1)],
          'short strangle 0.20': [('P', .20, -1), ('C', .20, -1)]}
STRUCT = {k: v for k, v in STRUCT.items() if not sys.argv[1:] or any(a in k for a in sys.argv[1:])}
rows = []
for name, legs in STRUCT.items():
    i = 0
    while i + 1 < len(sess):
        f = sess[i + 1]
        q = [pick(t.surface(f, r, bt.rate[f]), dl, 7, (dl - 0.08, dl + 0.08), bt.cfg.costs) for r, dl, _ in legs if r != 'S']
        if legs[0][0] == 'S':   # 100 shares at the fill close (strike 0 call: value = price, cost = price)
            q = [pd.Series(dict(strike=0.0, bid=S[f], ask=S[f], expiration=q[0].expiration if q and q[0] is not None else None))] + q
        if any(x is None for x in q) or len({x.expiration for x in q}) > 1 or f in t.splits:
            i += 1; continue
        k = np.searchsorted(sess, q[0].expiration, side='right') - 1; x = S[sess[k]]
        val = lambda px: sum(sg * (max(o.strike - px, 0) if r == 'P' else max(px - o.strike, 0)) for (r, _, sg), o in zip(legs, q))
        prem = sum(-sg * (o.bid if sg < 0 else o.ask) for (_, _, sg), o in zip(legs, q))   # credit received (> 0)
        grid = np.linspace(0.5 * S[f], 1.5 * S[f], 401)
        risk = -min(val(p) + prem for p in grid)
        pnl = val(x) + prem
        rows.append(dict(kind=name, d=f, credit=prem / S[f] * 100, pnl=pnl / S[f] * 100,
                         on_risk=pnl / risk * 100 if risk > 0 else np.nan, win=pnl > 0))
        i = max(k, i + 1)
r = pd.DataFrame(rows).set_index('d')
print("pnl % of spot per trade  [all | <=2021 | 2022+]")
for k, g in r.groupby('kind', sort=False):
    print(f"  {k:30s} n {len(g)} credit {g.credit.mean():.2f}% win {g.win.mean():.0%} worst {g.pnl.min():+.1f}% | " + ' | '.join(
        f"{x.mean():+.3f}% Shp {x.mean() / x.std() * 52 ** .5:.2f}" for x in (g.pnl, g.pnl[:'2021'], g.pnl['2022':])))
p = r.pivot_table(index='d', columns='kind', values='pnl').dropna()
sp, ra = p['short put 0.20'], p['put ratio 1x0.30 / 2x0.15']
print(f"same-date trades {len(p)}, corr short put vs put ratio {sp.corr(ra):+.2f}; ratio P&L by QQQ move bucket:")
mv = pd.Series({d: S[sess[min(np.searchsorted(sess, d) + 5, len(sess) - 1)]] / S[d] - 1 for d in p.index})
print((ra.groupby(pd.cut(mv, [-1, -.06, -.04, -.02, 0, .02, 1])).agg(['size', 'mean']).round(3)).to_string())
for w in (0.5, 1.0):
    x = sp + w * ra
    print(f"  short put + {w} x ratio: " + ' | '.join(f"{s.mean():+.3f}% Shp {s.mean() / s.std() * 52 ** .5:.2f} worst {s.min():+.1f}%" for s in (x, x[:'2021'], x['2022':])))
