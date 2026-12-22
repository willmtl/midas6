"""Final QQQ wheel with the VIX term structure (FRED VIXCLS / VXVCLS = VIX / VIX3M, prior close: FRED lag 1): backwardation (> 1) is
stress, deep contango (< 0.85) is calm. Put delta, new puts and put size by the ratio. IS <= 2023, OOS 2024+."""
import dataclasses
import pandas as pd
from engine import data
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
TS = (data.fred('VIXCLS') / data.fred('VXVCLS')).shift(1).reindex(sess).ffill()   # FRED posts the next day: yesterday's ratio (as wheel_vrp_gate)
ER = ~earnings_block(bt.sessions)
base = dict(calls=rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=ER)
s = lambda m, a, b: pd.Series(b, sess).where(~m, a)   # a where m, else b
V = {'final wheel': {}, 'no new put in backwardation (> 1)': dict(puts=ER & ~(TS > 1)),
     'put delta 0.10 in backwardation': dict(pd_=s(TS > 1, 0.10, 0.20)), 'put delta 0.30 in backwardation': dict(pd_=s(TS > 1, 0.30, 0.20)),
     'put delta 0.30 in deep contango (< 0.85)': dict(pd_=s(TS < 0.85, 0.30, 0.20)),
     'puts on 1.5x cash in deep contango': dict(lev=s(TS < 0.85, 1.5, 1.0)), 'puts on 1.5x cash unless backwardation': dict(lev=s(TS > 1, 1.0, 1.5)),
     'puts on 1.5x cash always (control)': dict(lev=1.5)}
f = lambda v: (lambda x: f"{x['cagr'] * 100:6.2f} / {x['sharpe']:.2f} / {x['max_dd'] * 100:6.2f}")(stats(v))
print(f"VIX/VIX3M: > 1 on {(TS > 1).mean():.1%} of days, < 0.85 on {(TS < 0.85).mean():.1%}")
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
for k, v in V.items():
    e = wheel(bt, 'QQQ', **(base | v))[0].reindex(sess)
    print(f"{k:42s} {f(e)} | {f(e[IS])} | {f(e[OOS])}")
