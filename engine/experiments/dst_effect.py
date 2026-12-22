"""Daylight-saving weekend effect (Kamstra, Kramer & Levi 2000, AER "Losing sleep at the market"): the trading day after a
DST change (spring and fall) is worse than other Mondays. Nasdaq Composite price index from FRED (1971+, curl'd CSV) and
QQQ 2017+. US rule: 1987-2006 first Sunday of April / last Sunday of October, 2007+ second Sunday of March / first Sunday
of November (1971-1986 last Sunday of April). Mean return of the first session after the change vs all other Mondays.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/dst_effect.py"""
import numpy as np
import pandas as pd


def sunday(y, mo, k):   # k-th Sunday (k = -1 last)
    d = pd.date_range(f'{y}-{mo:02d}-01', periods=31, freq='D')
    s = d[(d.month == mo) & (d.dayofweek == 6)]
    return s[k]


def changes(y):
    if y in (1974, 1975):   # energy-crisis year-round DST: spring forward 1974-01-06 / 1975-02-23
        return pd.Timestamp({1974: '1974-01-06', 1975: '1975-02-23'}[y]), sunday(y, 10, -1)
    if y >= 2007:
        return sunday(y, 3, 1), sunday(y, 11, 0)
    if y >= 1987:
        return sunday(y, 4, 0), sunday(y, 10, -1)
    return sunday(y, 4, -1), sunday(y, 10, -1)


nq = pd.read_csv('engine/.cache/fred/NASDAQCOM.csv', index_col=0, parse_dates=True, na_values='.').iloc[:, 0].dropna()
r = nq.pct_change().dropna()
ev = {}
for y in range(1971, 2027):
    for lab, s in zip(('spring', 'fall'), changes(y)):
        i = r.index.searchsorted(s)
        if i < len(r):
            ev[r.index[i]] = lab
ev = pd.Series(ev)
mon = r[(r.index.dayofweek == 0) & ~r.index.isin(ev.index)]
print(f"Nasdaq 1971+: other Mondays {mon.mean() * 1e4:+.1f} bp (n {len(mon)}), all days {r.mean() * 1e4:+.1f} bp")
for per, a, b in (('1971-1999', '1971', '1999'), ('2000-2016', '2000', '2016'), ('2017+', '2017', '2030'), ('all', '1971', '2030')):
    for lab in ('spring', 'fall', 'both'):
        x = r.reindex(ev[a:b].index if lab == 'both' else ev[a:b][ev[a:b] == lab].index)
        m = mon[a:b]
        t = (x.mean() - m.mean()) / np.sqrt(x.var() / len(x) + m.var() / len(m))
        print(f"  {per:10s} {lab:6s} n {len(x):3d} mean {x.mean() * 1e4:+6.1f} bp vs Mondays {m.mean() * 1e4:+5.1f} diff t {t:+.1f} hit {(x > 0).mean():.0%}")
