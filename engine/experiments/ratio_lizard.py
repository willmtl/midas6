"""Two book structures not yet tested on 7-day QQQ options (spreads_window.py harness: real closing bid/ask, sell at
the bid / buy at the ask the next session, settle at intrinsic on the expiry close, non-overlapping trades):
- put ratio spread / 1x2 "front spread" (Natenberg, "Option Volatility and Pricing", ch. on ratio spreads; Sinclair,
  "Positional Option Trading"): long 1 put 0.30 delta, short 2 puts 0.15 delta; and 0.40 / 2 x 0.20;
- broken-wing butterfly (put = mildly bullish, call = mildly bearish): long 1 / short 2 / long 1 far wing;
- jade lizard (tastytrade): short put 0.20 + short call 0.20 + long call 0.10 (no upside risk when the credit exceeds
  the call spread width);
vs the plain short put 0.20 (the wheel's put leg) and short strangle 0.20. P&L in % of spot per trade, annualised
Sharpe of per-trade P&L (about 52 trades a year), worst trade [all | 2020-03..2021 | 2022+].
  DTE=30 MID=1 for 30-day legs at mid. Management: PT=0.5 (close at 50% of max profit, mid), TS=10 (close at 10 calendar
  days left), STOP=0.015 (close at bid/ask once the close is 1.5% through the short strike); decided at a close, filled at the next.
  OUT=path.pkl saves the trade list with gate flags (wheel_struct_overlay.py).
  ROLL=tested (with STOP) / ROLL=time (with TS) / ROLL=tested,time: roll the same strikes out for a net credit, max 3 rolls.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/ratio_lizard.py"""
import dataclasses, os, sys, numpy as np, pandas as pd
from engine import data, indicators as ind
from engine.backtest import Backtest, pick
from engine.config import Config

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
t = bt.t['QQQ']; S = t.close; sess = [d for d in bt.sessions if d in S.index]
STRUCT = {'put ratio 1x0.30 / 2x0.15': [('P', .30, 1), ('P', .15, -2)],
          'put ratio 1x0.40 / 2x0.20': [('P', .40, 1), ('P', .20, -2)],
          'jade lizard P0.20 C0.20/0.10': [('P', .20, -1), ('C', .20, -1), ('C', .10, 1)],
          'put BWB 0.40 / 2x0.25 / 0.05': [('P', .40, 1), ('P', .25, -2), ('P', .05, 1)],
          'put BWB 0.35 / 2x0.20 / 0.05': [('P', .35, 1), ('P', .20, -2), ('P', .05, 1)],
          'put BWB 0.32 / 2x0.27 / 0.12': [('P', .32, 1), ('P', .27, -2), ('P', .12, 1)],
          'put ratio 1x0.45 / 2x0.25': [('P', .45, 1), ('P', .25, -2)],
          'call BWB 0.40 / 2x0.25 / 0.05': [('C', .40, 1), ('C', .25, -2), ('C', .05, 1)],
          'short put 0.20': [('P', .20, -1)],
          'short strangle 0.20': [('P', .20, -1), ('C', .20, -1)]}
