"""Put-write only in a panic: sell a ~30 DTE SPY / QQQ put (0.30d or 0.20d) cash-secured when the prior close had VIX > 30
or SPY >= 10% under its 252-session high, vs always-on put-write and buy-hold. Sold at the bid, held to expiry, settled
at intrinsic on the expiry close (= assigned and sold there), marked at mid daily, idle cash at the T-bill rate.
Ends 2025-12-31 (the running year's chain would be re-fetched). Sharpe at rf 0, as in wheel.py.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/panic_putwrite.py"""
import dataclasses, numpy as np, pandas as pd
from engine import data
from engine.backtest import Backtest, pick
from engine.config import Config
from engine.experiments.income_etfs import total_return

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02', '2025-12-31')
vix = data.fred('VIXCLS').reindex(bt.sessions, method='ffill')
spy = bt.spy_close
dd = (spy / spy.rolling(252, min_periods=1).max() - 1).reindex(bt.sessions)
TRIG = {'always': lambda d: True, 'VIX>30': lambda d: vix[d] > 30, 'SPY -10%': lambda d: dd[d] <= -0.10}


def run(tk, delta, trig):
    t = bt.t[tk]; S = t.close; sess = [d for d in bt.sessions if d in S.index]
    cash, pos, curve, n, days_in = 1.0, None, {}, 0, 0
    for i, d in enumerate(sess):
        if i:
            cash *= 1 + bt.rate[sess[i - 1]] / 252
        if pos and d >= pos['exp_s']:                      # settle on the last session on/before expiry
            cash -= pos['q'] * max(pos['K'] - S[d], 0); pos = None
        elif pos is None and i and TRIG[trig](sess[i - 1]):
            p = pick(t.surface(d, 'P', bt.rate[d]), delta, 30, (delta - 0.1, delta + 0.1), bt.cfg.costs)
            if p is not None:
                k = np.searchsorted(sess, p.expiration, side='right') - 1
                q = cash / p.strike; cash += q * p.bid; n += 1
                pos = dict(K=p.strike, exp=p.expiration, q=q, last=(p.bid + p.ask) / 2,   # expiry past the data end: never settled, marked at mid
                           exp_s=sess[k] if p.expiration <= sess[-1] else pd.Timestamp.max)
        mark = 0.0
        if pos:
            days_in += 1
            qt = t.quote(d, 'P', pos['K'], pos['exp'])
            if qt:
                pos['last'] = (qt[0] + qt[1]) / 2
            mark = pos['q'] * pos['last']   # missing quote: carry the last mid, not intrinsic
        curve[d] = cash - mark
    return pd.Series(curve), n, days_in / len(sess)


def st(e):
    r = e.pct_change().dropna(); yrs = len(r) / 252
    return [(e.iloc[-1] / e.iloc[0]) ** (1 / yrs) - 1, r.mean() / r.std() * 252 ** .5, (e / e.cummax() - 1).min()]


WIN = {'all': ('2020-03-02', '2025-12-31'), '2021+': ('2020-12-31', '2025-12-31'),   # from the prior year-end close
       'IS<=2023': ('2020-03-02', '2023-12-31'), 'OOS 2024+': ('2023-12-29', '2025-12-31')}
rows = []
for tk in ('SPY', 'QQQ'):
    bh = total_return(tk, '2019-01-01')[0].reindex(bt.sessions).dropna()   # with dividends (adj_close is split-only)
    rows.append(dict(name=f'{tk} buy-hold', trades=0, invested=1.0,
                     **{w: '%.1f/%.2f/%.1f' % tuple(x * k for x, k in zip(st(bh[a:b]), (100, 1, 100))) for w, (a, b) in WIN.items()}))
    for trig in TRIG:
        for delta in (0.30, 0.20):
            e, n, inv = run(tk, delta, trig)
            rows.append(dict(name=f'{tk} {delta:.2f}d {trig}', trades=n, invested=round(inv, 2),
                             **{w: '%.1f/%.2f/%.1f' % tuple(x * k for x, k in zip(st(e[a:b]), (100, 1, 100))) for w, (a, b) in WIN.items()}))
print('CAGR % / Sharpe / maxDD %')
print(pd.DataFrame(rows).set_index('name').to_string())
