"""The final wheel rules on TLT (20y+ Treasuries) instead of QQQ: 7-day 0.20-delta puts, 0.50-delta calls on
down+intra, +roll; no earnings skip. Also 50/50 capital split QQQ wheel + TLT wheel. vs QQQ final, TLT buy-and-hold."""
import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block
from engine.experiments.income_etfs import total_return

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ', 'TLT')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
OOS = slice('2023-12-29', None)   # from the 2023 year-end close
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
kw = dict(roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5)
q = wheel(bt, 'QQQ', calls=rules(bt, 'QQQ')['down+intra'], cap=CAP, puts=~earnings_block(bt.sessions), **kw)[0].reindex(sess)
for dl in (0.20, 0.30):
    e, lg = wheel(bt, 'TLT', calls=rules(bt, 'TLT')['down+intra'], cap=CAP, **(kw | dict(pd_=dl)))[:2]; e = e.reindex(sess)
    print(f"  {f'TLT wheel put {dl:.2f}':28s} {f(e)} | {f(e[OOS])}  log {len(lg)}  corr w/ QQQ wheel {e.pct_change().corr(q.pct_change()):.2f}")
    if dl == 0.20: t = e
print(f"  {'QQQ wheel (final)':28s} {f(q)} | {f(q[OOS])}")
h = total_return('TLT', '2020-01-01')[0].reindex(sess).ffill()   # ind.adj is split-only: TLT's ~3%/yr coupon missing
print(f"  {'TLT buy and hold':28s} {f(h)} | {f(h[OOS])}")
m = (q.pct_change().fillna(0) * .5 + t.pct_change().fillna(0) * .5).add(1).cumprod(); print(f"  {'50/50 QQQ + TLT wheel':28s} {f(m)} | {f(m[OOS])}")
m = (q.pct_change().fillna(0) * .8 + t.pct_change().fillna(0) * .2).add(1).cumprod(); print(f"  {'80/20 QQQ + TLT wheel':28s} {f(m)} | {f(m[OOS])}")
