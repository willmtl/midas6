"""Standalone Bollinger lower band + low RSI dip buy on the Mag 7 only (AAPL MSFT GOOGL AMZN NVDA META TSLA), 2021+.
Rules and helpers as bb_rsi_standalone.py (entry at the signal close, 20 sessions max, 10 bp a side, idle cash earns 0).
Per stock: all in on a signal, cash otherwise, vs buy and hold. Book: 7 slots of 1/7, vs equal-weight Mag 7 buy and hold.
Columns all | 2021-2023 | 2024+, CAGR / Sharpe / max DD.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/bb_rsi_mag7.py"""
import numpy as np
import pandas as pd
from engine import data

src = open('/app/engine/experiments/bb_rsi_standalone.py').read()
exec(src.split("print('A) top 500")[0])   # signals, trades, book, st, three; no universe load

MAG7 = ('AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA', 'META', 'TSLA')
C = {tk: data.bars(tk, start='2020-01-01').adj_close for tk in MAG7}
idx = C['AAPL']['2021-01-01':].index
ew = pd.DataFrame({tk: c.pct_change() for tk, c in C.items()}).reindex(idx).mean(axis=1)
spy = data.bars('SPY', start='2020-01-01').adj_close.pct_change().reindex(idx)
print(f"{'SPY buy and hold':34s} {three(spy)}")
print(f"{'Mag 7 equal weight buy and hold':34s} {three(ew)}")
RULES = [(th, ex) for th in (25, 30, 35) for ex in ('mid', 'rsi50', 'd5', 'd10')]

print('\nBook, 7 slots of 1/7')
for th, ex in RULES:
    T = []
    for c in C.values():
        sig, r, m = signals(c, th)
        T += trades(c, sig, r, m, ex, 0, idx[0], idx[-1])
    p = np.array([(1 + t[2]).prod() - 1 for t in T]) * 100
    b = book(T, 7, idx)
    print(f"  {f'BB & RSI<{th} exit {ex}':32s} {three(b)} || {len(p)} trades {p.mean():+.2f}%/trade win {np.mean(p > 0) * 100:.0f}% "
          f"in market {(b != 0).mean() * 100:.0f}%")

print('\nPer stock, all in on a signal (BB & RSI<30 / <35, exit close > SMA20)')
for tk, c in C.items():
    print(f"{tk}\n  {'buy and hold':30s} {three(c.pct_change().reindex(idx))}")
    for th in (30, 35):
        sig, r, m = signals(c, th)
        T = trades(c, sig, r, m, 'mid', 0, idx[0], idx[-1])
        x = book(T, 1, idx)
        p = np.array([(1 + t[2]).prod() - 1 for t in T]) * 100
        print(f"  {f'BB & RSI<{th} exit mid':30s} {three(x)} || {len(T)} trades"
              + (f" {p.mean():+.2f}%/trade win {np.mean(p > 0) * 100:.0f}%" if len(p) else ''))
