"""Final QQQ wheel with the put delta set by the trailing n-session QQQ move (n = 1, 2, 3, 5, 10, 21 ~ day, days, week,
2 weeks, month): (a) delta up after the worst 10% / 20% of n-day moves, down after the best 20%; (b) continuous
delta = clip(0.20 - k * z, 0.10, 0.30), z = n-day move / its trailing 1y std. Default 0.20. IS <= 2023, OOS 2024+."""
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
base = dict(calls=rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~earnings_block(bt.sessions))
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
run = lambda d: (lambda e: f"{f(e)} | {f(e[IS])} | {f(e[OOS])}")(wheel(bt, 'QQQ', **(base | dict(pd_=d)))[0].reindex(sess))
d0 = pd.Series(0.20, sess)
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
print(f"  {'fixed 0.20':34s} {run(0.20)}")
for n in (1, 2, 3, 5, 10, 21):
    r = adj.pct_change(n)
    q = r.expanding(252).quantile  # thresholds from past data only
    lo10, lo20, hi20 = (q(p).shift(1).reindex(sess).ffill() for p in (.1, .2, .8))
    r = r.reindex(sess).ffill()
    print(f"n = {n}: worst 10% < {lo10.iloc[-1] * 100:.1f}%, worst 20% < {lo20.iloc[-1] * 100:.1f}%, best 20% > {hi20.iloc[-1] * 100:.1f}% (today's thresholds)")
    for lab, c, dl in (('worst 10% -> 0.30', r < lo10, .30), ('worst 20% -> 0.25', r < lo20, .25), ('worst 20% -> 0.30', r < lo20, .30), ('best 20% -> 0.15', r > hi20, .15)):
        print(f"  {lab:34s} {run(d0.where(~c, dl))}")
    z = (adj.pct_change(n) / adj.pct_change(n).rolling(252).std()).reindex(sess).ffill()
    for k in (0.03, 0.05):
        print(f"  {f'continuous k={k}':34s} {run((0.20 - k * z).clip(0.10, 0.30).fillna(0.20))}")
