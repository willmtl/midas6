"""Ex-dividend trades on the dividend payers with cached ThetaData chains, 2020-03..2025-12 (2026 chains skipped: the
running year is re-fetched daily). Per ex-date E (first session on/after the ex date), P = the session before:
  stock run-up    buy close E-11, sell close P (sold before ex, no dividend)       [pre-ex run-up anomaly]
  stock capture   buy close P, sell close E, + dividend                             [drop smaller than the dividend?]
  call run-up     ~30 DTE ATM call bought at the ask E-11, sold at the bid P
  call on ex-day  ~30 DTE ATM call bought at the ask at E, sold at the bid 10 sessions later
Each against a control: the same trade on every 5th session at least 15 sessions from any ex-date. Stock legs pay
10 bps a side (shortcut, no borrow / tax)."""
import os
import numpy as np
import pandas as pd
from engine import data

NAMES = ('AAPL', 'ABBV', 'ABT', 'AMAT', 'AVGO', 'AXP', 'BAC', 'CAT', 'COST', 'CSCO', 'CVX', 'GS', 'HD', 'IBM', 'JNJ', 'JPM',
         'KO', 'LIN', 'LLY', 'MA', 'MCD', 'MRK', 'MS', 'MSFT', 'ORCL', 'PEP', 'PG', 'PM', 'QCOM', 'TMO', 'TXN', 'UNH', 'V',
         'WFC', 'WMT', 'XOM')
YEARS, C = range(2020, 2026), 0.001
rows = []


def call_trade(ch, sess, i0, i1, spot):   # buy the ~30 DTE ATM call at i0's ask, sell the same contract at i1's bid
    g = ch.get(sess[i0])
    if g is None: return np.nan
    g = g[(g.right == 'C') & (g.expiration - sess[i0]).dt.days.between(20, 45) & (g.ask > 0)]
    if g.empty: return np.nan
    g = g[g.expiration == g.expiration.iloc[((g.expiration - sess[i0]).dt.days - 30).abs().argmin()]]
    k = g.iloc[(g.strike - spot[i0]).abs().argmin()]
    h = ch.get(sess[i1])
    x = h[(h.right == 'C') & (h.expiration == k.expiration) & (h.strike == k.strike)] if h is not None else []
    return x.bid.iloc[0] / k.ask - 1 if len(x) else np.nan


for tk in NAMES:
    dv = data.dividends(tk)
    if dv.empty: continue
    b = data.bars(tk, start='2019-12-01').loc['2020-03-01':'2025-12-31']
    sess, px, pa = b.index, b.close.to_numpy(), b.adj_close.to_numpy()   # strikes on raw px, stock legs on split-adjusted pa
    ch = {d: g for d, g in pd.concat([data.chain_eod(tk, y) for y in YEARS]).groupby('date')}
    ex = pd.to_datetime(dv.ex_dividend_date)
    E = {int(np.searchsorted(sess, d)): a for d, a in zip(ex, dv.cash_amount) if sess[0] <= d <= sess[-1]}
    near = np.zeros(len(sess), bool)
    for e in E: near[max(0, e - 15):e + 15] = True
    for kind, starts in (('event', list(E)), ('control', [i for i in range(10, len(sess) - 11, 5) if not near[i]])):
        for e in starts:
            if e < 11 or e + 10 >= len(sess): continue
            a = E.get(e, 0)
            rows.append(dict(tk=tk, kind=kind, d=sess[e],
                             s_run=pa[e - 1] / pa[e - 11] - 1 - 2 * C, s_cap=pa[e] / pa[e - 1] - 1 + a / px[e - 1] - 2 * C,
                             c_run=call_trade(ch, sess, e - 11, e - 1, px), c_ex=call_trade(ch, sess, e, e + 10, px)))
    print(tk, len(E), flush=True)

df = pd.DataFrame(rows)
_tmp = str('engine/.cache/dividend_opts.csv') + ".tmp"
df.to_csv(_tmp, index=False)
os.replace(_tmp, 'engine/.cache/dividend_opts.csv')
lab = {'s_run': 'stock run-up (E-10 -> P)', 's_cap': 'stock capture (P -> E, + div)', 'c_run': 'call run-up (E-10 -> P)',
       'c_ex': 'call bought on ex-day (E -> E+10)'}
print(f"{len(df[df.kind == 'event'])} ex-dates, {df.tk.nunique()} names. mean / median / win / t   [event | control]")
for c, n in lab.items():
    s = lambda k: (lambda v: f"{v.mean() * 100:+6.2f}% {v.median() * 100:+6.2f}% {(v > 0).mean():4.0%} t{v.mean() / v.std() * len(v) ** .5:5.1f} n{len(v)}")(df.loc[df.kind == k, c].dropna())
    print(f"{n:36s} {s('event')} | {s('control')}")
ev = df[df.kind == 'event']
print('by year, event mean %:', {c: ev.groupby(ev.d.dt.year)[c].mean().mul(100).round(2).to_dict() for c in lab})
