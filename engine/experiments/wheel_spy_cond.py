"""Final QQQ wheel, but when flat on some days the next put goes on SPY instead (wheel's switch=): during the Mag-7
earnings skip (instead of cash), after QQQ down days, or QQQ far off its high. IS <= 2023, OOS 2024+."""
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
off = (adj / adj.cummax() - 1).reindex(sess).ffill()
blk = pd.Series(earnings_block(bt.sessions), sess)
base = dict(calls=rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~blk)
C = {'none (final)': None, 'earnings skip -> SPY': blk, 'day < -1% -> SPY': r1 < -.01, '5d < -3% -> SPY': r5 < -.03,
     'off ATH > 10% -> SPY': off < -.10}
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
for k, c in C.items():
    kw = base if c is None else base | dict(switch=('SPY', c), puts=None if k.startswith('earn') else base['puts'])
    e, lg = wheel(bt, 'QQQ', **kw)[:2]; e = e.reindex(sess)
    print(f"  {k:24s} {f(e)} | {f(e[IS])} | {f(e[OOS])}  log {len(lg)}")
