"""Sharpe-3 round 44: short-side sleeves from short_leads_real_borrow.py events as daily return streams (backlog: ATM-offering shorts
with IBKR fee >= 10% at entry; de-SPAC shell shorts, plain and covered at the close the fee first doubles from entry).
Each shortable event: short at the first open, marked daily at the close, real fee of each held day (carried forward) /360 per calendar
day on the marked notional, 25 bp a side; equal entry notional per event, sleeve scaled so its mean gross exposure is 1.
Raw short, and hedged with a long SPY of the same marked notional. Daily returns to _short_r44.csv (cwd) for backend/sharpe3_round44.py.
  deck-stack exec backend -- timeout 2h env THREADS=1 python -u -W ignore -m engine.experiments.sharpe3_short_sleeve"""
import numpy as np, pandas as pd
s = open("engine/experiments/short_leads_real_borrow.py").read()
import urllib.error
from engine.experiments import auditor_scan as _A
_qc = _A.quarter_changes
def _safe(q, fetch=_A.auditor_changes, name="auditor"):  # shortcut: SEC search 500s on the live quarter; its events cannot finish a hold anyway
    try:
        return _qc(q, fetch, name)
    except urllib.error.HTTPError:
        return pd.read_parquet(sorted(__import__("glob").glob(f"engine/.cache/edgar/{name}_*.parquet"))[0]).head(0)
_A.quarter_changes = _safe
exec(s[s.index("import contextlib"):s.index("rows = []")])
spy = SPY.close if "close" in SPY else SPY.adj_close
P = {}
for lead, t, f, w in J:
    d0 = w.index[0]
    b = B.get(t)
    pre = b[(b.index < d0) & (b.index >= d0 - pd.Timedelta(days=7))] if b is not None else None
    if pre is None or not len(pre) or not pre.available.iloc[-1] > 0:
        continue
    fee0 = pre.fee.iloc[-1]
    fee = b.reindex(b.index.union(w.index)).ffill().reindex(w.index).fee.fillna(fee0)
    c = w.close
    mark = (c.shift(1).fillna(w.open.iloc[0]) / w.open.iloc[0])        # short notional marked at the prior close (entry = 1)
    r = -(c / c.shift(1).fillna(w.open.iloc[0]) - 1) * mark            # short P&L per entry notional
    days = pd.Series(w.index, w.index).diff().dt.days.fillna(1)
    r = r - fee / 100 / 360 * days * mark
    sp = spy.reindex(w.index).ffill()
    h = r + (sp / sp.shift(1) - 1).fillna(0) * mark                      # long SPY hedge, same notional
    r.iloc[0] -= COST; h.iloc[0] -= COST; r.iloc[-1] -= COST; h.iloc[-1] -= COST
    names = {"shell": [("de-SPAC short", True)], "auditor": [("auditor-resignation short", True)]}.get(lead, [("ATM short fee >= 10%", fee0 >= 10)])
    if lead == "shell":
        hit = fee[fee >= 2 * max(fee0, 1)].index
        cut = hit[0] if len(hit) else w.index[-1]
        names.append(("de-SPAC short, cover when fee doubles", slice(None, cut)))
    for nm, keep in names:
        if keep is False:
            continue
        sl = keep if isinstance(keep, slice) else slice(None)
        for k, x in (("raw", r), ("SPY-hedged", h)):
            y = x[sl].copy()
            if isinstance(keep, slice) and y.index[-1] != w.index[-1]:
                y.iloc[-1] -= COST
            P.setdefault(f"{nm} {k}", []).append(y)
out, n = {}, {}
for nm, L in P.items():
    tot = pd.concat(L, axis=1).sum(axis=1)
    cnt = pd.concat([x.notna() for x in L], axis=1).sum(axis=1)
    tot = tot.reindex(pd.bdate_range(tot.index.min(), tot.index.max())).fillna(0)
    out[nm] = tot / cnt.reindex(tot.index).fillna(0).mean()
    n[nm] = len(L)
print("events per sleeve", n, flush=True)
pd.DataFrame(out).to_csv("_short_r44.csv")
for k in ("raw", "SPY-hedged"):
    pd.concat(P[f"auditor-resignation short {k}"], axis=1, keys=range(len(P[f"auditor-resignation short {k}"]))).to_parquet(f"_aud_events_{k}.parquet")
for k in ("raw", "SPY-hedged"):   # per-event daily paths for the robustness check (sharpe3_round44b.py)
    pd.concat(P[f"ATM short fee >= 10% {k}"], axis=1, keys=range(len(P[f"ATM short fee >= 10% {k}"]))).to_parquet(f"_atm_events_{k}.parquet")
