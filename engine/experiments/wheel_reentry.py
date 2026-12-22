"""Re-entry after shares are called away: the final wheel sits in cash selling 0.20-delta puts while QQQ rallies (2024 May,
Sep-Nov; 2026 Aug-Sep). Try a higher put delta (up to deep in the money, close to owning shares) (a) while QQQ is in an
uptrend (above its EMA50 and residual DD score > 0), (b) for N sessions after a call-away. IS <= 2023, OOS 2024+."""
import dataclasses
import pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
x = bt.t['QQQ'].ind
f = lambda e: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(e))
base = dict(calls=rules(bt, 'QQQ')['down+intra'], roll=True, dte=7, exp_same=True, cd=0.5, cap=208_627,
            puts=~pd.Series(earnings_block(bt.sessions), sess))


def show(name, pd_):
    e, log = wheel(bt, 'QQQ', pd_=pd_, **base)[:2]
    e = e.reindex(sess).ffill(); y = e.groupby(e.index.year).last(); y = y / y.shift(1).fillna(e.iloc[0]) - 1
    print(f"  {name:40s} {f(e)} | {f(e[IS])} | {f(e[OOS])} | 2024 {y[2024] * 100:5.1f} 2026 {y[2026] * 100:5.1f}", flush=True)
    return log


log = show('final: 0.20', 0.20)
up = ((x.adj > ind.ema(x.adj, 50)) & (x.isortino > 0)).reindex(sess).fillna(False)
print(f"  uptrend on {up.mean():.0%} of sessions")
for d in (0.30, 0.40, 0.50, 0.65, 0.80):
    show(f'{d:.2f} in uptrend', pd.Series(0.20, sess).where(~up, d))
away = pd.Series(0, sess)
for l in log:
    if l[1] == 'called away':
        away[l[0]:] += 1
age = away.groupby(away).cumcount()                          # sessions since the last call-away
for n in (5, 10, 21):
    for d in (0.40, 0.65):
        show(f'{d:.2f} for {n} sessions after a call-away', pd.Series(0.20, sess).where(~((away > 0) & (age < n)), d))