STRUCT = {k: v for k, v in STRUCT.items() if not sys.argv[1:] or any(a in k for a in sys.argv[1:])}
rows = []
PT, TS, STOP = (float(os.environ[v]) if os.environ.get(v) else None for v in ('PT', 'TS', 'STOP'))   # management, off by default
ROLL = os.environ.get('ROLL', '')   # 'tested' and/or 'time': roll the same strikes out to ~DTE for a net credit instead of closing
DTE, MID = int(os.environ.get('DTE', 7)), os.environ.get('MID') == '1'   # MID=1: fill every leg at mid (IBKR liquid ETFs)
ma = {n: S.rolling(n).mean() for n in (20, 50, 200)}
spy, vix, vxv, rsi = bt.t['SPY'].close, data.fred('VIXCLS').reindex(S.index).ffill(), data.fred('VXVCLS').reindex(S.index).ffill(), ind.rsi(S)
GATES = {'all': S > 0, 'VIX<15': vix < 15, 'VIX 15-20': vix.between(15, 20), 'VIX 20-30': vix.between(20, 30), 'VIX>30': vix > 30,
         'VIX/VXV>1 (backwardation)': vix / vxv > 1, 'VIX/VXV<0.9': vix / vxv < 0.9, 'IV z>0': t.iv_z > 0, 'IV z<=0': t.iv_z <= 0,
         'QQQ>200d': S > ma[200], 'QQQ<200d': S < ma[200], 'QQQ>50d': S > ma[50], 'QQQ<50d': S < ma[50], 'QQQ>20d': S > ma[20],
         'QQQ<20d': S < ma[20], '50d>200d': ma[50] > ma[200], 'SPY>200d': spy > spy.rolling(200).mean(), 'SPY<200d': spy < spy.rolling(200).mean(),
         'QQQ >10% off high': S / S.rolling(252, min_periods=1).max() < 0.9, '5d drop >3%': S.pct_change(5) < -0.03,
         'RSI14<30': rsi < 30, 'RSI14<40': rsi < 40, 'RSI14 40-60': rsi.between(40, 60), 'RSI14>60': rsi > 60, 'RSI14>70': rsi > 70,
         'RSI2<10': ind.rsi(S, 2) < 10}
for name, legs in STRUCT.items():
    i = 0
    while i + 1 < len(sess):
        f = sess[i + 1]
        q = [pick(t.surface(f, r, bt.rate[f]), dl, DTE, (dl - 0.08, dl + 0.08), bt.cfg.costs) for r, dl, _ in legs if r != 'S']
        if legs[0][0] == 'S':   # 100 shares at the fill close (strike 0 call: value = price, cost = price)
            q = [pd.Series(dict(strike=0.0, bid=S[f], ask=S[f], expiration=q[0].expiration if q and q[0] is not None else None))] + q
        if any(x is None for x in q) or len({x.expiration for x in q}) > 1 or f in t.splits:
            i += 1; continue
        k = np.searchsorted(sess, q[0].expiration, side='right') - 1; x = S[sess[k]]
        val = lambda px: sum(sg * (max(o.strike - px, 0) if r == 'P' else max(px - o.strike, 0)) for (r, _, sg), o in zip(legs, q))
        prem = sum(-sg * ((o.bid + o.ask) / 2 if MID else o.bid if sg < 0 else o.ask) for (_, _, sg), o in zip(legs, q))   # credit received (> 0)
        grid = np.linspace(0.5 * S[f], 1.5 * S[f], 401)
        risk = -min(val(p) + prem for p in grid)
        exp, maxp = q[0].expiration, max(val(p) + prem for p in grid)
        ks = [o.strike for (_, _, sg), o in zip(legs, q) if sg < 0]
        j, rolls, tested, pnl = i + 2, 0, False, None
        while j < k and (PT or TS or STOP is not None):   # decide at d's close, fill at e's close
            d, e = sess[j], sess[j + 1]; j += 1
            qd, qe = ([t.quote(z, r, o.strike, exp) for (r, _, _), o in zip(legs, q)] for z in (d, e))
            if None in qd or None in qe:
                continue
            stop = STOP is not None and not tested and (S[d] < min(ks) * (1 - STOP) if legs[0][0] == 'P' else S[d] > max(ks) * (1 + STOP))
            late = TS and (exp - d).days <= TS
            if not (stop or late or (PT and sum(sg * (b + a) / 2 for (_, _, sg), (b, a) in zip(legs, qd)) + prem >= PT * maxp)):
                continue
            close = sum(sg * ((b + a) / 2 if MID and not stop else b if sg > 0 else a) for (_, _, sg), (b, a) in zip(legs, qe))   # stops at bid/ask
            if rolls < 3 and ((stop and 'tested' in ROLL) or (late and not stop and 'time' in ROLL)):   # same strikes, out to ~DTE
                exp2 = min(set(t.chain[e].expiration), key=lambda x: abs((x - e).days - DTE))
                q2 = [t.quote(e, r, o.strike, exp2) for (r, _, _), o in zip(legs, q)]
                net = None if exp2 <= exp or None in q2 else close + sum(-sg * ((b + a) / 2 if MID else b if sg < 0 else a) for (_, _, sg), (b, a) in zip(legs, q2))
                if net is not None and net > 0:   # never roll for a debit
                    prem, exp, rolls, tested = prem + net, exp2, rolls + 1, tested or stop
                    k = np.searchsorted(sess, exp, side='right') - 1; continue
            pnl, k = close + prem, j; break
        if pnl is None:
            pnl = val(S[sess[k]]) + prem
        c = sess[i]   # gates: known at the decision close, the session before the fill
        rows.append(dict(kind=name, d=f, c=c, credit=prem / S[f] * 100, pnl=pnl / S[f] * 100,
                         on_risk=pnl / risk * 100 if risk > 0 else np.nan, win=pnl > 0, rolls=rolls, xd=sess[k], p=pnl))
        i = max(k, i + 1)
