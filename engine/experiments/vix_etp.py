"""Short VIX-ETP vol, filtered: (a) short VXX / long SVXY only when VIX < its 50-day average and VIX < VIX3M
(contango proxy), else T-bills, vs always on; (b) monthly ~30 DTE VXX bear call spreads (short 0.30d, long 0.10d)
under the same filter vs always, sold at the bid / bought at the ask, settled at intrinsic on the expiry close.
FRED VIX/VIX3M post a day late: signal from day t-1's values, known at the close of t, position from t+1. Short VXX = -1x rebalanced daily, cash at the T-bill rate, borrow
3%/yr (assumption). Start 2019-06 (VXXB took the VXX ticker in 2019; SVXY is -0.5x since 2018).
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/vix_etp.py"""
import numpy as np, pandas as pd
from engine import data, vol
from engine.metrics import stats

START, BORROW = pd.Timestamp('2019-06-03'), 0.03
vix, vix3m = data.fred('VIXCLS'), data.fred('VXVCLS')
tb = data.fred('DTB3') / 100
vxx, svxy = data.bars('VXX', '2019-01-01'), data.bars('SVXY', '2019-01-01')
idx = vxx.index[vxx.index >= START]
vix, vix3m, tb = (s.reindex(vxx.index, method='ffill') for s in (vix, vix3m, tb))
sig = (vix < vix.rolling(50).mean()) & (vix < vix3m)
on = sig.shift(2).fillna(False).astype(bool)   # FRED VIX posts a day late: t-1's value known at t, position from t+1
cash = tb.shift(1).fillna(0) / 252
r_short = -vxx.adj_close.pct_change() + cash - BORROW / 252
r_svxy = svxy.adj_close.pct_change().reindex(vxx.index)


def row(name, r):
    r = r.reindex(idx).fillna(0)
    out = {'': name}
    for k, m in (('all', r.index >= START), ('IS', r.index.year <= 2023), ('OOS', r.index.year >= 2024)):
        x = r[m]; p0 = vxx.index[vxx.index < x.index[0]][-1]   # base 1.0 at the prior close keeps day one's return
        s = stats(pd.concat([pd.Series([1.0], [p0]), (1 + x).cumprod()]))
        out[k] = f"{s['cagr'] * 100:.1f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:.1f}"
    out['worst month'] = round(((1 + r).resample('ME').prod() - 1).min() * 100, 1)
    return out


print(f"days on: {on.reindex(idx).mean() * 100:.0f}%   cols: CAGR / Sharpe / max DD")
print(pd.DataFrame([row('T-bills', cash), row('short VXX always', r_short), row('short VXX filtered', r_short.where(on, cash)),
                    row('long SVXY always', r_svxy), row('long SVXY filtered', r_svxy.where(on, cash))]).to_string(index=False))

# (b) bear call spreads, one per month, entry on the month's first session, held to expiry
chain = pd.concat([data.chain_eod('VXX', y) for y in range(2020, 2027)])
chain = chain[(chain.right == 'C') & (chain.bid > 0)]
by_day = dict(tuple(chain.groupby('date')))
splits = pd.to_datetime(data.splits('VXX').execution_date)
S = vxx.close
rows = []
for d in pd.Series(S.index[S.index >= '2020-01-01']).groupby(S.index[S.index >= '2020-01-01'].to_period('M')).first():
    g = by_day.get(d)
    if g is None:
        continue
    g = g.assign(dte=(g.expiration - d).dt.days)
    exp = g.expiration.iloc[(g.dte - 30).abs().argmin()]
    if exp > S.index[-1] or abs((exp - d).days - 30) > 10 or ((splits > d) & (splits <= exp)).any():
        continue
    g = g[g.expiration == exp].copy()
    T, s0 = (exp - d).days / 365, S[d]
    g['delta'] = [vol.bs_delta(s0, k, T, vol.implied_vol((b + a) / 2, s0, k, T, 'C', tb[d]), 'C', tb[d])
                  for k, b, a in zip(g.strike, g.bid, g.ask)]
    g = g[g.delta.notna()]
    sh, lg = (g.iloc[(g.delta - x).abs().argmin()] for x in (0.30, 0.10))
    if lg.strike <= sh.strike:
        continue
    st = S[S.index <= exp].iloc[-1]
    credit, width = sh.bid - lg.ask, lg.strike - sh.strike
    pnl = credit - max(st - sh.strike, 0) + max(st - lg.strike, 0)
    rows.append(dict(date=d, on=bool(sig.shift(1).fillna(False)[d]),   # FRED lag 1: the prior day's VIX at d's close
                     credit_mid=(sh.bid + sh.ask - lg.bid - lg.ask) / 2 / width * 100, ret=pnl / (width - credit) * 100,
                     tbill=tb[d] * 30 / 365 * 100))
b = pd.DataFrame(rows)


def summ(name, x):
    t = x.ret.mean() / x.ret.std() * np.sqrt(len(x)) if len(x) > 1 else np.nan
    return {'': name, 'trades': len(x), 'mean % of risk': round(x.ret.mean(), 2), 't': round(t, 2),
            'win %': round((x.ret > 0).mean() * 100), 'worst': round(x.ret.min(), 1), 'T-bill %': round(x.tbill.mean(), 2),
            'IS mean': round(x[x.date.dt.year <= 2023].ret.mean(), 2), 'OOS mean': round(x[x.date.dt.year >= 2024].ret.mean(), 2)}


print('\nVXX bear call spread 0.30/0.10d ~30 DTE, monthly, P&L in % of max risk per trade')
print(pd.DataFrame([summ('always', b), summ('filter on', b[b.on]), summ('filter off', b[~b.on])]).to_string(index=False))
