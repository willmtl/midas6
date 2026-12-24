"""Calendar and short-term mean-reversion knobs on the final QQQ wheel: turn of the month (last 4 + first 3 sessions),
May-Oct vs Nov-Apr seasonality, RSI(2) extremes. Each moves the put delta or the put size. IS <= 2023, OOS 2024+."""
import dataclasses
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar
from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
ER = ~earnings_block(bt.sessions)
base = dict(calls=rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=ER)
m = pd.Series(sess.to_period('M'), sess)
k = m.groupby(m).cumcount(); n = m.map(m.value_counts())
L = m.iloc[-1]                                                       # partial last month (data ends mid-month): full session count
n[m == L] = len(pd.bdate_range(L.start_time, L.end_time.normalize(), freq="C", holidays=USFederalHolidayCalendar().holidays(L.start_time, L.end_time)))
TOM = pd.Series(((k < 3) | (k >= n - 4)).to_numpy(), sess)          # first 3 / last 4 sessions of the month
SUMMER = pd.Series(sess.month.isin(range(5, 11)), sess)
R2 = ind.rsi(bt.t['QQQ'].ind.adj, 2).reindex(sess).ffill()
pick = lambda c, a, b: pd.Series(a, sess).where(c, b)                 # a on c days, b otherwise

V = {'final wheel': {},
     'put delta 0.30 in turn of month': dict(pd_=pick(TOM, 0.30, 0.20)),
     'put delta 0.10 outside turn of month': dict(pd_=pick(TOM, 0.20, 0.10)),
     'puts on 1.5x cash in turn of month': dict(lev=pick(TOM, 1.5, 1.0)),
     'put delta 0.10 May-Oct': dict(pd_=pick(SUMMER, 0.10, 0.20)),
     'put delta 0.30 Nov-Apr': dict(pd_=pick(SUMMER, 0.20, 0.30)),
     'puts on 1.5x cash Nov-Apr': dict(lev=pick(SUMMER, 1.0, 1.5)),
     'put delta 0.30 when RSI(2) < 10': dict(pd_=pick(R2 < 10, 0.30, 0.20)),
     'put delta 0.10 when RSI(2) > 90': dict(pd_=pick(R2 > 90, 0.10, 0.20)),
     'puts on 1.5x cash when RSI(2) < 10': dict(lev=pick(R2 < 10, 1.5, 1.0)),
     'calls only when RSI(2) > 50 (down+intra)': dict(calls=base['calls'] & (R2 > 50))}

f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
print(f"days: turn of month {TOM.mean():.0%}, May-Oct {SUMMER.mean():.0%}, RSI(2) < 10 {(R2 < 10).mean():.0%}, > 90 {(R2 > 90).mean():.0%}")
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
for name, v in V.items():
    e = wheel(bt, 'QQQ', **(base | v))[0].reindex(sess)
    print(f"{name:42s} {f(e)} | {f(e[IS])} | {f(e[OOS])}")
