"""Sharpe-3 round 41: wheel items on the live QQQ wheel (wheel_held_spread.py settings at lev 1), cached chains only.
18 weekend theta: sell puts only on Friday / only on Monday signals. 1 fixed-premium strike: the 7d put whose mid / spot is
nearest a fixed target instead of the 0.20 delta. Writes each variant's daily return to _wheel_r41.csv (cwd) for backend/sharpe3_round41.py."""
import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, earnings_block

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
base_puts = ~pd.Series(earnings_block(bt.sessions), sess)
run = lambda **k: wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=208_627, lev=1.0,
                        **{'puts': base_puts, **k})[0]


def premium(q):
    def choose(f, right, g, sh, cash):
        if right != 'P':
            return None
        g = g[(g.bid > 0) & (g.delta.abs() <= 0.5)]
        if not len(g):
            return None
        dte = (pd.to_datetime(g.expiration) - pd.Timestamp(f)).dt.days
        g = g[dte == dte.iloc[(dte - 7).abs().argmin()]]
        row = g.loc[((g.bid + g.ask) / 2 / g.spot - q).abs().idxmin()]
        return row, int(cash // (row.strike * 100))
    return choose


V = {'live': {}, 'puts Friday only': {'puts': base_puts & (sess.weekday == 4)}, 'puts Monday only': {'puts': base_puts & (sess.weekday == 0)}}
V.update({f'premium {q:.2%}': {'choose': premium(q)} for q in (.002, .003, .004, .006)})
out = {}
for name, k in V.items():
    out[name] = run(**k).pct_change()
    print(name, 'done', flush=True)
pd.DataFrame(out).to_csv('_wheel_r41.csv')
