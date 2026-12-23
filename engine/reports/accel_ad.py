"""Flagship ideas on the final strategy: acceleration (63-session return minus the 63 before) and A/D (accumulation/
distribution line, 63-session change) as (1) a QQQ wheel call leg and (2) a filter on the Mag 7 dip sleeve buys."""
import dataclasses, pandas as pd
from engine import data, indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats
from engine.experiments.income_etfs import total_return   # adj_close is split-only: the held slot earns dividends
M7 = ('AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA', 'TSLA')
SEC = dict(AAPL='XLK', MSFT='XLK', NVDA='XLK', GOOGL='XLC', META='XLC', AMZN='XLY', TSLA='XLY')
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
q, b = bt.t['QQQ'].ind, bt.t['QQQ'].bars
sess = bt.sessions; tb = pd.Series({d: bt.rate.get(d, 0) / 252 for d in sess})
B = {k: data.bars(k) for k in M7 + ('XLK', 'XLC', 'XLY', 'QQQ')}
acc = lambda k: (lambda a: a.pct_change(63) - a.shift(63).pct_change(63))(B[k].adj_close)
adl = lambda k: (lambda x: (((x.close - x.low) - (x.high - x.close)) / (x.high - x.low)).fillna(0).mul(x.volume).cumsum())(B[k])
r = lambda s: s.reindex(q.index).fillna(False)
base = (q.adj < ind.ema(q.adj, 50)) & (q.adj < b.adj_open); dd = q.isortino < 0
qacc, qad = acc('QQQ'), adl('QQQ').diff(63) < 0
L = {'QQQ accel < 0': r(qacc < 0), 'QQQ A/D down 63d': r(qad), 'QQQ A/D down while price up (distribution)': r(qad & (B['QQQ'].adj_close.diff(63) > 0)),
     'tech sector XLK accel < 0': r(acc('XLK') < 0)}
V = {'DD < 0 (best)': dd}
for k, m in L.items(): V[f'DD<0 or {k}'] = dd | m; V[f'DD<0 and {k}'] = dd & m
res = {}
for name, leg in V.items():
    e, log = wheel(bt, 'QQQ', base & leg, True, 0.20, dte=7, exp_same=True, cd=0.5)
    s = stats(e); res[name] = dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100, calls=sum(l[1] == 'sold C' for l in log))
print(pd.DataFrame(res).T.round(2).to_string())
w = wheel(bt, 'QQQ', base & dd, True, 0.20, dte=7, exp_same=True, cd=0.5)[0].pct_change().fillna(0)
def leg(tk, ok):   # 30% off ATH dip, bought only on ok days; sold back within 1% of the ATH
    a = B[tk].adj_close; off = (1 - a / a.cummax()) * 100; ok = ok.reindex(off.index).fillna(False); pos, inn = [], False
    for d in off.index: inn = (off[d] >= 30 and ok[d]) if not inn else off[d] > 1; pos.append(inn)
    pos = pd.Series(pos, off.index).shift(1, fill_value=False).reindex(sess).fillna(False)
    return total_return(tk, "2019-01-01")[0].pct_change().reindex(sess).fillna(0).where(pos, tb), pos.mean()
F = {'no filter': lambda k: pd.Series(True, B[k].index), 'sector accel > 0': lambda k: acc(SEC[k]) > 0, 'stock accel > 0': lambda k: acc(k) > 0,
     'stock A/D up 63d': lambda k: adl(k).diff(63) > 0, 'sector accel > 0 and A/D up': lambda k: (acc(SEC[k]) > 0) & (adl(k).diff(63) > 0)}
res = {}
for name, f in F.items():
    Ls = [leg(k, f(k)) for k in M7]; s_ = sum(l[0] for l in Ls) / 7; s, c = stats((1 + s_).cumprod()), stats((1 + 0.82 * w + 0.18 * s_).cumprod())
    res[name] = dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100, time_in=sum(l[1] for l in Ls) / 7 * 100,
                     combo_cagr=c['cagr'] * 100, combo_sharpe=c['sharpe'], combo_dd=c['max_dd'] * 100)
print(); print(pd.DataFrame(res).T.round(2).to_string())
d = B['QQQ'].index[-1]; print('\nnow', d.date(), 'QQQ accel %.3f A/D 63d %s' % (qacc[d], 'down' if qad[d] else 'up'),
                              {k: round(acc(k).iloc[-1], 3) for k in ('XLK', 'XLC', 'XLY')}, {k: 'up' if adl(k).diff(63).iloc[-1] > 0 else 'down' for k in M7})
