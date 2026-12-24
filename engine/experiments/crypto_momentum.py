"""Crypto momentum, standalone and beside the live stack (engine/.cache/stack_equity.csv 'A+3D take 4x, wait').
EODHD daily crypto bars (UTC days, 7 days a week). Signal at day t's close, held from t+1, 10 bp a side.
- TSMOM: long the coin when its L-day return > 0, else cash (T-bills ignored, conservative)
- XS: long the k best of the coins by L-day return, only if that return > 0 (absolute filter)
Pick on IS 2018..2022, read OOS 2023+. Overlay on the stack: stack + w x sleeve on stack sessions (crypto weekend P&L
summed into the next session). Run in backend: PYTHONPATH=/app python engine/experiments/crypto_momentum.py"""
import os
import itertools, time, urllib.error, pandas as pd
from engine import data

COINS = ('BTC', 'ETH', 'SOL', 'XRP', 'LTC', 'ADA', 'DOGE', 'BCH', 'LINK', 'XLM')
def px(c):   # EODHD daily crypto (Polygon's plan only reaches back to 2024)
    rows = data._cached(f'crypto_eodhd/{c}', lambda: pd.DataFrame(data._eodhd(f'eod/{c}-USD.CC', **{'from': '2014-01-01', 'to': '2026-12-20'})))
    return rows.assign(d=pd.to_datetime(rows.date)).set_index('d').adjusted_close
P = pd.DataFrame({c: px(c) for c in COINS}).sort_index()
P = P.where(P.notna().cumsum() > 90)   # skip each coin's first 90 days (listing noise)
R = P.pct_change(fill_method=None)
stack = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait'].pct_change().dropna()
sh = lambda x, n=365: x.mean() / x.std() * n ** .5
IS, OOS = slice('2018-01-01', '2022-12-31'), slice('2023-01-01', None)

def tsmom(c, L):
    w = (P[c] / P[c].shift(L) - 1 > 0).astype(float).shift(1)
    return (w * R[c] - w.diff().abs() * 1e-3).fillna(0)
def xs(L, k):
    m = P / P.shift(L) - 1
    w = (m.rank(axis=1, ascending=False).le(k) & (m > 0)).astype(float).div(k).shift(1).fillna(0)
    return (w * R.fillna(0)).sum(axis=1) - w.diff().abs().sum(axis=1) * 1e-3
def on_stack(x):   # crypto days -> stack sessions (weekend P&L lands on the next session)
    return (1 + x).cumprod().reindex(stack.index, method='ffill').pct_change().fillna(0)

sleeves = {f'TSMOM {c} {L}d': tsmom(c, L) for c, L in itertools.product(('BTC', 'ETH'), (10, 20, 50, 100, 200))}
sleeves |= {f'XS top{k} {L}d': xs(L, k) for L, k in itertools.product((7, 14, 30, 60, 90), (1, 3, 5))}
sleeves['hold BTC'] = R['BTC'].fillna(0)
def ens(short):   # every coin x every lookback, no selection: sign of L-day return, inverse 30d vol, 20% annual vol per coin-signal
    vol = R.rolling(30).std() * 365 ** .5
    w = sum(((P / P.shift(L) - 1 > 0).astype(float) - (P / P.shift(L) - 1 <= 0) * short) for L in (10, 20, 50, 100, 200)) / 5
    w = (w * (0.2 / vol).clip(upper=2)).where(P.notna()).div(P.notna().sum(axis=1), axis=0).shift(1).fillna(0)
    return (w * R.fillna(0)).sum(axis=1) - w.diff().abs().sum(axis=1) * 1e-3
sleeves['ensemble TSMOM long/cash'], sleeves['ensemble TSMOM long/short'] = ens(0), ens(1)
rows = []
for n, x in sleeves.items():
    y = on_stack(x)
    comb = {w: stack + w * y for w in (0.05, 0.1, 0.2, 0.3, 0.5, 1, 2, 3)}
    w, c = max(comb.items(), key=lambda t: sh(t[1][IS], 252))
    dd = ((1 + x[IS.start:]).cumprod() / (1 + x[IS.start:]).cumprod().cummax().clip(lower=1) - 1).min()
    rows.append(dict(rule=n, IS=sh(x[IS]), OOS=sh(x[OOS]), dd=dd, corr=y.corr(stack), w=w,
                     comb_IS=sh(c[IS], 252), comb_OOS=sh(c[OOS], 252), comb_all=sh(c, 252)))
T = pd.DataFrame(rows).sort_values('comb_IS', ascending=False).round(2)
print(f'stack: all {sh(stack, 252):.2f} IS {sh(stack[IS], 252):.2f} OOS {sh(stack[OOS], 252):.2f}; coin starts:', P.apply(lambda s: s.first_valid_index().date()).to_dict())
print(T.to_string(index=False))
_tmp = str('engine/reports/crypto_momentum.md') + ".tmp"
open(_tmp, 'w').write('# Crypto momentum vs the stack\n\n```\n' + T.to_string(index=False) + '\n```\n')
os.replace(_tmp, 'engine/reports/crypto_momentum.md')
