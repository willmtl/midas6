"""Four ideas on the final wheel (best QQQ wheel + earnings skip): (1) during the earnings window the put goes on SPY / IWM /
XLV / GLD instead of waiting in T-bills, (2) no new call in the window either, (3) calendar skips on top (monthly opex week,
month end, the December QQQ rebalance), (4) mix with the parked one-name rule's top-3 version (curve saved by the other
session's one_dip.py in engine/.cache/top3_eq.parquet), two accounts, never rebalanced.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/wheel_ideas2.py"""
import dataclasses, pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208623   # 300k CAD in USD on 2026-12-11
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ', 'IWM', 'XLV', 'GLD')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions); blk = earnings_block(sess); call = rules(bt, 'QQQ')['down+intra']
W = lambda cap=CAP, **k: wheel(bt, 'QQQ', k.pop('calls', call), True, **{'pd_': 0.20, 'dte': 7, 'exp_same': True, 'cd': 0.5, 'cap': cap, 'puts': ~blk, **k})
m1 = sess.to_period('M').to_timestamp()
f3 = m1 + pd.to_timedelta((4 - m1.weekday) % 7 + 14, 'D')   # 3rd Friday of the session's month
opex = pd.Series(((f3 - sess).days >= 0) & ((f3 - sess).days <= 4), sess)   # Monday-Friday of the opex week
mend = pd.Series(sess.to_series().groupby(sess.to_period('M')).rank(ascending=False).values <= 3, sess)   # last 3 sessions of the month
dec = opex & (sess.month == 12)
V = {}
e0, log0 = W(); V['final wheel (earnings skip)'] = e0
for alt in ('SPY', 'IWM', 'XLV', 'GLD'):
    V[f'(1) {alt} put during the earnings window'] = W(puts=None, switch=(alt, blk))[0]
V['(2) also no new call in the window'] = W(calls=call & ~blk)[0]
for name, m in (('monthly opex week', opex), ('last 3 sessions of the month', mend), ('December rebalance week', dec)):
    V[f'(3) + no new put in the {name}'] = W(puts=~(blk | m))[0]
top3 = pd.read_parquet('engine/.cache/top3_eq.parquet')['eq'].reindex(sess).ffill()
for w in (0.3, 0.5):
    V[f'(4) {w:.0%} top-3 rule / {1 - w:.0%} final wheel'] = W(cap=(1 - w) * CAP)[0].reindex(sess).ffill() + w * CAP * top3 / top3.iloc[0]
res = {}
for k, e in V.items():
    s = stats(e); res[k] = dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100, c2020_22=s['cagr 2020-22'] * 100, c2023=s['cagr 2023+'] * 100)
print('blocked: earnings %.0f%%, opex %.0f%%, month end %.0f%%, Dec %.0f%%' % (blk.mean() * 100, opex.mean() * 100, mend.mean() * 100, dec.mean() * 100))
print(pd.DataFrame(res).T.round(2).to_string())
