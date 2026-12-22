"""Final wheel settings (down+intra calls, 0.20d 7DTE puts, 0.50 calls, earnings skip) on TQQQ vs QQQ, and QQQ on margin.
Rechecks the 2026-12-12 TQQQ test (older wheel) on the final wheel. IS <= 2023, OOS 2024+."""
import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block
from engine.experiments.income_etfs import total_return

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ', 'TQQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
ER = ~earnings_block(bt.sessions)
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
yr = lambda v: (v.groupby(v.index.year).last() / v.groupby(v.index.year).last().shift(1, fill_value=v.iloc[0]) * 100 - 100).round(1)
run = lambda tk, **k: wheel(bt, tk, rules(bt, tk)['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=ER, **k)[0].reindex(sess).ffill()
V = {'QQQ (final wheel)': run('QQQ'), 'TQQQ': run('TQQQ'), 'TQQQ, put delta 0.10': wheel(bt, 'TQQQ', rules(bt, 'TQQQ')['down+intra'], True, 0.10, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=ER)[0].reindex(sess).ffill(),
     'QQQ on 1.5x margin': run('QQQ', lev=1.5), 'QQQ on 2x margin': run('QQQ', lev=2.0)}
for k in ('QQQ', 'TQQQ'): V[f'{k} buy-hold'] = (lambda v: v / v.iloc[0] * CAP)(total_return(k, '2020-01-01')[0].reindex(sess).ffill())   # ind.adj is split-only: no dividends
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
for k, v in V.items(): print(f'{k:24s} {f(v)} | {f(v[IS])} | {f(v[OOS])}  ', yr(v).to_dict())
# margin financed with SPX box spreads (~T-bills + 0.3%) instead of broker margin (T-bills + 1%); shortcut: flat spread, no box roll cost
for lv in (1.5, 2.0):
    v = run('QQQ', lev=lv, borrow=0.003)
    print(f'QQQ {lv}x, box financing     {f(v)} | {f(v[IS])} | {f(v[OOS])}  ', yr(v).to_dict())
