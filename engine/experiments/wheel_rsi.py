"""Final QQQ wheel (down+intra calls, 0.20d 7DTE puts, earnings skip) with its knobs moved by QQQ's RSI(14) at the close:
put delta, call delta, put size (margin) or skipping new puts when RSI is oversold / overbought. IS <= 2023, OOS 2024+."""
import dataclasses
import pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208623   # 300k CAD in USD on 2026-12-11 (as the other wheel scripts)
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
RSI = ind.rsi(bt.t['QQQ'].ind.adj).reindex(sess).ffill()
ER = ~earnings_block(bt.sessions)
base = dict(calls=rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=ER)
by = lambda lo, hi, a, mid, b: pd.Series(mid, sess).where(RSI.between(lo, hi), pd.Series(a, sess).where(RSI < lo, b))   # a below lo, mid inside, b above hi

V = {'final wheel': {}}
for lo, hi in ((30, 70), (40, 60)):
    V[f'put delta 0.30 when RSI < {lo}'] = dict(pd_=by(lo, 100, 0.30, 0.20, 0.20))
    V[f'put delta 0.10 when RSI > {hi}'] = dict(pd_=by(0, hi, 0.20, 0.20, 0.10))
    V[f'put delta 0.30 < {lo}, 0.10 > {hi}'] = dict(pd_=by(lo, hi, 0.30, 0.20, 0.10))
    V[f'no new put when RSI > {hi}'] = dict(puts=ER & (RSI <= hi))
    V[f'puts on 1.5x cash when RSI < {lo}'] = dict(lev=by(lo, 100, 1.5, 1.0, 1.0))
    V[f'call delta 0.30 when RSI > {hi}'] = dict(cd=by(0, hi, 0.5, 0.5, 0.30))

f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
print(f"RSI(14) QQQ: days < 30 {(RSI < 30).mean():.1%}, < 40 {(RSI < 40).mean():.1%}, > 60 {(RSI > 60).mean():.1%}, > 70 {(RSI > 70).mean():.1%}")
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
for k, v in V.items():
    e = wheel(bt, 'QQQ', **(base | v))[0].reindex(sess)
    print(f"{k:36s} {f(e)} | {f(e[IS])} | {f(e[OOS])}")
