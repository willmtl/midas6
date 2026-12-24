"""Final wheel at 1.0-2.0x put leverage with the margin loan priced as IBKR margin (rate + 1.5% / + 1.0%) or as an SPX
box-spread loan (rate + 0.4%, ~ T-bill plus a small spread, before box commissions). Asks whether cheaper financing
moves the leveraged wheel's Sharpe above the 1.0x wheel."""
import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
base = dict(calls=rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=208_627,
            puts=~pd.Series(earnings_block(bt.sessions), sess))
f = lambda x: f"{x['cagr'] * 100:6.2f} / {x['sharpe']:.2f} / {x['max_dd'] * 100:6.2f}"
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
for L in (1.0, 1.2, 1.5, 2.0):
    for name, b in (('IBKR +1.5%', 0.015), ('IBKR +1.0%', 0.01), ('box +0.4%', 0.004)):
        w = wheel(bt, 'QQQ', **(base | dict(lev=L, borrow=b)))
        e = w[0].reindex(sess).ffill()
        print(f"{L:.1f}x {name:12s} {f(stats(e))} | {f(stats(e[IS]))} | {f(stats(e[OOS]))}", flush=True)
