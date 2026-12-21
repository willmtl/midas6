"""Final QQQ wheel, but also sell covered calls outside the down+intra signal (e.g. on up days), at the same 0.50 or a
lower delta there. IS <= 2023, OOS 2024+."""
import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
r1 = bt.t['QQQ'].ind.adj.pct_change().reindex(sess).ffill()
sig = rules(bt, 'QQQ')['down+intra'].reindex(sess).fillna(False).astype(bool)
base = dict(calls=sig, roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~earnings_block(bt.sessions))
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
print(f"down+intra true on {sig.mean() * 100:.0f}% of days")
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
for lab, extra in (('final (down+intra only)', None), ('+ any up day', r1 > 0), ('+ up day > 1%', r1 > .01), ('+ every day', pd.Series(True, sess))):
    for dl in ((0.50,) if extra is None else (0.50, 0.30, 0.20)):
        k = {} if extra is None else dict(calls=sig | extra, cd=pd.Series(0.50, sess).where(sig, dl))
        e = wheel(bt, 'QQQ', **(base | k))[0].reindex(sess)
        print(f"  {lab + ('' if extra is None else f' at {dl:.2f}'):30s} {f(e)} | {f(e[IS])} | {f(e[OOS])}")
