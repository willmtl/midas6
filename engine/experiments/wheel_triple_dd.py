"""(1) Realized vol of QQQ vs other ETFs / mega caps, (2) the QQQ wheel on IWM (vol close to QQQ's), (3) single-name wheels with
a two-level DD gate: call leg fires when the stock's DD score vs QQQ is red, vs QQQ OR QQQ's score vs SPY red ("hold only when
both green"), or both red. Best wheel config (down+intra +roll, 7-day, 0.20 puts, 0.50 calls), $208,623, 2020-03 on.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/wheel_triple_dd.py"""
import dataclasses
import pandas as pd
from engine import data, indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats

CAP = 208623   # same start as wheel_ideas (300k CAD)
NAMES = ('AAPL', 'MSFT', 'NVDA', 'AMZN', 'GOOGL', 'META', 'TSLA')
VOL = ('QQQ', 'SPY', 'DIA', 'IWM', 'XLK', 'VGT', 'SMH', 'XLG', 'OEF', 'ARKK') + NAMES
r = pd.DataFrame({k: data.bars(k, start='2020-03-02').adj_close.pct_change() for k in VOL})
print('realized vol, annualized %\n', pd.DataFrame({'2020-03+': r.std(), '2023+': r['2023':].std(), 'beta to QQQ': r.cov().QQQ / r.QQQ.var()}
      ).assign(**{'2020-03+': lambda d: d['2020-03+'] * 1587.45, '2023+': lambda d: d['2023+'] * 1587.45}).round(2).to_string(), flush=True)  # 100*sqrt(252)

W = lambda tk, c: stats(wheel(bt, tk, c, True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP)[0])
row = lambda s: dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100, c20_22=s['cagr 2020-22'] * 100, c23=s['cagr 2023+'] * 100)
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ', 'IWM') + NAMES), '2020-03-02')
res = {(k, 'wheel'): row(W(k, rules(bt, k)['down+intra'])) for k in ('QQQ', 'IWM')}
q, qred = bt.t['QQQ'].ind.adj, bt.t['QQQ'].ind.isortino < 0
for tk in NAMES:
    x, b = bt.t[tk].ind, bt.t[tk].bars
    base = (x.adj < ind.ema(x.adj, 50)) & (x.adj < b.adj_open)
    sred = ind.independent(x.adj, q.reindex(x.index), bt.cfg.stock).isortino < 0
    qr = qred.reindex(x.index, fill_value=False)
    for k, c in {'stock vs QQQ red': base & sred, 'either red': base & (sred | qr), 'both red': base & sred & qr}.items():
        res[(tk, k)] = row(W(tk, c))
    print(tk, 'done', flush=True)
df = pd.DataFrame(res).T
print(df.round(2).to_string())
print('avg over names\n', df.drop(['QQQ', 'IWM'], level=0).groupby(level=1).mean().round(2).to_string())
