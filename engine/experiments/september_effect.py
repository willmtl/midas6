"""September effect check (Reddit r/WallstreetWhales "S&P 500 on track to finish lower in September"; classic claim: September
is the worst month, down most years). CRSP S&P value-weighted with dividends (Goyal-Welch file, combo_forecast.py reader)
plus SPY (adjusted) for recent years: September mean, % of years down, t vs other months, by period; Q4 after a down vs
up September; book in T-bills in September only vs buy-and-hold.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/september_effect.py"""
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.combo_forecast import g
from engine.experiments.income_etfs import total_return

m = g.CRSP_SPvw.dropna()
spy = total_return("SPY", "1993-01-01")[0]   # with dividends, like CRSP_SPvw (adj_close is split-only)
spy = spy[spy.index < spy.index[-1].to_period('M').to_timestamp()].resample('ME').last().pct_change().dropna()   # drop the (possibly partial) last month
m = pd.concat([m, spy[spy.index > m.index[-1]]])   # SPY after the CRSP file ends
rf = g.Rfree.reindex(m.index).fillna(0.003)
print(f"monthly data {m.index[0]:%Y-%m}..{m.index[-1]:%Y-%m}; recent Septembers:",
      ' '.join(f"{t:%Y} {v * 100:+.1f}%" for t, v in m[m.index.month == 9].tail(8).items()))
for a, b in (('1927', '1949'), ('1950', '1989'), ('1990', '2009'), ('2010', '2030'), ('1927', '2030')):
    x = m[a:b]
    s, o = x[x.index.month == 9], x[x.index.month != 9]
    rk = x.groupby(x.index.month).mean().rank().loc[9]
    print(f"{a}-{b[:4]}: Sept mean {s.mean() * 100:+.2f}% down {(s < 0).mean():.0%} of {len(s)} yrs, others {o.mean() * 100:+.2f}%,"
          f" t {(s.mean() - o.mean()) / (s.var() / len(s) + o.var() / len(o)) ** .5:+.1f}, rank {rk:.0f}/12")
y = m.index.year
q4 = (1 + m[m.index.month >= 10]).groupby(y[m.index.month >= 10]).agg(lambda v: v.prod() if len(v) == 3 else np.nan) - 1   # full Q4s only (2026 ends in Dec)
sp = m[m.index.month == 9].groupby(y[m.index.month == 9]).last()
d = pd.DataFrame({'sep': sp, 'q4': q4}).dropna()
for a, b in (('1927', '1989'), ('1990', '2030')):
    z = d.loc[int(a):int(b)]
    print(f"Q4 after {a}-{b[:4]}: down Sept {z.q4[z.sep < 0].mean() * 100:+.2f}% (n {(z.sep < 0).sum()}), up Sept {z.q4[z.sep >= 0].mean() * 100:+.2f}% (n {(z.sep >= 0).sum()})")
for lab, r in (('buy-and-hold', m), ('T-bills in September', m.where(m.index.month != 9, rf))):
    out = []
    for a, b in (('1950', '1989'), ('1990', '2030')):
        z, e = r[a:b], (r - rf)[a:b]
        out.append(f"{((1 + z).prod() ** (12 / len(z)) - 1) * 100:.2f}% Sharpe {e.mean() / e.std() * 12 ** .5:.2f}")
    print(f"{lab:22s} 1950-1989 {out[0]} | 1990+ {out[1]}")
