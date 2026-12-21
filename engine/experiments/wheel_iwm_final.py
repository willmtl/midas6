"""Final live wheel config (7d 0.20-delta puts +roll, exp_same, 0.50-delta calls on down+intra, mega-cap earnings skip) run
on IWM next to QQQ, with buy-and-hold, Sortino and per-year returns (2022 = bear year)."""
import dataclasses
import numpy as np
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ', 'IWM')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
earn = ~pd.Series(earnings_block(bt.sessions), sess)
f = lambda x: f"{x['cagr'] * 100:6.2f} / {x['sharpe']:.2f} / {x['max_dd'] * 100:6.2f}"
def sortino(e):
    r = e.pct_change().dropna()
    return r.mean() / np.sqrt((np.minimum(r, 0) ** 2).mean()) * np.sqrt(252)
print('cagr / sharpe / max dd | sortino | per year')
for sym in ('QQQ', 'IWM'):
    for name, p in (('earnings skip', earn), ('no skip', None)):
        e = wheel(bt, sym, calls=rules(bt, sym)['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=208_627, puts=p)[0].reindex(sess).ffill()
        yl = e.groupby(e.index.year).last(); yr = yl / yl.shift().fillna(e.iloc[0]) - 1   # from the prior year-end, not the first session
        print(f"{sym} wheel {name:13s} {f(stats(e))} | {sortino(e):.2f} | " + ' '.join(f"{y} {v * 100:+.0f}" for y, v in yr.items()), flush=True)
    bh = bt.t[sym].ind.adj.reindex(sess).ffill()
    yl = bh.groupby(bh.index.year).last(); yr = yl / yl.shift().fillna(bh.iloc[0]) - 1
    print(f"{sym} buy-hold           {f(stats(bh))} | {sortino(bh):.2f} | " + ' '.join(f"{y} {v * 100:+.0f}" for y, v in yr.items()), flush=True)
