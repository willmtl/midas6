"""ATM-offering 8-K short (atm_short.py / merger_arb.py: buyback_8k phrase "at-the-market offering", side -1, entry next open,
20%/yr borrow on full exposure) split biotech/pharma vs the rest, 2026-12-24. Sector = Polygon SIC code as of the filing
(2833-2836 drugs, 8731 bio research = biotech/pharma; no SIC = unknown). Cells as activist_13d.run (all / small $1-10M dvol,
hold 5/21/63). Alone and stack ("A+3D take 4x, wait") + 0.2x / 0.4x of the excess-of-bills short; all / IS 2020-23 / OOS 2024+.
Tails: top 5% of events' share of the summed event returns, and the book's Sharpe without its best 10 days.
`inv`: the Investing.com first-mention long instead (news_pr_burst + inv_check: 2024-07..09 feed-gap events dropped, no fee).
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/atm_bio.py [inv]"""
import contextlib, io, json, os, sys, urllib.error
import numpy as np
import pandas as pd
import yfinance as yf
from engine import data
from engine.experiments import buyback_8k, activist_13d, news_pr_burst

INV = sys.argv[1:] == ['inv']
Q, SIDE, FEE = ('Investing.com', 1, 0) if INV else ('"at-the-market offering"', -1, .20)


def sic(tk, d):
    def build():
        try:
            r = json.loads(data._get(f"https://api.polygon.io/v3/reference/tickers/{tk}?date={d:%Y-%m-%d}"
                                     f"&apiKey={os.environ['POLYGON_API_KEY']}"))['results']
        except urllib.error.HTTPError:
            r = {}
        return pd.DataFrame({'sic': [str(r.get('sic_code') or '')]})
    return data._cached(f"poly_sic/{tk}_{d:%Y-%m}", build).sic.iloc[0]


with contextlib.redirect_stdout(io.StringIO()):
    _, _, e = news_pr_burst.main(Q, 1) if INV else buyback_8k.main(-1, Q)
if INV:
    e = e[~e.filed.between("2024-07-01", "2024-09-30")]
e['sic'] = [sic(t, d) for t, d in zip(e.ticker, e.filed)]
e['grp'] = np.where(e.sic.str[:3].eq('283') | e.sic.eq('8731'), 'biotech/pharma', np.where(e.sic.eq(''), 'unknown', 'non-bio'))
E = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait']
stk = E.pct_change().dropna()
rf = yf.download('BIL', start='2016-01-01', progress=False, auto_adjust=True)['Close'].squeeze().pct_change()
sh = lambda x: x.mean() / x.std() * 252 ** .5 if x.std() > 0 else 0.0


def st(x):
    eq = (1 + x).cumprod()
    return ' | '.join(f"{(1 + y).prod() ** (252 / len(y)) - 1:+6.1%} {sh(y):5.2f} {((1 + y).cumprod() / (1 + y).cumprod().cummax() - 1).min():+5.0%}"
                      for y in (x, x[:'2023'], x['2024':]))


out = [Q, f"events {len(e)} by group {e.grp.value_counts().to_dict()}", "cells: CAGR Sharpe DD  all | IS 2020-23 | OOS 2024+"]
ix = stk.index
out.append(f"stack alone {st(stk)}")
for g in ('biotech/pharma', 'non-bio'):
    with contextlib.redirect_stdout(io.StringIO()):
        books, _, eg = activist_13d.run(e[e.grp == g][['ticker', 'filed']].copy(), Q, 0, SIDE, '2023-12-31' if INV else '2020-12-31')
    out.append(f"\n== {g}: {len(eg)} tradable events, {(eg.dvol <= 1e7).sum()} small (dvol <= $10M)")
    for cell, x in books.items():
        x = x[~x.index.duplicated()] - FEE / 252
        y, f = x.reindex(ix).fillna(0), rf.reindex(ix).fillna(0)
        out.append(f"  {str(cell):14s} alone {st(y)} corr {y.corr(stk):+.2f} | Sh w/o best 10 days {sh(y.drop(y.nlargest(10).index)):5.2f}")
        for w in (.2, .4):
            out.append(f"  {'   stack+%.1fx' % w:14s}       {st(stk + w * (y - f))}")
print('\n'.join(out))
