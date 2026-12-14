"""DD score blind spot (whole market falling): QQQ best wheel with the call signal's third leg = DD<0 OR / INSTEAD OF a market-wide leg."""
import dataclasses, pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, stats
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
q, b, sp = bt.t['QQQ'].ind, bt.t['QQQ'].bars, bt.t['SPY'].ind
def sortino(a):   # absolute (no beta, no drawdown term) EMA-14 Sortino, EMA-3 smoothed, like the DD score's core
    r = a.pct_change(); return ind.ema(ind.ema(r, 14) / ind.ema(r.clip(upper=0) ** 2, 14) ** .5, 3)
import json   # VIX from TradingView: deck-stack exec tv -- tv/tv_fetch.js CBOE:VIX D 2000
vix = pd.DataFrame(json.load(open('engine/.cache/tv/CBOE_VIX_D.json'))['bars']).set_index('date').close.rename(index=pd.Timestamp).reindex(q.index).ffill()
off = (1 - sp.adj / sp.adj.cummax()) * 100   # SPY % below its all-time high (adj closes since 2019)
z = lambda n: (q.isortino - q.isortino.rolling(n).mean()) / q.isortino.rolling(n).std()   # z-score of the DD score
base = (q.adj < ind.ema(q.adj, 50)) & (q.adj < b.adj_open); dd = q.isortino < 0
M = {'QQQ abs sortino < 0': sortino(q.adj) < 0, 'SPY abs sortino < 0': sortino(sp.adj) < 0, 'SPY < EMA50': sp.adj < ind.ema(sp.adj, 50),
     'QQQ > 10% off 1y high': q.adj / q.adj.rolling(252, 1).max() < 0.9,
     'DD z50 < -1': z(50) < -1, 'DD z50 < 0': z(50) < 0, 'DD z100 < -1': z(100) < -1, 'DD z252 < -1': z(252) < -1, 'DD z252 < 0': z(252) < 0,
     'VIX > 20': vix > 20, 'VIX > 25': vix > 25, 'VIX > 30': vix > 30, 'VIX > its 50d mean': vix > vix.rolling(50).mean(), 'VIX < 20': vix < 20,
     **{f'SPY > {k}% off ATH': off > k for k in (5, 10, 15, 20)}}
V = {'DD < 0 (best)': dd, 'no third leg': pd.Series(True, q.index)}
for k, m in M.items(): V[f'DD<0 or {k}'] = dd | m; V[k] = m
for k in (5, 10, 15, 20): V[f'DD<0 and SPY < {k}% off ATH'] = dd & (off < k)
res = {}
for name, leg in V.items():
    e, log = wheel(bt, 'QQQ', base & leg, True, 0.20, dte=7, exp_same=True, cd=0.5)
    s = stats(e); y = lambda yr: (e[str(yr)].iloc[-1] / e[str(yr)].iloc[0] - 1) * 100
    res[name] = dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100, y2022=y(2022), y2025=y(2025), y2026=y(2026),
                     calls=sum(l[1] == 'sold C' for l in log))
bh = q.adj.reindex(e.index); res['QQQ buy-hold'] = dict(cagr=stats(bh)['cagr'] * 100, sharpe=stats(bh)['sharpe'], max_dd=stats(bh)['max_dd'] * 100,
                                                       y2022=(bh['2022'].iloc[-1] / bh['2022'].iloc[0] - 1) * 100, y2025=(bh['2025'].iloc[-1] / bh['2025'].iloc[0] - 1) * 100,
                                                       y2026=(bh['2026'].iloc[-1] / bh['2026'].iloc[0] - 1) * 100, calls=0)
print(pd.DataFrame(res).T.round(2).to_string())
d = q.index[-1]; S = bt.t['QQQ'].close[d]
print('SPY off ATH %.1f%%' % off[d], 'VIX', vix[d], vix.index[vix.notna()][-1].date()); print('last session', d.date(), 'QQQ close %.2f' % S, 'DD score %.3f' % q.isortino[d], 'z252 %.2f' % z(252)[d], 'EMA50 %.2f' % (ind.ema(q.adj, 50)[d] * S / q.adj[d]),
      'call signal', bool((base & dd)[d]), 'red', bool(q.adj[d] < b.adj_open[d]))
from engine.backtest import pick
row = pick(bt.t['QQQ'].surface(d, 'P', bt.rate[d]), 0.20, 7, (0.10, 0.30), bt.cfg.costs)
print(row[['expiration', 'strike', 'bid', 'ask', 'delta', 'iv']].to_string() if row is not None else 'no put')
