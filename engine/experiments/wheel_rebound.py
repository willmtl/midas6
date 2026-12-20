"""Final QQQ wheel + what the bounce study (backend/bounce_gates.py) found about rebounds: QQQ >= 10% (or 15%) off its 252d
high and RSI(14) first below 35 or the close back above its 20d average -> a rebound window of k sessions. In the window:
(1) sell the put even inside the mega-cap earnings skip, (2) put delta 0.50 (get assigned near the low, ride the bounce),
(3) no new calls (don't cap the bounce), and combos. $208,623 start, 2020-03 to 2026-12.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/wheel_rebound.py"""
import dataclasses, pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208623
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions); blk = earnings_block(sess); call = rules(bt, 'QQQ')['down+intra']
c = bt.t['QQQ'].ind.adj   # full history: the 252d high needs the year before 2020-03
dd = c / c.rolling(252, min_periods=1).max() - 1
d = c.diff()
rsi = 100 - 100 / (1 + d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean() / (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean())
ma = c.rolling(20).mean()
trig = (((rsi < 35) & (rsi.shift() >= 35)) | ((c > ma) & (c.shift() <= ma.shift()))).reindex(sess, fill_value=False)
dd = dd.reindex(sess)
W = lambda **k: wheel(bt, 'QQQ', k.pop('calls', call), True, **{'pd_': 0.20, 'dte': 7, 'exp_same': True, 'cd': 0.5, 'cap': CAP, 'puts': ~blk, **k})
V = {'final wheel (earnings skip)': W()}
for lvl in (-.10, -.15):
    for k in (10, 21, 42):
        R = (trig & (dd <= lvl)).astype(float).rolling(k, min_periods=1).max().astype(bool)
        tag = f'QQQ <= {lvl:.0%}, {k}d window ({R.mean():.0%} of days)'
        V[f'{tag}: (1) puts despite earnings'] = W(puts=~blk | R)
        V[f'{tag}: (2) 0.50-delta put'] = W(pd_=pd.Series(0.20, sess).mask(R, 0.50))
        V[f'{tag}: (3) no calls'] = W(calls=call & ~R)
        V[f'{tag}: (1)+(2)'] = W(puts=~blk | R, pd_=pd.Series(0.20, sess).mask(R, 0.50))
        V[f'{tag}: (1)+(2)+(3)'] = W(puts=~blk | R, pd_=pd.Series(0.20, sess).mask(R, 0.50), calls=call & ~R)
res = {}
for k, e in V.items():
    s = stats(e[0])
    res[k] = dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100, c2020_22=s['cagr 2020-22'] * 100, c2023=s['cagr 2023+'] * 100)
print('rebound signal days:', ', '.join(str(x.date()) for x in sess[(trig & (dd <= -.1)).values]))
pd.set_option('display.width', 250)
print(pd.DataFrame(res).T.round(2).to_string())
