"""Intraday crypto momentum on EODHD hourly bars (history starts ~2021; earlier hours are empty).
Hourly TSMOM: sign of the past N-hour return (N = 3..168), entered at the next hour's open, held 1 / 4 / 24 hours (non-overlapping
rebalance), long-flat and long-short, 10 bp a side. Ensemble = mean of all N for a coin. Picked IS 2021-06..2022, judged OOS 2023+.
Daily P&L is then laid beside the stack (overlay weight picked IS). Run in backend: PYTHONPATH=/app python engine/experiments/crypto_intraday_momentum.py"""
import datetime as dt, itertools, pandas as pd
from engine import data

def hourly(c):
    def build():
        rows, t = [], int(dt.datetime(2020, 6, 1).timestamp())
        while t < dt.datetime(2026, 12, 21).timestamp():
            rows += data._eodhd(f'intraday/{c}-USD.CC', interval='1h', **{'from': t, 'to': t + 86400 * 100}); t += 86400 * 100
        return pd.DataFrame(rows)
    r = data._cached(f'crypto_eodhd_1h/{c}', build).drop_duplicates('timestamp')
    return r.assign(d=pd.to_datetime(r.timestamp, unit='s')).set_index('d').close.sort_index()

P = pd.DataFrame({c: hourly(c) for c in ('BTC', 'ETH', 'SOL')}).asfreq('h').ffill(limit=3)
R = P.pct_change().fillna(0)
sh = lambda x: x.mean() / x.std() * 365 ** .5 if x.std() else float('nan')   # daily series, crypto trades every day
IS, OOS = slice('2021-06-01', '2022-12-31'), slice('2023-01-01', None)
def sleeve(c, N, H, ls):
    s = (P[c] / P[c].shift(N) - 1 > 0).astype(float)
    if ls: s = s * 2 - 1
    w = s.iloc[::H].reindex(P.index).ffill().shift(1).fillna(0)   # signal at bar close, earn from the next bar
    return (w * R[c] - w.diff().abs() * 1e-3).resample('D').sum()
res = {(c, N, H, ls): sleeve(c, N, H, ls) for c, N, H, ls in itertools.product(P.columns, (3, 6, 12, 24, 48, 96, 168), (1, 4, 24), (0, 1))}
tab = pd.DataFrame({k: (sh(v[IS]), sh(v[OOS])) for k, v in res.items()}, index=['IS', 'OOS']).T.sort_values('IS', ascending=False)
print('top 10 sleeves by IS (coin, N hours, hold H, long-short):'); print(tab.head(10).round(2).to_string())
print(f'OOS Sharpe > 1.5 among all {len(tab)}: {(tab.OOS > 1.5).sum()}, IS>1 and OOS>1: {((tab.IS > 1) & (tab.OOS > 1)).sum()}')
hold = {c: R[c].resample('D').sum() for c in P.columns}; print('buy & hold IS/OOS:', {c: (round(sh(v[IS]), 2), round(sh(v[OOS]), 2)) for c, v in hold.items()})
for H in (1, 4, 24):
    e = pd.concat([res[c, N, H, ls] for c in P.columns for N in (3, 6, 12, 24, 48, 96, 168) for ls in (0,)], axis=1).mean(axis=1)
    print(f'ensemble long-flat H={H}: IS {sh(e[IS]):.2f} OOS {sh(e[OOS]):.2f}')
stack = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait'].pct_change().dropna()
best = res[tab.index[0]]
on = (1 + best).cumprod().reindex(stack.index, method='ffill').pct_change().fillna(0)
s2 = lambda x: x.mean() / x.std() * 252 ** .5
print(f'stack {s2(stack[IS]):.2f} / {s2(stack[OOS]):.2f}')
for w in (.05, .1, .2, .5, 1):
    x = stack + w * on; print(f'stack + {w} x best IS sleeve {tab.index[0]}: IS {s2(x[IS]):.2f} OOS {s2(x[OOS]):.2f}')
