"""New puts only on one weekday (7 DTE, so they expire on that weekday; Friday = the regular weekly), and the bid/ask
spread of a 0.20-delta ~7-day QQQ put by expiry weekday. QQQ had Mon/Wed/Fri expiries before late 2022 (Tue/Thu
missing: those runs pick a 6- or 8-day expiry then), so OOS 2024+ is the clean comparison."""
import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
er = ~WH.earnings_block(bt.sessions)
base = dict(calls=WH.rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=208_623, puts=er)
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(WH.stats(v))
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd', flush=True)
e = WH.wheel(bt, 'QQQ', **base)[0].reindex(sess); print(f"{'any day (final)':20s} {f(e)} | {f(e[IS])} | {f(e[OOS])}", flush=True)
for i, wd in enumerate(('Mon', 'Tue', 'Wed', 'Thu', 'Fri')):
    e = WH.wheel(bt, 'QQQ', **(base | dict(puts=er & pd.Series(sess.dayofweek == i, sess).shift(-1, fill_value=False))))[0].reindex(sess)   # signal day before: puts fill next session
    print(f"{'puts on ' + wd:20s} {f(e)} | {f(e[IS])} | {f(e[OOS])}", flush=True)
t, rows = bt.t['QQQ'], []
for d in sess[sess >= '2023-01-01']:
    p = t.surface(d, 'P', bt.rate[d])
    if p is None or p.empty: continue
    g = p[(p.dte - 7).abs() <= 1]
    for ex, q in g.groupby('expiration'):
        r = q.iloc[(q.delta.abs() - .20).abs().argmin()]
        if r.bid > 0: rows.append(dict(wd=pd.Timestamp(ex).day_name()[:3], sp=(r.ask - r.bid) / ((r.ask + r.bid) / 2) * 100, cents=(r.ask - r.bid) * 100, vol=r.get('volume', float('nan')), oi=r.get('open_interest', float('nan'))))
v = pd.DataFrame(rows)
print('\n0.20-delta put, 6-8 days, 2023+: spread by expiry weekday')
print(v.groupby('wd')[['sp', 'cents', 'vol', 'oi']].agg(['mean', 'median']).round(2).to_string())
