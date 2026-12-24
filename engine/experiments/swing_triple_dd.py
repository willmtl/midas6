"""Triple DD as a swing signal on shares: hold a name while its DD score vs QQQ is green AND QQQ's vs SPY is green
(variants: stock leg only, QQQ leg only), else T-bills. Signal at the close, traded at the next close, 5 bp per side.
Per name and an equal-weight basket of the 7 (idle slots in T-bills), vs buy-hold. 2020-03 to now.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/swing_triple_dd.py"""
import pandas as pd
from engine import data, indicators as ind
from engine.config import Config
from engine.experiments.income_etfs import total_return
from engine.experiments.wheel import stats

NAMES = ('AAPL', 'MSFT', 'NVDA', 'AMZN', 'GOOGL', 'META', 'TSLA')
cfg = Config().stock
px = pd.DataFrame({k: data.bars(k, start='2016-12-01').adj_close for k in NAMES + ('QQQ', 'SPY')}).dropna()
rf = (data.fred('DTB3') / 100 / 252).asof(px.index).shift(1)   # asof: FRED index is datetime64[us], bars are [ns]; lag 1: posts next day
# holding returns incl. dividends (adj_close is split-only; T-bills accrue while out, so price-only biased against holding)
ret = pd.DataFrame({k: total_return(k, start="2016-12-01")[0] for k in NAMES + ("QQQ",)}).reindex(px.index).pct_change(fill_method=None)
D0 = px.index[px.index < '2020-03-02'][-1]                           # base 1.0 at the prior close (CAGR keeps day one)
qg = ind.independent(px.QQQ, px.SPY, cfg).isortino > 0
sg = pd.DataFrame({k: ind.independent(px[k], px.QQQ, cfg).isortino > 0 for k in NAMES})
row = lambda e: (lambda s: dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100,
                                c20_22=s['cagr 2020-22'] * 100, c23=s['cagr 2023+'] * 100))(stats(e[e.index >= D0]))
res = {}
for name, on in {'both green': sg.mul(qg, axis=0), 'stock vs QQQ green': sg, 'QQQ vs SPY green': sg.apply(lambda _: qg),
                 'buy-hold': sg | True}.items():
    w = on.astype(float).shift(2).fillna(0)                           # signal at d's close, traded at d+1's close
    r = w * ret[list(NAMES)] + (1 - w).mul(rf, axis=0) - w.diff().abs().fillna(0) * 0.0005
    r = r[r.index >= D0].copy(); r.iloc[0] = 0
    for k in NAMES:
        res[(k, name)] = row((1 + r[k]).cumprod()) | dict(in_mkt=w[k][w.index >= '2020-03-02'].mean() * 100)
    res[('basket', name)] = row((1 + r.mean(axis=1)).cumprod()) | dict(in_mkt=w[w.index >= '2020-03-02'].mean().mean() * 100)
q = ret.QQQ[ret.index >= D0].copy(); q.iloc[0] = 0
res[('QQQ', 'buy-hold')] = row((1 + q).cumprod())
df = pd.DataFrame(res).T
print(df.round(2).to_string())
print('avg over names\n', df.drop(['basket', 'QQQ'], level=0).groupby(level=1).mean().round(2).to_string())
