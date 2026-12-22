"""Every option strategy on the CBOE list (unique payoffs: covered call ~ short put, covered put ~ short call, synthetic
long/short stock ~ long/short stock, synthetic put ~ long put, cash-backed call ~ long call + T-bills), on QQQ, one
trade per weekly cycle 2020-03 to 2026-12, split by the market condition on the signal day. Fills at the next session
(ask to buy, bid to sell; shares at the close); 7-day legs settle at intrinsic on their expiry close, the 30-day leg of a
calendar is closed there at its quote (bid if long, ask if short; no quote = cycle skipped for that structure). P&L in % of spot per unit.
Data-mining guard: ~40 structures x 12 conditions, so a result counts only with |t| >= 3.4 (Bonferroni 5%) AND the
same sign in 2020-23 and 2024-26. Full table: engine/reports/option_zoo.csv.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/option_zoo.py"""
import dataclasses, numpy as np, pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest, pick
from engine.config import Config
from engine.experiments.wheel import earnings_block, quote, rules

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
t = bt.t['QQQ']; S = t.close; sess = [d for d in bt.sessions if d in S.index]
P, C, X = 'P', 'C', 'S'                                    # X = 100 shares
L = lambda r, d, q, dte=7: (r, d, q, dte)
neg = lambda legs: [(r, d, -q, n) for r, d, q, n in legs]
bc, bp, bup, bec = [L(C, .5, 1), L(C, .2, -1)], [L(P, .5, 1), L(P, .2, -1)], [L(P, .2, -1), L(P, .1, 1)], [L(C, .2, -1), L(C, .1, 1)]
strad, strg = [L(P, .5, 1), L(C, .5, 1)], [L(P, .2, 1), L(C, .2, 1)]
ic, ib = [L(P, .2, -1), L(C, .2, -1), L(P, .1, 1), L(C, .1, 1)], [L(P, .5, -1), L(C, .5, -1), L(P, .2, 1), L(C, .2, 1)]
fly = lambda r: [L(r, .7, 1), L(r, .5, -2), L(r, .3, 1)]
cond = lambda r: [L(r, .8, 1), L(r, .6, -1), L(r, .4, -1), L(r, .2, 1)]
ratio = lambda r: [L(r, .5, 1), L(r, .2, -2)]
cal = lambda r: [L(r, .5, -1), L(r, .5, 1, 30)]
Z = {'long stock': [L(X, 0, 1)], 'short stock': [L(X, 0, -1)],
     'long call 0.50': [L(C, .5, 1)], 'long call 0.20': [L(C, .2, 1)], 'long put 0.50': [L(P, .5, 1)], 'long put 0.20': [L(P, .2, 1)],
     'short put 0.20 (cash-secured / naked / ~covered call)': [L(P, .2, -1)], 'short put 0.50': [L(P, .5, -1)],
     'short call 0.20 (naked / ~covered put)': [L(C, .2, -1)],
     'bull call spread .50/.20': bc, 'bear put spread .50/.20': bp, 'bull put spread .20/.10': bup, 'bear call spread .20/.10': bec,
     'double bull spread': bc + bup, 'double bear spread': bp + bec,
     'long straddle': strad, 'short straddle': neg(strad), 'long strangle .20': strg, 'short strangle .20': neg(strg),
     'short iron condor .20/.10': ic, 'long condor (reverse iron condor)': neg(ic),
     'short iron butterfly .50/.20': ib, 'long iron butterfly': neg(ib),
     'long call butterfly .70/.50/.30': fly(C), 'short call butterfly': neg(fly(C)),
     'long put butterfly .70/.50/.30': fly(P), 'short put butterfly': neg(fly(P)),
     'long call condor .80/.60/.40/.20': cond(C), 'long put condor .80/.60/.40/.20': cond(P),
     'long ratio call spread 1x.50 / -2x.20': ratio(C), 'short ratio call (backspread)': neg(ratio(C)),
     'long ratio put spread 1x.50 / -2x.20': ratio(P), 'short ratio put (backspread)': neg(ratio(P)),
     'protective put (stock + .20 put)': [L(X, 0, 1), L(P, .2, 1)], 'collar (stock + .20 put - .20 call)': [L(X, 0, 1), L(P, .2, 1), L(C, .2, -1)],
     'covered strangle (stock - .20 call - .20 put)': [L(X, 0, 1), L(C, .2, -1), L(P, .2, -1)],
     'covered ratio / stock repair (stock - 2x .20 call)': [L(X, 0, 1), L(C, .2, -2)],
     'long call calendar .50 (7d / 30d)': cal(C), 'short call calendar': neg(cal(C)),
     'long put calendar .50 (7d / 30d)': cal(P), 'short put calendar': neg(cal(P))}

