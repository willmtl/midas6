# live stack + de-SPAC / reverse-merger shell short book (auditor_scan.book, $5+, SPY hedged, 2% a trade, 126 sessions, 20% borrow fee).
# trades: engine/.cache/shell_shorts.csv (copied from auditor_scan.py shells output). Daily-rebalanced blend.
import pandas as pd
from engine.experiments import auditor_scan as A
def st(x):
    r = x.pct_change().dropna(); f = lambda r: "%.2f / %.2f / %.2f" % (((1 + r).prod() ** (252 / len(r)) - 1) * 100, r.mean() / r.std() * 252 ** .5, ((1 + r).cumprod() / (1 + r).cumprod().cummax().clip(lower=1) - 1).min() * 100)
    return f"{f(r)} | {f(r[:'2023'])} | {f(r['2024':])}"
S = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait']; sr = S.pct_change().dropna()
df = pd.read_csv('engine/.cache/shell_shorts.csv', dtype={'filed': str})
clean = df[(df.entry_px >= 5) & df.short_5.notna()]
for fee in (0.0, 0.20):
    eq, gross = A.book(clean, 2015, fee=fee); r = eq.pct_change().reindex(sr.index).fillna(0)
    print(f"shells fee {fee:.0%}: {st(eq[eq.index >= S.index[0]])}  corr {sr.corr(r):.2f}  gross mean {gross.mean():.0%}")
    for w in (.1, .2, .3, .5): print(f"  stack {1-w:.0%} + shells {w:.0%}: {st(S.iloc[0] * (1 + (1 - w) * sr + w * r).cumprod().reindex(S.index, fill_value=1.0))}")
