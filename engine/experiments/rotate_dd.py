"""Always invested: hold the ETF(s) with the highest DD score vs SPY among QQQ + the 11 SPDR sectors; when none is green,
hold the fallback (QQQ or SPY). Top 1 or top 3 (equal weight), rebalanced daily or weekly (Friday close); signal at d's
close, traded at d+1's close, 5 bp per side on turnover. 2020-03 to now, vs QQQ / SPY buy-hold.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/rotate_dd.py"""
import pandas as pd
from engine import data, indicators as ind
from engine.config import Config
from engine.experiments.wheel import stats
from engine.experiments.income_etfs import total_return

ETFS = ('QQQ', 'XLK', 'XLF', 'XLE', 'XLV', 'XLY', 'XLP', 'XLI', 'XLU', 'XLB', 'XLRE', 'XLC')
cfg = Config().stock
px = pd.DataFrame({k: data.bars(k, start='2016-12-01').adj_close for k in ETFS + ('SPY',)})
ret = pd.DataFrame({k: total_return(k, "2016-12-01")[0] for k in px}).reindex(px.index).pct_change().fillna(0)   # with dividends (adj_close is split-only)
dd = pd.DataFrame({k: ind.independent(px[k].dropna(), px.SPY, cfg).isortino for k in ETFS}).reindex(px.index)
X = {k: ind.independent(px[k].dropna(), px.SPY, cfg) for k in ETFS}
rsi = pd.DataFrame({k: ind.rsi(px[k].dropna(), 14) for k in ETFS}).reindex(px.index)
up = pd.DataFrame({k: X[k].isortino_rsi > X[k].isortino_rsi_sig for k in ETFS}).reindex(px.index, fill_value=False).astype(bool)
B = {k: data.bars(k, start='2016-12-01') for k in ETFS}
adj = lambda b: [b[c] * b.adj_close / b.close for c in ('open', 'high', 'low', 'close')]   # split-adjusted OHLC
HW = pd.DataFrame({k: ind.weekly_ha(*adj(B[k])) for k in ETFS}).reindex(px.index)   # HA trend in [-1, 1]
HD = pd.DataFrame({k: ind.weighted_ha(*adj(B[k])) for k in ETFS}).reindex(px.index)
hw, hd = HW > 0, HD > 0
RULES = {'DD': (dd, dd > 0), 'DD, skip RSI>70': (dd, (dd > 0) & (rsi <= 70)),   # (score: higher is better, eligible)
         'green DD, lowest RSI': (-rsi, dd > 0), 'DD + DD-RSI above signal': (dd, (dd > 0) & up),
         'DD + weekly HA up': (dd, (dd > 0) & hw), 'DD + daily HA up': (dd, (dd > 0) & hd),
         'DD, skip RSI>70, weekly HA up': (dd, (dd > 0) & (rsi <= 70) & hw), 'DD, skip RSI>70, daily HA up': (dd, (dd > 0) & (rsi <= 70) & hd),
         'green DD, rank weekly HA': (HW + dd.rank(axis=1, pct=True) / 100, dd > 0), 'green DD, rank daily HA': (HD + dd.rank(axis=1, pct=True) / 100, dd > 0),
         'weekly HA only': (HW, HW > 0), 'daily HA only': (HD, HD > 0)}   # small DD-rank term breaks HA ties
fri = pd.Series(px.index.dayofweek == 4, px.index)
row = lambda e: (lambda s: dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100,
                                c20_22=s['cagr 2020-22'] * 100, c23=s['cagr 2023+'] * 100))(stats(e))
eq = lambda r: pd.concat([pd.Series([1.0], [px.index[px.index < r.index[0]][-1]]), (1 + r).cumprod()])   # base 1.0 at the prior close
res = {}
for rule, (score, ok) in RULES.items():
  for n in (1, 3):
    for fb in ('QQQ',):
        for freq in ('daily', 'weekly'):
            rank = score.where(ok).rank(axis=1, ascending=False)
            w = (rank <= n).astype(float) / n                  # green picks, 1/n each
            w[fb] = w.get(fb, 0) + 1 - w.sum(axis=1)                       # unfilled slots go to the fallback
            if freq == 'weekly':
                w = w.where(fri).ffill().fillna(0)
            w = w.reindex(columns=px.columns, fill_value=0).shift(2).fillna(0)   # traded at d+1's close
            r = (w * ret).sum(axis=1) - w.diff().abs().sum(axis=1).fillna(0) * 0.0005
            r = r[r.index >= '2020-03-02']
            res[f'{rule} top{n} {freq}'] = row(eq(r)) | dict(
                trades_yr=w.diff().abs().sum(axis=1)[r.index].gt(0).sum() / len(r) * 252,
                pct_fallback=(w[fb][r.index] > 0.99).mean() * 100)
for k in ('QQQ', 'SPY'):
    res[f'{k} buy-hold'] = row(eq(ret[k][ret.index >= '2020-03-02']))
print(pd.DataFrame(res).T.round(2).to_string())