r = pd.DataFrame(rows).set_index('d')
if os.environ.get('OUT'):   # trades + gates at the decision close, for wheel_struct_overlay.py
    _dst = os.environ['OUT']
    _tmp = str(_dst) + ".tmp"
    r.assign(**{gn: gv.reindex(r.c).fillna(False).values for gn, gv in GATES.items()}).to_pickle(_tmp)
    os.replace(_tmp, _dst)
print("pnl % of spot per trade  [all | <=2021 | 2022+]")
for k, g in r.groupby('kind', sort=False):
    print(f"  {k:30s} n {len(g)} rolls {g.rolls.sum()} credit {g.credit.mean():.2f}% win {g.win.mean():.0%} worst {g.pnl.min():+.1f}% | " + ' | '.join(
        f"{x.mean():+.3f}% Shp {x.mean() / x.std() * (365 / DTE) ** .5:.2f}" for x in (g.pnl, g.pnl[:'2021'], g.pnl['2022':])))
# shortcut: gates filter the ungated trade list (a skipped entry does not open the next day instead); fine for a first read
shp = lambda x: f"{x.mean() / x.std() * (365 / DTE) ** .5:+.2f} {x.mean():+.2f}% n{len(x)}" if len(x) > 4 else f"n{len(x)}"
for lbl, sl in (('all', slice(None)), ('<=2021', slice(None, '2021')), ('2022+', slice('2022', None))):
    print(f"gated Sharpe / mean pnl % / n, entries {lbl} (gate at the decision close):")
    print(pd.DataFrame({k: {gn: shp(g.pnl[sl][gv.reindex(g.c[sl]).fillna(False).values]) for gn, gv in GATES.items()}
                        for k, g in r.groupby('kind', sort=False)}).to_string())
p = r.pivot_table(index='d', columns='kind', values='pnl').dropna()
sp, ra = p['short put 0.20'], p['put ratio 1x0.30 / 2x0.15']
print(f"same-date trades {len(p)}, corr short put vs put ratio {sp.corr(ra):+.2f}; ratio P&L by QQQ move bucket:")
mv = pd.Series({d: S[sess[min(np.searchsorted(sess, d) + 5, len(sess) - 1)]] / S[d] - 1 for d in p.index})
print((ra.groupby(pd.cut(mv, [-1, -.06, -.04, -.02, 0, .02, 1])).agg(['size', 'mean']).round(3)).to_string())
for w in (0.5, 1.0):
    x = sp + w * ra
    print(f"  short put + {w} x ratio: " + ' | '.join(f"{s.mean():+.3f}% Shp {s.mean() / s.std() * (365 / DTE) ** .5:.2f} worst {s.min():+.1f}%" for s in (x, x[:'2021'], x['2022':])))
