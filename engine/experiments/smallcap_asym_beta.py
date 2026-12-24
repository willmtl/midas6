"""Asymmetric beta to SPY on small caps, 2026-12-24 (user: "low cap follow spy so we need to use them as beta and enter the one
with asymetric beta"). Each month end, trailing 252 days: up-beta = beta on SPY-up days, down-beta = beta on SPY-down days,
asym = up - down. Universe and bad-print mask = smallcap_signals.py (flagship panel, cap < $2B, 20-day $vol >= $5M).
First: does asym persist (rank corr of trailing asym with the next 252 days' asym)? Then monthly quintile books, equal weight,
25 bp a side on turnover: Q5 (most up-asym), Q1 (most down-asym), Q5-Q1, Q5 minus the equal-weight universe. Ang/Chen/Xing
2006 say high downside beta is paid, so Q1 may beat Q5. Tails per no-average-verdicts, then stack + k x stream over bills.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/smallcap_asym_beta.py"""
import os, pickle
import numpy as np
import pandas as pd
import yfinance as yf
from engine import data
from engine.experiments.auditor_scan import prices

COST, W = 25e-4, 252
P = pickle.load(open('/app/.data/panels.pkl' if os.path.exists('/app/.data/panels.pkl') else 'engine/.cache/panels.pkl', 'rb'))   # our own EXPORT_PANELS output
mc = P['mktcap_usd']
B = {}
for t in [t for t in mc.columns if (mc[t] < 2e9).any()]:
    try:
        b = prices(t, 2015)
    except Exception:
        continue
    if len(b) > 250:
        B[t] = b
c = pd.DataFrame({t: b.adj_close for t, b in B.items()}).sort_index()['2015-01-01':].astype(float)
dv = pd.DataFrame({t: (b.close * b.volume).rolling(20).mean() for t, b in B.items()}).reindex(c.index).astype(float)
small = (mc[list(B)] < 2e9)
small.index = small.index + pd.offsets.MonthBegin(1)
live = small.reindex(c.index, method='ffill', limit=100).fillna(False).astype(bool) & (dv >= 5e6)
r = c.pct_change(fill_method=None)
# same fake-print mask as smallcap_signals.py
V = pd.DataFrame({t: b.volume for t, b in B.items()}).reindex(c.index).astype(float)
lr = np.log1p(r)
big = r > 1
rev_next, rev_prev = big & (lr.shift(-1) < -.5 * lr), big & (lr.shift() < -.5 * lr)
spl = pd.DataFrame(False, c.index, c.columns)
for t in big.columns[big.any()]:
    for d in pd.to_datetime(data.splits(t).execution_date):
        spl.loc[d - pd.Timedelta(days=3):d + pd.Timedelta(days=3), t] = True
fake = rev_next | rev_prev | (big & (V < 1000)) | (big & spl)
r = r.mask(fake | rev_next.shift().fillna(False) | rev_prev.shift(-1).fillna(False)).clip(-.9, 3)
s = data.bars('SPY', '2015-01-01').adj_close.astype(float).pct_change().reindex(r.index)


def betas(R, x):
    """Nan-aware OLS slope of each column of R on x."""
    m = ~np.isnan(R)
    xm = np.where(m, x[:, None], np.nan)
    dx, dy = xm - np.nanmean(xm, 0), R - np.nanmean(R, 0)
    b = np.nansum(dx * dy, 0) / np.nansum(dx * dx, 0)
    return np.where(m.sum(0) >= 60, b, np.nan)


def asym(lo, hi):
    R, x = r.iloc[lo:hi].values, s.iloc[lo:hi].values
    ok = ~np.isnan(x)
    R, x = R[ok], x[ok]
    up, dn = x > 0, x < 0
    return betas(R[up], x[up]) - betas(R[dn], x[dn])


ends = [r.index.get_loc(d) for d in r.groupby(r.index.to_period('M')).tail(1).index]
out = [__doc__.split('\n')[0], f"{r.shape[1]} names, {r.index[0].date()}..{r.index[-1].date()}"]

# 1) persistence: trailing asym vs next-252-day asym, live names
pc = []
for i in ends:
    if i >= W and i + W < len(r):
        a0, a1 = asym(i - W + 1, i + 1), asym(i + 1, i + 1 + W)
        ok = live.iloc[i].values & ~np.isnan(a0) & ~np.isnan(a1)
        if ok.sum() > 50:
            pc.append((r.index[i], pd.Series(a0[ok]).rank().corr(pd.Series(a1[ok]).rank()), ok.sum()))
