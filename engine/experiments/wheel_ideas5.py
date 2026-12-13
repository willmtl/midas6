"""Three ideas on the final wheel (QQQ, 0.20-delta 7-day puts, 0.50 calls, down+intra, +roll, earnings skip), $208,623:
(1) idle cash (not securing a put) held in QQQ shares instead of T-bills, (2) in-the-money calls rolled up / out
(`croll`, re-run of call_roll.py on the final wheel), (3) stop-loss on assigned shares (`stop`).
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/wheel_ideas5.py"""
import dataclasses, pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208623   # 300k CAD in USD on 2026-12-11
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
blk = earnings_block(pd.DatetimeIndex(bt.sessions))
W = lambda **k: wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, **{'pd_': 0.20, 'dte': 7, 'exp_same': True, 'cd': 0.5, 'cap': CAP, 'puts': ~blk, **k})


def fill(e, cap=1.0):
    # shortcut: idle fraction re-set to QQQ daily at the close, no trading cost or dividends; a real account rebalances when a put opens or closes
    f = (pd.Series(e.attrs['idle']) / e).clip(0, cap).shift()
    q = bt.t['QQQ'].close.reindex(e.index).pct_change(); rf = bt.rate.reindex(e.index).ffill() / 252
    return CAP * (1 + e.pct_change().fillna(0) + (f * (q - rf)).fillna(0)).cumprod()


base = W()[0]
V = {'final wheel': base, 'idle cash in QQQ': fill(base), 'idle cash in QQQ, at most 15% of equity': fill(base, 0.15)}
V |= {'ITM call bought back, new call on signal': W(croll='itm')[0], 'ITM call rolled to 0.30 delta 7 days': W(croll='itm', croll_to=(0.30, 7))[0],
      'ITM call rolled to 0.50 delta 14 days': W(croll='itm', croll_to=(0.50, 14))[0]}
V |= {f'stop {s:.0%} below cost, wait {w}': W(stop=(s, w))[0] for s in (0.05, 0.10, 0.15) for w in (0, 10)}
res = {}
for k, e in V.items():
    s = stats(e); res[k] = dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100, c2020_22=s['cagr 2020-22'] * 100, c2023=s['cagr 2023+'] * 100)
print('mean idle %.1f%%' % ((pd.Series(base.attrs['idle']) / base).mean() * 100))
print(pd.DataFrame(res).T.round(2).to_string())
