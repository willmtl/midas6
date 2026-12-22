"""Split the wheel into 3 equal tranches with different put expiries or deltas (calls 7 DTE), summed. $10M
(rounding-free) and $208,623 (3 tranches of ~$69.5k: 1 contract each at a ~$610 strike). IS <= 2023, OOS 2024+."""
import dataclasses, inspect
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied

A = 'if sess_dte and right == "P" else dte, (dl'
SRC = inspect.getsource(WH.wheel); assert SRC.count(A) == 1
exec(SRC.replace(A, 'if sess_dte and right == "P" else (dte if right == "P" else 7), (dl'), WH.__dict__)   # put DTE only
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
base = dict(calls=WH.rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, puts=~WH.earnings_block(bt.sessions))
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(WH.stats(v))
M = {'single 7 DTE 0.20': [{}],
     'DTE 6/7/8': [dict(dte=n) for n in (6, 7, 8)], 'DTE 5/7/9': [dict(dte=n) for n in (5, 7, 9)],
     'DTE 4/7/10': [dict(dte=n) for n in (4, 7, 10)], 'DTE 7/14/21': [dict(dte=n) for n in (7, 14, 21)],
     'delta 0.15/0.20/0.25': [dict(pd_=x) for x in (.15, .20, .25)], 'delta 0.10/0.20/0.30': [dict(pd_=x) for x in (.10, .20, .30)],
     'DTE 6/7/8 x delta 0.15/0.20/0.25': [dict(dte=n, pd_=x) for n, x in ((6, .25), (7, .20), (8, .15))]}
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd', flush=True)
for cap in (10_000_000, 208_623):
    for k, vs in M.items():
        e = sum(WH.wheel(bt, 'QQQ', **(base | v | dict(cap=cap / len(vs))))[0].reindex(sess).ffill() for v in vs)
        print(f"${cap:>10,} {k:34s} {f(e)} | {f(e[IS])} | {f(e[OOS])}", flush=True)
