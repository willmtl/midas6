"""Dispersion: short a ~30 DTE QQQ ATM straddle, long ATM straddles on the top-10 QQQ names in the same expiry, vega
split equally across the names so net vega ~0 at entry (no index weights in the cache; equal weights also feed the
implied correlation). Held to expiry, settled at intrinsic on the expiry close; one trade per expiry, entered on the
session after the previous one settles. Versions: short dispersion at bid/ask (sell index at the bid, buy names at the
ask), the reverse (buy index at the ask, sell names at the bid), and both at mid (gross). Filter: implied correlation
(equal weights) above the 67th percentile of the earlier trades' values (>= 6 of them). P&L in % of QQQ spot per QQQ
straddle. A name with a split inside the trade is dropped from it. Ends 2025-12-31 (the running year would be re-fetched).
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/dispersion.py"""
import dataclasses, numpy as np, pandas as pd
from engine.backtest import Backtest, pick
from engine.config import Config

NAMES = ('AAPL', 'MSFT', 'NVDA', 'AMZN', 'GOOGL', 'META', 'AVGO', 'TSLA', 'COST', 'NFLX')
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ') + NAMES), '2020-03-02', '2025-12-31')
Q = bt.t['QQQ']; sess = [d for d in bt.sessions if d in Q.close.index]


def straddle(t, d, exp):
    """ATM put + call (strike nearest spot listing both) in expiry exp: strike, bid, ask, mid IV, vega per straddle."""
    c, p = (t.surface(d, r, bt.rate[d]) for r in 'CP')
    if c is None or p is None:
        return None
    m = c[c.expiration == exp].merge(p[p.expiration == exp], on='strike', suffixes=('c', 'p'))
    if m.empty:
        return None
    x = m.iloc[(m.strike - m.spotc).abs().argmin()]
    S, iv, T = x.spotc, (x.ivc + x.ivp) / 2, x.Tc
    d1 = (np.log(S / x.strike) + iv * iv * T / 2) / (iv * np.sqrt(T))
    return dict(K=x.strike, S=S, bid=x.bidc + x.bidp, ask=x.askc + x.askp, iv=iv, vega=2 * S * np.exp(-d1 * d1 / 2) / np.sqrt(2 * np.pi) * np.sqrt(T))


rows, i = [], 0
while i < len(sess):
    f = sess[i]; c = pick(Q.surface(f, 'C', bt.rate[f]), 0.5, 30, (0.4, 0.6), bt.cfg.costs)
    if c is None:
        i += 1; continue
    E = c.expiration
    if E > sess[-1]:                       # expiry past the data end: would settle at the last close
        break
    k =np.searchsorted(sess, E, side='right') - 1; e = sess[k]
    ix = straddle(Q, f, E)
    legs = {}
    for tk in NAMES:
        t = bt.t[tk]
        if any(f < s <= e for s in t.splits) or e not in t.close.index:
            continue
        s = straddle(t, f, E)
        if s is not None and s['vega'] > 0:
            legs[tk] = s
    if ix is None or len(legs) < 6:
        i += 1; continue
    n = {tk: ix['vega'] / len(legs) / s['vega'] for tk, s in legs.items()}     # units of each name straddle
    pay_i = abs(Q.close[e] - ix['K']); pay_n = sum(n[tk] * abs(bt.t[tk].close[e] - s['K']) for tk, s in legs.items())
    mid = lambda s: (s['bid'] + s['ask']) / 2
    w = 1 / len(legs); sig = np.array([s['iv'] for s in legs.values()])
    rho = (ix['iv'] ** 2 - (w * w * sig * sig).sum()) / ((w * sig).sum() ** 2 - (w * w * sig * sig).sum())
    rows.append(dict(date=f, names=len(legs), rho=rho, iv_ix=ix['iv'], iv_names=sig.mean(),
                     short=(ix['bid'] - pay_i + pay_n - sum(n[tk] * s['ask'] for tk, s in legs.items())) / ix['S'] * 100,
                     reverse=(pay_i - ix['ask'] + sum(n[tk] * s['bid'] for tk, s in legs.items()) - pay_n) / ix['S'] * 100,
                     short_mid=(mid(ix) - pay_i + pay_n - sum(n[tk] * mid(s) for tk, s in legs.items())) / ix['S'] * 100,
                     cost=(ix['ask'] - ix['bid'] + sum(n[tk] * (s['ask'] - s['bid']) for tk, s in legs.items())) / ix['S'] * 100))
    i = k + 1
r = pd.DataFrame(rows).set_index('date')
r['hi_rho'] = r.rho > r.rho.expanding(6).quantile(0.67).shift(1)
r['half'] = np.where(r.index.year <= 2023, 'IS<=2023', 'OOS 2024+')


def summ(g):
    return pd.Series({'trades': len(g), **{f'{c} mean': g[c].mean() for c in ('short', 'reverse', 'short_mid')},
                      'short t': g.short.mean() / g.short.std() * np.sqrt(len(g)) if len(g) > 1 else np.nan,
                      'mid t': g.short_mid.mean() / g.short_mid.std() * np.sqrt(len(g)) if len(g) > 1 else np.nan,
                      'short win %': (g.short > 0).mean() * 100, 'cost': g.cost.mean()}).round(3)


print(f"implied corr: mean {r.rho.mean():.2f}, range {r.rho.min():.2f}..{r.rho.max():.2f}; QQQ IV {r.iv_ix.mean():.3f} vs names {r.iv_names.mean():.3f}")
out = {'all': summ(r), **{h: summ(g) for h, g in r.groupby('half')},
       'hi rho': summ(r[r.hi_rho]), 'not hi rho': summ(r[~r.hi_rho])}
print(pd.DataFrame(out).T.to_string())
print(r[['names', 'rho', 'short', 'short_mid']].round(3).tail(8).to_string())
