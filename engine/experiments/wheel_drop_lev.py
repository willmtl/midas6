"""Final QQQ wheel: (a) put delta set by the sale day's / week's move on a finer grid, (b) margin (lev > 1) only on puts
sold after a down day or week, vs constant leverage. Sizing is decided at the put's sale. IS <= 2023, OOS 2024+."""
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
r1, r5 = (adj.pct_change(n).reindex(sess).ffill() for n in (1, 5))
base = dict(calls=rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~earnings_block(bt.sessions))
C = {'day < -0.5%': r1 < -.005, 'day < -1%': r1 < -.01, 'day < -1.5%': r1 < -.015, 'day < -2%': r1 < -.02,
     '5d < -2%': r5 < -.02, '5d < -3%': r5 < -.03, '5d < -5%': r5 < -.05}
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
run = lambda **k: wheel(bt, 'QQQ', **(base | k))[0].reindex(sess)
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
for lv in (1.0, 1.25, 1.5):
    e = run(lev=lv); print(f"  {f'constant lev {lv}':32s} {f(e)} | {f(e[IS])} | {f(e[OOS])}")
for k, c in C.items():
    print(f"{k}: {int(c.sum())} days")
    for dl in (0.25, 0.30, 0.35):
        e = run(pd_=pd.Series(0.20, sess).where(~c, dl)); print(f"  {f'delta {dl:.2f}':32s} {f(e)} | {f(e[IS])} | {f(e[OOS])}")
    for lv in (1.5, 2.0):
        e = run(lev=pd.Series(1.0, sess).where(~c, lv)); print(f"  {f'lev {lv}':32s} {f(e)} | {f(e[IS])} | {f(e[OOS])}")
