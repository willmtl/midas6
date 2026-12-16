"""S&P 500 additions. Wikipedia dropped its changes table, so additions come from the constituents table's "Date added"
column (cached HTML in engine/.cache/sp500_wiki.html, curl of List_of_S%26P_500_companies), 2017+: current members
only, names added then removed are missing (survivorship flatters the drift), no deletions. Date = effective date; the announcement
is usually ~5 sessions earlier, so the -5..0 window is the pre-inclusion run-up as an upper bound, not a trade. Tradable:
the post-effective drift (+1..+20, +60, +120 from the effective close), additions vs SPY, deletions vs IWM (deleted
names mostly drop to the S&P 400/600). Renamed / delisted tickers without Polygon bars are skipped. IS <= 2021 | OOS 2022+."""
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.auditor_scan import prices

t = pd.read_html('engine/.cache/sp500_wiki.html')[0]
t = pd.DataFrame({'date': pd.to_datetime(t['Date added'].astype(str).str[:10], errors='coerce'), 'add': t['Symbol']})
t = t[t.date >= '2017-01-01']
H = (-5, 20, 60, 120)
bench = {b: data.bars(b, '2016-01-01')['adj_close'] for b in ('SPY', 'IWM')}
rows = []
for side, col, b in (('add', 'add', 'SPY'),):
    for d, tk in t[['date', col]].dropna().itertuples(index=False):
        try:
            c = prices(str(tk).replace('.', ''), 2016)['adj_close']
        except Exception:
            continue
        i = c.index.searchsorted(d)
        if c.empty or i < 5 or i >= len(c) or (c.index[i] - d).days > 4:
            continue
        r = {'side': side, 'tk': tk, 'd': d}
        for h in H:
            j = i + h
            if 0 <= j < len(c):
                a, z = (c.index[j], c.index[i]) if h < 0 else (c.index[i], c.index[j])
                r[h] = (c[z] / c[a] - 1 - (bench[b].asof(z) / bench[b].asof(a) - 1)) * 100
        rows.append(r)
q = pd.DataFrame(rows)
print(f"{len(t)} changes 2017+, {len(q)} usable events; abnormal % (add vs SPY, del vs IWM), -5 = run-up into effective")
for side in ('add',):
    for name, m in (('all', q.d > '1900'), ('IS <=2021', q.d.dt.year <= 2021), ('OOS 2022+', q.d.dt.year >= 2022)):
        x = q[(q.side == side) & m]
        s = ' | '.join(f"{h:+d}: {x[h].mean():+6.2f} t {x[h].mean() / x[h].std() * np.sqrt(x[h].count()):+5.1f}" for h in H)
        print(f"  {side} {name:10s} n {len(x):3d}  {s}")
