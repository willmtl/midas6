"""Batch-2 leads as filters on the final QQQ wheel (down+intra calls, 0.20d 7DTE puts, 0.50 calls, earnings skip), set up
as wheel_gex.py. OPEX = 3rd Friday; a put decided at close d "covers OPEX" when an OPEX Friday falls in d+1..d+8 calendar
days (its ~7DTE life); "week after" = d's week follows an OPEX week. Skew = (25d put IV - 25d call IV) / ATM IV of the
~30 DTE QQQ expiry at d's close (hedged_vrp.legs), expanding percentile over past sessions only; NaN keeps the base rule.
Columns all | IS <=2023 | OOS 2024+ | 2022.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/wheel_opex_skew.py"""
import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block
from engine.experiments.hedged_vrp import legs

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
ER = ~earnings_block(bt.sessions)

opex = lambda x: (x.day_of_week == 4) & (x.day >= 15) & (x.day <= 21)
covers = pd.Series([any(opex(d + pd.Timedelta(days=k)) for k in range(1, 9)) for d in sess], sess)
fri = sess + pd.to_timedelta(4 - sess.day_of_week, 'D')                           # Friday of d's week
after = pd.Series(opex(fri - pd.Timedelta(days=7)), sess)

a, p, c, _ = legs('QQQ')
sk = (p.ivp - c.ivc) / ((a.ivc + a.ivp) / 2)
pct = sk.expanding(126).apply(lambda x: (x[:-1] < x[-1]).mean(), raw=True).reindex(sess)
top, bot = pct > 2 / 3, pct < 1 / 3                                           # NaN -> False: base rule

f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
y22 = lambda v: v['2022'].iloc[-1] / v[:'2021'].iloc[-1] * 100 - 100
run = lambda pd_=0.20, puts=ER, **k: wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, pd_, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=puts, **k)[0].reindex(sess).ffill()
dl = lambda *rules_: pd.Series(0.20, sess).mask(rules_[0][0], rules_[0][1]) if len(rules_) == 1 else dl(*rules_[1:]).mask(rules_[0][0], rules_[0][1])
V = {'QQQ final wheel': run(),
     '(a) no put covering OPEX': run(puts=ER & ~covers),
     '(b) put 0.10d covering OPEX': run(pd_=dl((covers, 0.10))),
     '(c) put 0.30d week after OPEX': run(pd_=dl((after, 0.30))),
     '(d) skew top 0.30d, bottom 0.10d': run(pd_=dl((top, 0.30), (bot, 0.10))),
     '(d2) skew top lev 1.2, bottom 0.10d': run(pd_=dl((bot, 0.10)), lev=top.map({True: 1.2, False: 1.0})),
     '(e) skew bottom: no put': run(puts=ER & ~bot),
     '(f) = (b) + (d2)': run(pd_=dl((covers, 0.10), (bot, 0.10)), lev=top.map({True: 1.2, False: 1.0}))}
print(f"covers OPEX {covers.mean() * 100:.0f}% of sessions, week after {after.mean() * 100:.0f}%, skew top {top.mean() * 100:.0f}% bottom {bot.mean() * 100:.0f}%")
print('[all | IS <=2023 | OOS 2024+ | 2022] cagr / sharpe / max dd')
for k, v in V.items(): print(f'{k:36s} {f(v)} | {f(v[IS])} | {f(v[OOS])} | {y22(v):+.1f}', flush=True)
