# Shared helpers for the List 12 commodity tests: external files in engine/.cache/ext, adjusted closes, past-only terciles.
import numpy as np, pandas as pd
import engine.data as D
from engine.experiments.l4.common import line
EXT = D.ROOT / 'ext'
def px(*tks):
    """Equal-weight index of adjusted closes (dates normalized, tz-naive)."""
    p = pd.concat([D.bars(t, start='2005-01-01')['adj_close'].rename(t) for t in tks], axis=1)
    p.index = pd.to_datetime(p.index).tz_localize(None).normalize()
    return p
def fwd(p, n, lag=0):
    """Mean forward n-session return of the columns, entry `lag` sessions after the signal date close."""
    return (p.shift(-lag - n) / p.shift(-lag) - 1).mean(1)
def terc(s, min_hist=36):
    """+1 top third / -1 bottom third of all EARLIER values (expanding, past only), 0 between, NaN when too short."""
    out = pd.Series(np.nan, s.index)
    for i in range(min_hist, len(s)):
        h = s.iloc[:i].dropna()
        if len(h) >= min_hist and pd.notna(s.iloc[i]):
            out.iloc[i] = 1 if s.iloc[i] >= h.quantile(2 / 3) else -1 if s.iloc[i] <= h.quantile(1 / 3) else 0
    return out
def at_session(dates, idx):
    """First session on or after each date."""
    pos = idx.searchsorted(pd.DatetimeIndex(dates))
    return pd.Series([idx[k] if k < len(idx) else pd.NaT for k in pos], index=dates)
def report(rows, sig_cols, r_col='r'):
    """rows: DataFrame indexed by session date with signal columns in {-1,0,1} and forward return r (fraction).
    Long/short trade P&L in bp, per rule: line() + ex-top-10% sum and long/short medians."""
    out = []
    for c in sig_cols:
        g = rows[rows[c].isin([1, -1])]
        pnl = (g[c] * g[r_col] * 1e4)
        out.append(line(c, pnl))
        for lab, a, b in (('IS 2020-23', '2020', '2024'), ('OOS 2024+', '2024', '2100')):
            p = pnl[(pnl.index >= a) & (pnl.index < b)]
            if not len(p): continue
            k = max(1, len(p) // 10)
            L, S = rows.loc[p.index][c] == 1, rows.loc[p.index][c] == -1
            out.append(f'   {lab:10s} n {len(p):3d} sum {p.sum() / 100:+7.1f}pt median {p.median() / 100:+.2f}% win {(p > 0).mean():.0%} '
                       f'ex-top10%|x| {p.drop(p.abs().nlargest(k).index).sum() / 100:+7.1f}pt | long n {L.sum()} med {g.loc[p.index][r_col][L].median():+.2%} '
                       f'short n {S.sum()} med {g.loc[p.index][r_col][S].median():+.2%}')
    return out
