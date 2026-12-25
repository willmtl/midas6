"""Shares vs calls by true IV rank on every swing name (user, 2026-12-24: "did we test stock vs calls depending on ivr" /
"fix the data issue and keep trying"). bull_call_ivr had IV rank on only 8 names (13 trades): the full-year 15:50 chains
are too costly. Here IV rank comes from ThetaData's EOD greeks (data.iv_day): 30d ATM IV on one session every other week
over the year before each entry, plus the session before entry; rank = (IV on the session before entry - min) /
(max - min) of those samples.
Per trade: shares (swing path) and one 45d call at delta 0.5 / 0.7 (strike nearest the target delta), held to the swing
exit, marked daily, scaled to the shares' IS risk (k fixed on IS over all trades), f 10%, blended at w10%.
Tables: by IV rank thirds; the hybrid (call when IV rank < cut, shares otherwise) for cuts 0.2 / 0.33 / 0.5, cut picked on IS.
Shortcut: rank on biweekly samples (~26 points), not daily (weekly fetches ran ~4s each, ~5h); the EOD IV is ThetaData's 17:15 close, not 15:50.
Usage: QUOTE=15:50 TK=QQQ THREADS=1 python -u -m engine.experiments.bull_call.bull_call_ivrank"""
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.bull_call.bull_call_swing2 import T, row, show, sess
from engine.experiments.bull_call.bull_call_ivr import call, shares, book

tr = T.copy()
cal = data.bars('QQQ').index   # full calendar: sess starts in 2020, so early-2020 entries had no year before to sample
W = {}   # ticker -> sample sessions needed (weeks with an even ordinal: a subset of the weekly days fetched first)
for r in tr.itertuples():
    s = cal[(cal >= r.d_in - pd.Timedelta(days=365)) & (cal < r.d_in)]
    wk = pd.Series(s, index=s).groupby(s.to_period('W')).max()
    W.setdefault(r.tk, set()).update(wk[[p.ordinal % 2 == 0 for p in wk.index]].tolist() + list(s[-1:]))
print(f"{len(tr)} trades, {len(W)} names, {sum(map(len, W.values()))} sample sessions", flush=True)
IV = {}
for n, (t, days) in enumerate(sorted(W.items())):
    IV[t] = data.atm_iv30(t, sorted(days)); print(f"  {n + 1}/{len(W)} {t}: {len(IV[t])} IV points", flush=True)


def rank(r):
    s = IV[r.tk]
    if s.empty:
        return np.nan
    s = s[(s.index >= r.d_in - pd.Timedelta(days=365)) & (s.index < r.d_in)]
    if len(s) < 13 or s.index[-1] != cal[cal < r.d_in][-1]:   # need the session before entry
        return np.nan
    return (s.iloc[-1] - s.min()) / (s.max() - s.min()) if s.max() > s.min() else np.nan


tr['ivr'] = [rank(r) for r in tr.itertuples()]
print(f"trades with IV rank: {tr.ivr.notna().sum()}; IV rank quartiles {tr.ivr.quantile([.25, .5, .75]).round(2).tolist()}")
ix = list(tr.index[tr.ivr.notna()]); isx = sess < pd.Timestamp('2024-01-01')
MH = {i: shares(next(tr.loc[[i]].itertuples())) for i in ix}
M = {}
for dl in (.5, .7):
    MC = {i: call(tr.tk[i], tr.d_in[i], tr.d_out[i], delta=dl) for i in ix}
    k = book(MH, ix)[1][isx].std() / book(MC, ix)[1][isx].std()
    M[dl] = {i: None if m is None else 1 + k * (m - 1) for i, m in MC.items()}
    print(f"delta {dl}: risk scale k {k:.2f}")

rows = []
for b, (lo, hi) in {'low (< 1/3)': (-1, 1 / 3), 'mid': (1 / 3, 2 / 3), 'high (> 2/3)': (2 / 3, 2)}.items():
    idx = [i for i in ix if lo <= tr.ivr[i] < hi]
    rows += [row(f"IV rank {b}: shares", *book(MH, idx))] + [row(f"IV rank {b}: call d{dl}", *book(M[dl], idx)) for dl in M]
print("\n1. by IV rank thirds (calls at the shares' risk)"); show(rows)

rows = [row('all shares', *book(MH, ix))] + [row(f'all calls d{dl}', *book(M[dl], ix)) for dl in M]
for dl in M:
    for cut in (.2, 1 / 3, .5):
        hyb = {i: (M[dl] if tr.ivr[i] < cut and M[dl][i] is not None else MH)[i] for i in ix}
        rows.append(row(f'hybrid: call d{dl} if IV rank < {cut:.2f}', *book(hyb, ix)))
print("\n2. hybrid: call when IV rank is low, shares otherwise (pick the cut on b_IS)"); show(rows)
tr[['tk', 'd_in', 'd_out', 'r', 'ivr']].to_csv('engine/.cache/bull_call_ivrank_trades.csv')
