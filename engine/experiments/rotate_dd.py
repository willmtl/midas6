"""Always invested: hold the ETF(s) with the highest DD score vs SPY among QQQ + the 11 SPDR sectors; when none is green,
hold the fallback (QQQ or SPY). Top 1 or top 3 (equal weight), rebalanced daily or weekly (Friday close); signal at d's
close, traded at d+1's close, 5 bp per side on turnover. 2020-03 to now, vs QQQ / SPY buy-hold.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/rotate_dd.py"""
import pandas as pd
from engine import data, indicators as ind
from engine.config import Config
from engine.experiments.wheel import stats

ETFS = ('QQQ', 'XLK', 'XLF', 'XLE', 'XLV', 'XLY', 'XLP', 'XLI', 'XLU', 'XLB', 'XLRE', 'XLC')
cfg = Config().stock
px = pd.DataFrame({k: data.bars(k, start='2016-12-01').adj_close for k in ETFS + ('SPY',)})
ret = px.pct_change().fillna(0)
dd = pd.DataFrame({k: ind.independent(px[k].dropna(), px.SPY, cfg).isortino for k in ETFS}).reindex(px.index)
fri = pd.Series(px.index.dayofweek == 4, px.index)
row = lambda e: (lambda s: dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100,
                                c20_22=s['cagr 2020-22'] * 100, c23=s['cagr 2023+'] * 100))(stats(e))
res = {}
for n in (1, 3):
    for fb in ('QQQ', 'SPY'):
        for freq in ('daily', 'weekly'):
            rank = dd.rank(axis=1, ascending=False)
            w = ((rank <= n) & (dd > 0)).astype(float) / n                  # green picks, 1/n each
            w[fb] = w.get(fb, 0) + 1 - w.sum(axis=1)                       # unfilled slots go to the fallback
            if freq == 'weekly':
                w = w.where(fri).ffill().fillna(0)
            w = w.reindex(columns=px.columns, fill_value=0).shift(2).fillna(0)   # traded at d+1's close
            r = (w * ret).sum(axis=1) - w.diff().abs().sum(axis=1).fillna(0) * 0.0005
            r = r[r.index >= '2020-03-02']
            res[f'top{n} fallback {fb} {freq}'] = row((1 + r).cumprod()) | dict(
                trades_yr=w.diff().abs().sum(axis=1)[r.index].gt(0).sum() / len(r) * 252,
                pct_fallback=(w[fb][r.index] > 0.99).mean() * 100)
for k in ('QQQ', 'SPY'):
    res[f'{k} buy-hold'] = row((1 + ret[k][ret.index >= '2020-03-02']).cumprod())
print(pd.DataFrame(res).T.round(2).to_string())