pc = pd.DataFrame(pc, columns=['d', 'rho', 'n']).set_index('d')
out.append(f"\n== persistence (rank corr, trailing 252d asym vs next 252d asym): median {pc.rho.median():.3f}, "
           f"positive {(pc.rho > 0).mean() * 100:.0f}% of {len(pc)} months, names/month {int(pc.n.median())}")
out.append("   by year: " + ' '.join(f"{y} {v:.2f}" for y, v in pc.rho.groupby(pc.index.year).median().items()))

# 2) monthly quintile books, held to the next month end
keys = ('Q1', 'Q2', 'Q3', 'Q4', 'Q5', 'ALL')
books = {k: pd.Series(np.nan, r.index) for k in keys}
prev = {k: pd.Series(dtype=float) for k in keys}
for j, i in enumerate(ends[:-1]):
    if i < W:
        continue
    a = pd.Series(asym(i - W + 1, i + 1), r.columns)[live.iloc[i]].dropna()
    if len(a) < 50:
        continue
    q = pd.qcut(a.rank(method='first'), 5, labels=list(keys[:5]))
    hold = r.iloc[i + 1:ends[j + 1] + 1]
    for k in keys:
        names = a.index if k == 'ALL' else q[q == k].index
        w = pd.Series(1 / len(names), names)
        turn = w.sub(prev[k], fill_value=0).abs().sum()
        prev[k] = w
        d = hold[names].mean(1).fillna(0)   # shortcut: daily equal weight, drift ignored
        d.iloc[0] -= turn * COST
        books[k].iloc[i + 1:ends[j + 1] + 1] = d.values
bk = pd.DataFrame(books).dropna()
bk['Q5-Q1'] = bk.Q5 - bk.Q1
bk['Q5-ALL'] = bk.Q5 - bk.ALL
bk['Q1-ALL'] = bk.Q1 - bk.ALL

E = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait']
stk = E.pct_change().dropna()
f = yf.download('BIL', start='2015-01-01', progress=False, auto_adjust=True)['Close'].squeeze().pct_change()
sh = lambda x: x.mean() / x.std() * 252 ** .5 if len(x) > 20 and x.std() > 0 else np.nan
cagr = lambda x: (1 + x).prod() ** (252 / len(x)) - 1
out.append(f"\n== books {bk.index[0].date()}.. (CAGR / Sharpe / maxDD | Sharpe by period | without best 10 days | beta to SPY)")
for k in bk:
    p = bk[k]
    eq = (1 + p).cumprod()
    sp = s.reindex(p.index)
    out.append(f"  {k:7s} {cagr(p) * 100:6.1f}% / {sh(p):5.2f} / {(eq / eq.cummax() - 1).min() * 100:4.0f}% | 2016-19 "
               f"{sh(p[:'2019']):5.2f} 2020-23 {sh(p['2020':'2023']):5.2f} 2024+ {sh(p['2024':]):5.2f} | ex10 "
               f"{sh(p.drop(p.nlargest(10).index)):5.2f} | beta {p.cov(sp) / sp.var():.2f}")
out.append("  yearly return:  " + ' '.join(f"{k:>7s}" for k in bk))
for y, g in bk.groupby(bk.index.year):
    out.append(f"   {y}         " + ' '.join(f"{((1 + g[k]).prod() - 1) * 100:+6.1f}%" for k in bk))

out.append("\n== stack + k x stream (long-only books over bills; long-short as is): all / IS 2020-23 / OOS 2024+")
m0 = pd.concat([stk, f], axis=1, join='inner').dropna()
base = m0.iloc[:, 0] - m0.iloc[:, 1]
out.append(f"  stack alone {sh(base):.2f} / {sh(base[:'2023']):.2f} / {sh(base['2024':]):.2f}")
for k in ('Q5', 'Q1', 'Q5-Q1', 'Q5-ALL', 'Q1-ALL'):
    x = (bk[k] - (0 if '-' in k else f.reindex(bk.index).fillna(0))).reindex(base.index)
    for kk in (0.25, 0.5, 1):
        mix = (base + kk * x).dropna()
        out.append(f"  + {kk} x {k:7s} {sh(mix):.2f} / {sh(mix[:'2023']):.2f} / {sh(mix['2024':]):.2f} | corr {base.corr(x):+.2f}")
print('\n'.join(out))
open('engine/reports/smallcap_asym_beta.txt', 'w').write('\n'.join(out) + '\n')
