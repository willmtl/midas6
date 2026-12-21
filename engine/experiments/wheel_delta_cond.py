"""Final QQQ wheel with the put delta moved by market state at the close: distance from the all-time high, the day's
move, the 5- and 10-day move. Default 0.20; the condition sets another delta. IS <= 2023, OOS 2024+."""
import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
adj = bt.t['QQQ'].ind.adj
off = (adj / adj.cummax() - 1).reindex(sess).ffill()          # all-time high on adjusted closes (data from 2020-03 minus lookback)
r1, r5, r10 = (adj.pct_change(n).reindex(sess).ffill() for n in (1, 5, 10))
base = dict(calls=rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~earnings_block(bt.sessions))
C = {'day < -1%': r1 < -.01, 'day < -2%': r1 < -.02, '5d < -3%': r5 < -.03, '5d < -5%': r5 < -.05, '10d < -5%': r10 < -.05,
     'off ATH > 5%': off < -.05, 'off ATH > 10%': off < -.10, 'off ATH > 20%': off < -.20, 'within 2% of ATH': off > -.02}
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
e = wheel(bt, 'QQQ', **base)[0].reindex(sess); print(f"{'final wheel 0.20':34s} {f(e)} | {f(e[IS])} | {f(e[OOS])}")
for k, c in C.items():
    print(f"{k}: {c.mean():.0%} of days")
    for dl in (0.10, 0.30, 0.40):
        e = wheel(bt, 'QQQ', **(base | dict(pd_=pd.Series(0.20, sess).where(~c, dl))))[0].reindex(sess)
        print(f"  {k + f' -> {dl:.2f}':32s} {f(e)} | {f(e[IS])} | {f(e[OOS])}")
