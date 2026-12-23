"""Treasury auction cycle (Lou, Yan & Zhang 2013, RFS "Anticipated and repeated shocks in liquid markets"): dealers
absorb new supply, so Treasury prices fall in the days before an auction and recover after it. Auction dates from the
fiscaldata.treasury.gov auctions_query API (curl'd to engine/.cache/treasury), coupon Notes/Bonds 2016-06..2026-12.
10-year auctions (10-Year and reopenings 9-Year x-Month) -> IEF, 30-year (30-Year, 29-Year x-Month) -> TLT, all
2/3/5/7-year notes -> IEI. Window returns around the auction day d (close-to-close, total return incl. distributions):
pre = d-5 -> d-1 close, day = d-1 -> d, post = d -> d+5. Compared with the mean 5-day return over all days. Mean %,
t (overlapping windows: n capped at span / h), n [all | <=2021 | 2022+], and a book
short pre / long post, 2 bp per switch, vs the ETF.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/treasury_auction.py"""
import json
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.income_etfs import total_return

A = pd.DataFrame(json.load(open('engine/.cache/treasury/auctions.json'))['data'])
A['d'] = pd.to_datetime(A.auction_date)
SETS = {'IEF': A.security_term.str.match(r'(10-Year|9-Year)'), 'TLT': A.security_term.str.match(r'(30-Year|29-Year)'),
        'IEI': A.security_term.str.match(r'(2-Year|3-Year|5-Year|7-Year|[1-6]-Year \d+-Month)')}


def stat(x, h):
    def one(s):   # h-day windows overlap (all-days base; IEI's 2/5/7-year auctions share a week): n capped at span / h
        if len(s) <= 5:
            return 'n/a'
        ne = min(len(s), max((c.index.get_loc(s.index[-1]) - c.index.get_loc(s.index[0]) + h) / h, 1))
        return f"{s.mean() * 100:+.3f}% t {s.mean() / s.std() * ne ** .5:+4.1f} n {len(s):3d}"
    return ' | '.join(one(s) for s in (x, x[:'2021'], x['2022':]))


for tk, m in SETS.items():
    c = total_return(tk, '2016-12-01')[0]   # incl. distributions: monthly ex-dates near auctions biased the windows and the short leg
    days = pd.DatetimeIndex(sorted(set(A.d[m]))).intersection(c.index)
    i = c.index.get_indexer(days)
    i = i[(i >= 5) & (i < len(c) - 5)]
    w = lambda a, b: pd.Series(c.values[i + b] / c.values[i + a] - 1, c.index[i])
    base = c.pct_change(5).dropna()
    print(f"\n{tk}: {len(i)} auctions  [all | <=2021 | 2022+]")
    print(f"  any 5 days        {stat(base, 5)}")
    for lab, (a, b) in (('pre  d-5 -> d-1', (-5, -1)), ('day  d-1 -> d', (-1, 0)), ('post d -> d+5', (0, 5)), ('post-pre', (None, None))):
        x = w(0, 5) - w(-5, -1) if a is None else w(a, b)
        print(f"  {lab:17s} {stat(x, 10 if a is None else b - a)}")
    pos = pd.Series(0.0, c.index)
    for k in i:
        pos.iloc[k - 5:k - 1] = -1   # held over d-4..d-1 returns: short into the auction
        pos.iloc[k:k + 5] = 1        # long d+1..d+5
    r = c.pct_change().fillna(0)
    book = (pos.shift() * r - 2e-4 * pos.diff().abs().fillna(0))['2017':]
    sh = lambda s: f"Shp {s.mean() / s.std() * 252 ** .5:+.2f} ann {s.mean() * 252 * 100:+.1f}%"
    print(f"  book short pre / long post: {sh(book)} | {sh(book[:'2021'])} | {sh(book['2022':])}   {tk} hold {sh(r['2017':])}")
