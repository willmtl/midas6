"""Laddered final wheel: capital split into N tranches, each started k sessions later (k = 0..N-1), so the 7-day puts
expire on different days and the path dependence of one weekly cycle averages out. $10M so contract rounding is
negligible (a $208k account cannot ladder: one QQQ contract needs ~$60k). IS <= 2023, OOS 2024+."""
import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 10_000_000
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
calls, ER = rules(bt, 'QQQ')['down+intra'], ~earnings_block(bt.sessions)
f = lambda v: (lambda x: f"{x['cagr'] * 100:6.2f} / {x['sharpe']:.2f} / {x['max_dd'] * 100:6.2f}")(stats(v))


def tranche(k, cap):   # no new put before session k; T-bills until then
    p = ER & pd.Series(range(len(sess)), sess).ge(k)
    return wheel(bt, 'QQQ', calls, True, 0.20, dte=7, exp_same=True, cd=0.5, cap=cap, puts=p)[0].reindex(sess)


print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
T = {k: tranche(k, CAP / 5) for k in range(5)}
for k, v in T.items(): print(f"{f'tranche start +{k}':30s} {f(v)} | {f(v[IS])} | {f(v[OOS])}")
for n in (1, 2, 3, 5):
    v = sum(T[k] for k in range(n)) * 5 / n
    print(f"{f'ladder of {n}':30s} {f(v)} | {f(v[IS])} | {f(v[OOS])}")
