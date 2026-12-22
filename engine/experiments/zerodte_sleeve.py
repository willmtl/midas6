"""The 15:00 0DTE index condor/spread (zerodte.py rows, IBKR fees inside) as an overlay on the final QQQ wheel: each
session risk f of equity (width - credit) on the trade, P&L added to the wheel's daily return. The condor's margin is
its max loss, paid from the wheel's idle cash / margin. Also the condor book alone. IS <= 2023, OOS 2024+.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/zerodte_sleeve.py zerodte_SPXW_w10_f1.25_5m"""
import sys, dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
ws = pd.DatetimeIndex(bt.sessions)
e = wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~earnings_block(bt.sessions))[0].reindex(ws)
rw = e.pct_change().fillna(0)['2021':]
df = pd.read_parquet(f'/app/engine/.cache/{sys.argv[1]}.parquet')
eq = lambda r: pd.concat([pd.Series([1.0], [r.index[0] - pd.Timedelta(days=1)]), (1 + r).cumprod()])   # base 1.0 before day one, so its return counts
f = lambda r: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(eq(r)))
row = lambda k, r: print(f"{k:34s} {f(r)} | {f(r[:'2023'])} | {f(r['2024':])}")
print('[all 2021+ | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
row('final wheel', rw)
tb = pd.Series({d: bt.rate.get(d, 0) / 252 for d in rw.index})
for L in (1.25, 1.5):   # matched-DD reference: plain wheel leverage, borrow at T-bills + 0.5% (IBKR-ish)
    row(f'final wheel x{L}', L * rw - (L - 1) * (tb + .005 / 252))
for s, dl in (('condor', .20), ('condor', .10), ('call', .20), ('put', .20)):
    x = df[(df.te == '15:00') & (df.struct == s) & (df.delta == dl) & (df.mgmt == 'hold')].set_index('d').r
    x = x.reindex(rw.index).fillna(0)
    print(f"-- 15:00 {s} d{dl:.2f}: {(x != 0).sum()} trades, corr to wheel {x.corr(rw):+.2f}, worst day {x.min() * 100:.0f}% of risk")
    for k in (.01, .02, .03, .05):
        row(f'  book alone f {k:.0%}', k * x)
        row(f'  wheel + f {k:.0%}', rw + k * x)
