"""Wikipedia page views and the market (Moat, Curme, Avakian, Kenett, Stanley & Preis 2013, Sci. Rep. "Quantifying
Wikipedia usage patterns before stock market moves"): when views of finance pages in week t rise above their mean of
the prior 3 weeks, sell at the start of week t+1 (investors gather information before selling); else buy.
Daily English Wikipedia user views 2015-07..2026-12 from the Wikimedia REST API (curl'd to engine/.cache/wiki).
View weeks run Fri..Thu (Friday's UTC day ends after the close); the position is held over the next week (Friday close
to Friday close, total return), SPY / QQQ from 2017 (bars
start 2016-12), 1 bp per switch. Books: Moat long/short, long-only (cash when views rise), and the hit rate of the
sign. CAGR / Sharpe [all | <=2021 | 2022+]. Placebo: the same rule on Nasdaq-100 and Inflation pages.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/wiki_views_moat.py"""
import glob
import json
import os
import pandas as pd
from engine.experiments.income_etfs import total_return

COST = 1e-4
V = {}
for f in sorted(glob.glob('engine/.cache/wiki/*.json')):
    it = json.load(open(f))['items']
    V[os.path.basename(f)[:-5]] = pd.Series([x['views'] for x in it], pd.to_datetime([x['timestamp'][:8] for x in it]))
V = pd.DataFrame(V).resample('W-THU').sum()   # Fri..Thu views: complete before the Friday close (UTC days end 7-8pm ET)
V.index = V.index + pd.Timedelta(days=1)   # label on the Friday the position is set


def show(x):
    def one(s):
        return f"CAGR {((1 + s).prod() ** (52 / len(s)) - 1) * 100:+6.1f}% Shp {s.mean() / s.std() * 52 ** .5:+.2f}"
    return ' | '.join(one(s) for s in (x, x[:'2021'], x['2022':]))


for tk in ('SPY', 'QQQ'):
    tr = total_return(tk, '2016-12-01')[0]   # with dividends: the short side pays them
    px = tr.resample('W-FRI').last(); px = px[px.index <= tr.index[-1]]   # drop the partial last week
    nxt = px.pct_change().shift(-1)['2017':].dropna()
    print(f"\n{tk}  [all | <=2021 | 2022+]\n  buy-and-hold weekly           {show(nxt)}")
    for a in V:
        up = (V[a] > V[a].shift(1).rolling(3).mean()).reindex(nxt.index)
        ls = pd.Series(1.0, nxt.index).where(~up, -1.0)
        lo = (~up).astype(float)
        print(f"  {a:28s} up {up.mean():3.0%}  long/short {show(ls * nxt - COST * ls.diff().abs().fillna(0))}")
        print(f"  {'':28s}         long-only  {show(lo * nxt - COST * lo.diff().abs().fillna(0))}  hit {((ls * nxt) > 0).mean():.0%}")
