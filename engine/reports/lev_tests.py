"""Beat the QQQ wheel: (1) QQQ's signal trading QLD/TQQQ, (2) equal-weight basket of the 7 single-name wheels,
(3) QQQ wheel with puts sized on 1.25-2x cash (margin at T-bill + 1%). QQQ best config (7-day, resale at expiry close)."""
import dataclasses, sys, pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats
mode = sys.argv[1]
row = lambda e: {k: round(v * (1 if k == 'sharpe' else 100), 2) for k, v in stats(e).items()} | {'2026 off peak': round((e['2026'].iloc[-1] / e['2026'].max() - 1) * 100, 1)}
res = {}
if mode == 'lev':
    bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
    sig = rules(bt, 'QQQ')['down+intra']
    for cd in (0.20, 0.50):
        for lev in (1.0, 1.25, 1.5, 2.0):
            res[f'cd {cd} lev {lev}'] = row(wheel(bt, 'QQQ', sig, True, dte=7, exp_same=True, cd=cd, lev=lev)[0])
        x = bt.t['QQQ'].ind                                      # 1.25x only above EMA200, 1x below
        res[f'cd {cd} lev 1.25 above ema200'] = row(wheel(bt, 'QQQ', sig, True, dte=7, exp_same=True, cd=cd, lev=(x.adj > ind.ema(x.adj, 200)) * 0.25 + 1.0)[0])
elif mode == 'basket':
    T = ('SPY', 'QQQ', 'AAPL', 'MSFT', 'NVDA', 'AMZN', 'GOOGL', 'META', 'TSLA')
    bt = Backtest(dataclasses.replace(Config(), universe=T), '2020-03-02')
    q = bt.t['QQQ'].ind.adj
    E = {}
    for tk in T[1:]:
        x, b = bt.t[tk].ind, bt.t[tk].bars
        base = (x.adj < ind.ema(x.adj, 50)) & (x.adj < b.adj_open)
        srt = x.isortino if tk == 'QQQ' else ind.independent(x.adj, q.reindex(x.index), bt.cfg.stock).isortino
        E[tk] = wheel(bt, tk, base & (srt < 0), True, dte=7, exp_same=True)[0]
        res[tk] = row(E[tk])
    E = pd.DataFrame(E).ffill()
    res['basket 7 names'] = row(E.drop(columns='QQQ').mean(axis=1))
    res['basket 7 names + QQQ'] = row(E.mean(axis=1))
    res['basket NVDA TSLA'] = row(E[['NVDA', 'TSLA']].mean(axis=1))
else:
    T = ('SPY', 'QQQ', 'QLD', 'TQQQ')
    bt = Backtest(dataclasses.replace(Config(), universe=T), '2020-03-02')
    qs = rules(bt, 'QQQ')['down+intra']
    for tk in ('QQQ', 'QLD', 'TQQQ'):
        for cd in (0.20, 0.50):
            res[f'{tk} QQQ signal cd {cd}'] = row(wheel(bt, tk, qs, True, dte=7, exp_same=True, cd=cd)[0])
        res[f'{tk} buy-hold'] = row(bt.t[tk].ind.adj.reindex(bt.sessions).dropna())
df = pd.DataFrame(res).T
df.to_csv(f'engine/reports/lev_{mode}.csv'); print(df.to_string())
