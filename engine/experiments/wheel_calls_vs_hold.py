"""Does the wheel's covered call beat holding the assigned shares? Final wheel (wheel_call_tiers.py base); only the call
rule changes: never sell a call (assigned shares held, puts resume only if shares leave), the live rule (0.50 delta on
down+intra days), and a 0.50 call every day. Plus tails of daily returns. IS <= 2023, OOS 2024+."""
import dataclasses
import pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, stats, earnings_block

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)
x, b = bt.t['QQQ'].ind, bt.t['QQQ'].bars
f = lambda e: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(e))
base = dict(roll=True, pd_=0.20, dte=7, exp_same=True, cap=208_627, puts=~pd.Series(earnings_block(bt.sessions), sess))
sig = (x.adj < ind.ema(x.adj, 50)) & (x.isortino < 0) & (x.adj < b.adj_open)
every = pd.Series(True, x.index)

for name, calls in [('never sell a call (hold shares)', ~every), ('live: 0.50 on down+intra, else none', sig),
                    ('0.50 every day', every)]:
    e = wheel(bt, 'QQQ', calls.reindex(sess).fillna(False).astype(bool), cd=0.5, **base)[0].reindex(sess).ffill()
    r = e.pct_change().dropna().sort_values()
    print(f"  {name:38s} {f(e)} | {f(e[IS])} | {f(e[OOS])} | worst10d {r.iloc[:10].sum()*100:6.1f} best10d {r.iloc[-10:].sum()*100:5.1f}"
          f" CAGR w/o best10d {((e.iloc[-1]/e.iloc[0]) / (1 + r.iloc[-10:]).prod()) ** (252/len(r)) * 100 - 100:6.2f}", flush=True)
