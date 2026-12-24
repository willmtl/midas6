"""Put expiry grid with the calls kept at 7 DTE (wheel_dte.py moved both): is the 7-DTE peak a put or a call effect?"""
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
base = dict(calls=WH.rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=208_623, puts=~WH.earnings_block(bt.sessions))
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(WH.stats(v))
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd', flush=True)
for n in (3, 5, 6, 7, 8, 9, 10, 14):
    e, log = WH.wheel(bt, 'QQQ', **(base | dict(dte=n)))[:2]
    e = e.reindex(sess)
    print(f"put {n:2d} DTE, calls 7   {f(e)} | {f(e[IS])} | {f(e[OOS])}", flush=True)
