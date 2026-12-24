# DCA / martingale on QQQ holding and on the RSI(2) 15-ETF trades; idle cash earns T-bills (^IRX). Plus wheel flat-size baseline.
import numpy as np, pandas as pd, yfinance as yf
E15 = ['SPY','QQQ','XLU','XLP','XLV','IWM','DIA','XLK','XLF','XLI','XLB','XLY','XLE','EFA','EEM']
C = yf.download(E15 + ['^IRX'], start='1999-01-01', progress=False, auto_adjust=True)['Close']
tb = (C.pop('^IRX').ffill() / 100 / 252).shift(1).fillna(0); C = C.dropna(how='all')
def met(x):
    e = (1 + x).cumprod(); return 100 * (e.iloc[-1] ** (252 / len(x)) - 1), x.mean() / x.std() * np.sqrt(252), 100 * (e / e.cummax() - 1).min()
def port(w, rets):   # w: weights (shifted inside), rest in T-bills
    w = w.shift(1).fillna(0); return (w * rets).sum(1) - w.diff().abs().sum(1) * 5e-4 + (1 - w.sum(1)) * tb.reindex(w.index).fillna(0)
q = C.QQQ.dropna(); rq = q.pct_change().fillna(0).to_frame(); dd = q / q.cummax() - 1
QW = {'QQQ 100%': pd.Series(1.0, q.index), 'QQQ 50%': pd.Series(.5, q.index),
      'QQQ martingale 50% / 75% at -10% / 100% at -20%': pd.Series(np.select([dd <= -.2, dd <= -.1], [1, .75], .5), q.index),
      'QQQ martingale 25% / 50% at -10% / 100% at -20%': pd.Series(np.select([dd <= -.2, dd <= -.1], [1, .5], .25), q.index),
      'QQQ ramp 50% + 2.5 x drawdown': (.5 + 2.5 * -dd).clip(upper=1)}
print('QQQ (rest in T-bills)        CAGR / Sharpe / maxDD   [1999-2012]   [2013+]   avg weight')
for n, w in QW.items():
    x = port(w.to_frame('QQQ'), rq.rename(columns={rq.columns[0]: 'QQQ'}))
    print(f"  {n:50s} {'%5.1f / %.2f / %5.1f' % met(x)}   {'%5.1f/%.2f' % met(x[:'2012'])[:2]}   {'%5.1f/%.2f' % met(x['2013':])[:2]}   {w.mean():.0%}")
# lump sum vs 12-month DCA of a fresh budget into QQQ, every month start since 1999; wealth after 24 months
ms = q.resample('MS').first().index; res = []
for s0 in ms:
    a = q[s0:]; 
    if len(a) < 504: break
    lump = a.iloc[503] / a.iloc[0]; buys = [a.iloc[min(21 * k, 503)] for k in range(12)]
    dca = np.mean([a.iloc[503] / b for b in buys])       # ignores T-bill on the waiting cash (small)
    res.append(lump - dca)
res = np.array(res); print(f"\nLump sum vs 12-month DCA into QQQ, 24-month wealth, {len(res)} start months: lump ahead {np.mean(res > 0):.0%}, mean gap {res.mean():+.1%} of budget, worst for lump {res.min():+.1%}")
# RSI(2) 15 ETFs: entry RSI2 < 10 above 200d, exit close > 5d MA. Variants add a second unit while in the trade.
d = C.diff(); rs = 100 - 100 / (1 + d.clip(lower=0).ewm(alpha=.5).mean() / (-d).clip(lower=0).ewm(alpha=.5).mean())
ent = (rs < 10) & (C > C.rolling(200).mean()); ex = C > C.rolling(5).mean(); R = C.pct_change().fillna(0)
def rsi2(add_rule, base, add):
    W = pd.DataFrame(0.0, C.index, E15)
    for a in E15:
        on = False; k = 0; e = 0; c = C[a].values; en = ent[a].values; xx = ex[a].values; r_ = rs[a].values; col = np.zeros(len(c))
        for t in range(len(c)):
            if on and xx[t]: on = False; k = 0
            elif not on and en[t]: on, k, e = True, 1, c[t]
            elif on and k == 1 and add_rule(c[t], e, r_[t]): k = 2
            col[t] = (base if k >= 1 else 0) + (add if k == 2 else 0)
        W[a] = col
    return W
V = {'plain (1/15 per ETF)': (lambda c, e, r: False, 1/15, 0),
     'scale-in: +1 unit if RSI2 < 5 again (2/15 max)': (lambda c, e, r: r < 5, 1/15, 1/15),
     'martingale: +2 units at -3% from entry (3/15 max)': (lambda c, e, r: c <= e * .97, 1/15, 2/15),
     'same max budget: 1/30 + 1/30 at -3%': (lambda c, e, r: c <= e * .97, 1/30, 1/30),
     'double plain (2/15 per ETF)': (lambda c, e, r: False, 2/15, 0)}
print('\nRSI(2) 15 ETFs (rest in T-bills)     CAGR / Sharpe / maxDD   [1999-2012]  [2013+]  avg invested  peak')
for n, v in V.items():
    W = rsi2(*v); x = port(W, R)
    print(f"  {n:50s} {'%5.1f / %.2f / %5.1f' % met(x)}   {'%4.1f/%.2f' % met(x[:'2012'])[:2]}  {'%4.1f/%.2f' % met(x['2013':])[:2]}   {W.sum(1).mean():.0%}   {W.sum(1).max():.0%}")
# wheel: flat sizes vs martingale at the same average size
E = pd.read_pickle('dd_wheel.pkl'); M = pd.read_pickle('dd_wheel_mart.pkl')
def wm(eqs): r_ = [e.pct_change().dropna() for e in eqs]; s = [met(x) for x in r_]; return '%.1f / %.2f / %.1f' % tuple(np.mean([z[i] for z in s]) if i < 2 else min(z[2] for z in s) for i in range(3))
print('\nWheel (5 offsets): ' + '  |  '.join(f"flat {L}: {wm([E[(L, j)] for j in range(5)])}" for L in (0.5, 0.6, 0.7)))
