"""Cross-asset trend (TSMOM ensemble on ETFs) as an overlay on the live stack, alone and together with BTC 20d trend.
Trend tends to pay in the crashes that hurt short-vol books, so its value beside the stack can exceed its own Sharpe.
Ensemble: every ETF x L = 21/63/126/252, sign of L-day return, inverse 60d vol (10% annual per ETF-signal), long/short,
signal at the close, held from the next close, 5 bp a side. Overlay stack + a x trend + b x BTC20, (a, b) picked IS 2020-03..2022.
Run in backend: PYTHONPATH=/app python engine/experiments/cross_asset_trend_stack.py"""
import itertools, pandas as pd
from engine import data

ETF = ('TLT', 'IEF', 'GLD', 'SLV', 'DBC', 'USO', 'UUP', 'FXE', 'FXY', 'EEM', 'EFA', 'VNQ', 'DBA', 'SPY', 'QQQ')
from engine.experiments.income_etfs import total_return
P = pd.DataFrame({k: total_return(k, '2017-01-01')[0] for k in ETF})   # total return: TLT/IEF/EEM/EFA/VNQ pay 2-4%/yr that a long earns and a short pays
R = P.pct_change()
vol = R.rolling(60).std() * 252 ** .5
def trend(names):
    s = sum((P[names] / P[names].shift(L) - 1 > 0).astype(float) * 2 - 1 for L in (21, 63, 126, 252)) / 4
    w = (s * (0.1 / vol[names])).div(len(names)).shift(1).fillna(0)
    return (w * R[names].fillna(0)).sum(axis=1) - w.diff().abs().sum(axis=1) * 5e-4
stack = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait'].pct_change().dropna()
b = data._cached('crypto_eodhd/BTC', lambda: None); b = b.assign(d=pd.to_datetime(b.date)).set_index('d').adjusted_close   # cached by crypto_momentum.py
bw = (b / b.shift(20) - 1 > 0).astype(float).shift(1)
b20 = (bw * b.pct_change() - bw.diff().abs() * 1e-3).fillna(0)
b20 = (1 + b20).cumprod().reindex(stack.index, method='ffill').pct_change().fillna(0)
sh = lambda x: x.mean() / x.std() * 252 ** .5
IS, OOS = slice(None, '2022-12-31'), slice('2023-01-01', None)
books = {'all ETFs': trend(list(ETF)), 'no equity ETFs': trend([k for k in ETF if k not in ('SPY', 'QQQ', 'EEM', 'EFA', 'VNQ')])}
print(f'stack {sh(stack[IS]):.2f} / {sh(stack[OOS]):.2f} / {sh(stack):.2f}; BTC20 overlay 0.1: {sh((stack + .1 * b20)[IS]):.2f} / {sh((stack + .1 * b20)[OOS]):.2f}')
for n, t in books.items():
    t = t.reindex(stack.index).fillna(0)
    print(f'{n}: alone {sh(t[IS]):.2f} / {sh(t[OOS]):.2f}, corr with stack {t.corr(stack):.2f}, 2020-03 {t["2020-02-20":"2020-04-01"].sum():+.1%} vs stack {stack["2020-02-20":"2020-04-01"].sum():+.1%}, 2022 {t["2022"].sum():+.1%} vs {stack["2022"].sum():+.1%}')
    grid = {(a, c): stack + a * t + c * b20 for a, c in itertools.product((0, .25, .5, 1, 2, 3), (0, .05, .1, .2))}
    for (a, c), x in sorted(grid.items(), key=lambda kv: -sh(kv[1][IS]))[:5]:
        print(f'   a={a} b={c}: IS {sh(x[IS]):.2f} OOS {sh(x[OOS]):.2f} all {sh(x):.2f} dd {((1 + x).cumprod() / (1 + x).cumprod().cummax().clip(lower=1) - 1).min():.1%}')