e50, r14 = ind.ema(S, 50), ind.rsi(S, 14)
rv = S.pct_change().rolling(20).std()
blk = earnings_block(pd.DatetimeIndex(sess))
COND = {'all': S > 0, 'earnings window': blk, 'outside earnings window': ~blk, 'above EMA50': S > e50, 'below EMA50': S < e50,
        'DD score > 0': t.ind['isortino'] > 0, 'DD score < 0': t.ind['isortino'] < 0,
        'high vol (20d > 1y median)': rv > rv.rolling(252).median(), 'low vol': rv <= rv.rolling(252).median(),
        'RSI14 < 40': r14 < 40, 'RSI14 > 60': r14 > 60, 'down+intra call day': rules(bt, 'QQQ')['down+intra']}
intr = lambda r, k, x: max(k - x, 0) if r == P else max(x - k, 0)
rows, i = [], 0
while i + 1 < len(sess):
    f = sess[i + 1]
    base = pick(t.surface(f, C, bt.rate[f]), .5, 7, (.4, .6), bt.cfg.costs)
    k = np.searchsorted(sess, base.expiration, side='right') - 1 if base is not None else -1
    if base is None or base.expiration > sess[-1] or f in t.splits or k <= i + 1:   # expiry past the data end: no settle price
        i += 1; continue
    e, x = sess[k], S[sess[k]]
    for name, legs in Z.items():
        pnl, ok = 0.0, True
        for r, dl, n, dte in legs:
            if r == X:
                pnl += n * (x - S[f]); continue
            s = t.surface(f, r, bt.rate[f])
            if dte == 7:
                o = pick(s, dl, 7, (dl - .08, dl + .08), bt.cfg.costs)
                if o is None or o.expiration != base.expiration:
                    ok = False; break
                pnl += -n * (o.ask if n > 0 else o.bid) + n * intr(r, o.strike, x); k0 = o.strike
            else:                                          # far leg: same strike as the near leg, ~dte days
                g = s[s.dte == s.dte.unique()[np.argmin(np.abs(s.dte.unique() - dte))]]
                o = g.iloc[(g.strike - k0).abs().argmin()]
                qq = quote(t, bt, e, dict(right=r, strike=o.strike, expiration=o.expiration))
                if qq is None or not (np.isfinite(qq.bid) and np.isfinite(qq.ask)):   # no quote: skip, intrinsic drops ~3 weeks of time value
                    ok = False; break
                pnl += -n * (o.ask if n > 0 else o.bid) + n * (qq.bid if n > 0 else qq.ask)
        if ok:
            rows.append(dict(kind=name, date=sess[i], pnl=pnl / S[f] * 100, **{c: bool(m.get(sess[i], False)) for c, m in COND.items()}))
    i = k
r = pd.DataFrame(rows); out = []
for c in COND:
    for kind, g in r[r[c]].groupby('kind'):
        p = g.pnl; h1, h2 = p[g.date < '2024'].mean(), p[g.date >= '2024'].mean(); tt = p.mean() / p.std() * len(p) ** .5
        yr = p.groupby(g.date.dt.year).mean()
        out.append(dict(condition=c, structure=kind, trades=len(p), pnl=p.mean(), t=tt, win=(p > 0).mean() * 100, h2020_23=h1, h2024_26=h2,
                        years_pos=f'{(yr > 0).sum()}/{len(yr)}', worst=p.min(),
                        passes=abs(tt) >= 3.4 and np.sign(h1) == np.sign(h2) == np.sign(p.mean())))
o = pd.DataFrame(out); o.round(3).to_csv('engine/reports/option_zoo.csv', index=False)
pd.set_option('display.width', 250)
print(f'{len(o)} tests, {r.date.nunique()} weekly cycles; passes (|t| >= 3.4, same sign both halves):')
print(o[o.passes].sort_values('t').round(3).to_string(index=False))
print('\ntop 15 by |t|:'); print(o.reindex(o.t.abs().sort_values(ascending=False).index).head(15).round(3).to_string(index=False))
