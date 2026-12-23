"""Each ETF timed on its own: hold it while its DD score vs SPY is green, else T-bills (swing_triple_dd rules: signal at d's
close, traded at d+1's close, 5 bp per side, 2020-03 on), vs its own buy-hold. Also the equal-weight basket of all of them.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/swing_etf_dd.py"""
import pandas as pd
from engine import data, indicators as ind
from engine.config import Config
from engine.experiments.income_etfs import total_return
from engine.experiments.wheel import stats

ETFS = ('XLK', 'XLF', 'XLE', 'XLV', 'XLY', 'XLP', 'XLI', 'XLU', 'XLB', 'XLRE', 'XLC', 'QQQ', 'IWM', 'DIA', 'SMH')
cfg = Config().stock
px = pd.DataFrame({k: data.bars(k, start='2016-12-01').adj_close for k in ETFS + ('SPY',)})
rf = (data.fred('DTB3') / 100 / 252).asof(px.index).shift(1)   # asof: FRED index is datetime64[us], bars are [ns]; lag 1: posts next day
# holding returns incl. dividends (adj_close is split-only; T-bills accrue while out, so price-only biased against holding)
ret = pd.DataFrame({k: total_return(k, start="2016-12-01")[0] for k in ETFS}).reindex(px.index).pct_change(fill_method=None)
green = pd.DataFrame({k: ind.independent(px[k].dropna(), px.SPY, cfg).isortino > 0 for k in ETFS}).reindex(px.index, fill_value=False).astype(bool)
row = lambda e: (lambda s: dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100,
                                c20_22=s['cagr 2020-22'] * 100, c23=s['cagr 2023+'] * 100))(stats(e))
res = {}
T0 = ret.index[ret.index < '2020-03-02'][-1]          # base 1.0 at the prior close: stats() measures from equity[0]
eq = lambda x: pd.concat([pd.Series([1.0], [T0]), (1 + x).cumprod()])
for name, on in {'DD vs SPY green': green, 'buy-hold': green | True}.items():
    w = on.astype(float).shift(2).fillna(0)                           # signal at d's close, traded at d+1's close
    r = (w * ret[list(ETFS)] + (1 - w).mul(rf, axis=0) - w.diff().abs().fillna(0) * 0.0005)[ret.index >= '2020-03-02']
    for k in ETFS:
        res[(k, name)] = row(eq(r[k])) | dict(in_mkt=w[k][w.index >= '2020-03-02'].mean() * 100)
    res[('basket', name)] = row(eq(r.mean(axis=1)))
df = pd.DataFrame(res).T
print(df.round(2).to_string())
print('green minus buy-hold\n', (df.xs('DD vs SPY green', level=1) - df.xs('buy-hold', level=1))[['cagr', 'sharpe', 'max_dd']].round(2).to_string())
