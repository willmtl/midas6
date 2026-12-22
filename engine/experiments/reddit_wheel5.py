"""Reddit post (3 months, $8,200 premium): wheel on RKT/JETS/AAPL/CCL/PLTR, standalone vs buy-hold of each name and SPY, 2021+."""
import dataclasses, pandas as pd
from engine import data
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats
from engine.experiments.income_etfs import total_return
N = ('RKT', 'JETS', 'AAPL', 'CCL', 'PLTR')
bt = Backtest(dataclasses.replace(Config(), universe=N), '2021-01-04')
f = lambda e: (lambda s: f"{s['cagr']*100:6.1f} / {s['sharpe']:.2f} / {s['max_dd']*100:6.1f}")(stats(e.dropna()))
print('cagr / sharpe / max dd   wheel (0.25 put, 0.20 call, 30 DTE, calls every day) | buy-hold')
for t in N:
    try:
        e = wheel(bt, t, rules(bt, t)['down'] | True)[0]
        bh = total_return(t, "2021-01-01")[0].reindex(e.index)
        print(f"{t:5s} from {e.index[0].date()}  wheel {f(e)} | B&H {f(bh)} | wheel 2021-22 {f(e[:'2022'])}  2023+ {f(e['2022-12-30':])}")
    except Exception as x: print(t, 'ERR', type(x).__name__, str(x)[:150])
spy = total_return("SPY", "2021-01-01")[0]['2021-01-04':]
print(f"SPY   B&H {f(spy)} | 2021-22 {f(spy[:'2022'])}  2023+ {f(spy['2022-12-30':])}")

# same names on the final QQQ wheel rules (down+intra calls at 0.5 delta, 0.20 put, 7 DTE, rolls, no puts before own earnings; JETS: mega-cap block)
from engine.experiments.wheel import earnings_block
print('final QQQ wheel rules on each name')
for t in N:
    try:
        blk = earnings_block(bt.sessions, names=(t,) if t != 'JETS' else ("AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL"))
        e = wheel(bt, t, rules(bt, t)['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, puts=~blk)[0]
        print(f"{t:5s} qqq-rules {f(e)} | 2021-22 {f(e[:'2022'])}  2023+ {f(e['2022-12-30':])}")
    except Exception as x: print(t, 'ERR', type(x).__name__, str(x)[:150])
