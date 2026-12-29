#!/usr/bin/env python3
"""Tradable rules on law/stock votes. Usage: strategy_search.py events.csv prices_with_BIL.csv outdir
Entry: first close at least 30 min after the vote (next session if the time is unknown). Exit: N sessions later.
Each position is 1/max(10, open positions) of equity, so gross is never above 100% (the hedge ETF is on top). Idle cash earns BIL.
Costs: 10 bp per side on stocks, 2 bp on the hedge ETF, 1.5%/yr borrow on shorts. Sharpe is over cash."""
import sys, io, contextlib, itertools, re
from pathlib import Path
import numpy as np, pandas as pd
with contextlib.redirect_stdout(io.StringIO()): exec(open(Path(__file__).with_name("big_study.py")).read())
import law_stock_map as LM
topic, cur = {}, ""
for l in LM.M.strip().splitlines():
    if l.startswith("#"): cur = l.strip("# -").split(",")[0]
    else: topic[l.split("|")[4], l.split("|")[0]] = cur
D["topic"] = [topic[l, b] for l, b in zip(D.law, D.bill)]
late = (D.vote.dt.hour * 60 + D.vote.dt.minute).between(930, 959) & (D.vote.dt.normalize() == pd.to_datetime(D.day))
D["e"] = D.p + (late | (D.timed == 0)).astype(int)
E0 = D[D.implied != 0].copy(); E0["sz"] = E0.z * E0.implied
tick = sorted(E0.stock.unique()); col = {t: i for i, t in enumerate(tick)}; RM = np.nan_to_num(R[tick].values)
etf = sorted(set(E0.sector[E0.sector != ""]) | {"SPY"}); ecol = {t: i for i, t in enumerate(etf)}; EM = np.nan_to_num(R[etf].values)
cash = np.nan_to_num(R.BIL.values); spy = np.nan_to_num(R.SPY.values)
s0, SPLIT = idx.searchsorted(pd.Timestamp("2013-01-02")), idx.searchsorted(pd.Timestamp("2021-01-04"))
KIND = {"any floor vote": ~E0.kind.isin(["committee","law"]), "House passage": E0.kind.eq("passage") & E0.chamber.eq("House") & E0.ok.eq(1), "Senate passage": E0.kind.eq("passage") & E0.chamber.eq("Senate") & E0.ok.eq(1),
        "final agreement": E0.kind.eq("concur") & E0.ok.eq(1), "Senate cloture passed": E0.kind.eq("cloture") & E0.ok.eq(1), "failed or vetoed": E0.ok.eq(0), "committee approval": E0.kind.eq("committee"), "signed into law": E0.kind.eq("law"),
        "amendment vote": E0.kind.eq("amendment"), "confirmation": E0.kind.eq("nomination")}
COND = {"no filter": E0.sz.notna(), "stock moved the implied way": E0.sz > 0.5, "moved against": E0.sz < -0.5, "big move (>1.5 sd)": E0.z.abs() > 1.5}
HOLD = [3, 5, 10, 20, 40]; LEG = ["long and short", "long only", "sector hedged"]; DIR = {"follow": 1, "fade": -1}
def run(S, dirn, hold, leg, idle="BIL", cost=.001, detail=False):
    """S rows -> daily net returns"""
    w = np.zeros((T + 1, len(tick))); h = np.zeros((T + 1, len(etf))); seen = {}; tr = []
    for t, sec, e, d in zip(S.stock.values, S.sector.values, S.e.values, S.implied.values * dirn):
        if e >= T - 1 or (leg == "long only" and d < 0) or seen.get((t, d), -1) >= e: continue      # already in this trade
        seen[t, d] = e + hold; a, b = e + 1, min(e + hold + 1, T); w[a:b, col[t]] += d
        if leg == "sector hedged": h[a:b, ecol[sec or "SPY"]] -= d
        tr.append((t, e, d))
    n = np.maximum(np.abs(w).sum(1), 10)[:, None]; w, h = w / n, h / n
    g = np.abs(w).sum(1)[:T]; net = (w[:T] * RM).sum(1) + (h[:T] * EM).sum(1); inv = w[:T].sum(1) + h[:T].sum(1)
    c = cost * np.abs(np.diff(w, axis=0)).sum(1) + .0002 * np.abs(np.diff(h, axis=0)).sum(1); bor = .015 / 252 * (np.clip(-w[:T], 0, None).sum(1) + np.clip(-h[:T], 0, None).sum(1))
    base = cash if idle == "BIL" else spy
    r = net + (1 - (g if idle == "SPY" else inv.clip(0, 1))) * base - c - bor
    return (r, g, tr, w[:T]) if detail else (r, g, len(tr))
def stat(r, a, b):
    x = r[a:b]; ex = x - cash[a:b]; eq = np.cumprod(1 + x); y = len(x) / 252
    return dict(cagr=100 * (eq[-1] ** (1 / y) - 1), sharpe=ex.mean() / ex.std() * 252**.5 if ex.std() > 0 else 0, dd=100 * (eq / np.maximum.accumulate(eq) - 1).min(), vol=100 * x.std() * 252**.5)
if __name__ == "__main__":
    pd.set_option("display.width", 260, "display.max_columns", 40, "display.max_rows", 200, "display.max_colwidth", 60)
    V = []; RR = {}
    TOP = {"all topics": np.ones(len(E0), bool), **{t: (E0.topic == t).values for t in dict.fromkeys(topic.values())}}
    grid = [("all topics", *x) for x in itertools.product(KIND, COND, DIR, HOLD, LEG)] + [(t, k, "no filter", d, h, l) for t in list(TOP)[1:] for k in ["any floor vote"] for d in DIR for h in [5, 20, 40] for l in LEG]
    for tp, k, c, d, h, l in grid:
        S = E0[TOP[tp] & KIND[k].values & COND[c].values].sort_values("e")
        r, g, n = run(S, DIR[d], h, l); ntr = int((S.e < SPLIT).sum()); a, b = stat(r, s0, SPLIT), stat(r, SPLIT, T)
        key = (tp, k, c, d, h, l); RR[key] = r
        V.append(dict(topic=tp, votes=k, filter=c, dir=d, hold=h, legs=l, n_train=ntr, n_test=len(S) - ntr, tr_sharpe=a["sharpe"], tr_cagr=a["cagr"], te_sharpe=b["sharpe"], te_cagr=b["cagr"], te_dd=b["dd"], invested=100 * g[s0:].mean()))
    V = pd.DataFrame(V).round(2); V.to_csv(OUT + "/strategy_variants.csv", index=False)
    q = V[(V.n_train >= 60) & (V.n_test >= 60)]
    print("variants", len(V), "| eligible", len(q), "| rank corr train vs test Sharpe", round(q.tr_sharpe.corr(q.te_sharpe, method="spearman"), 2), "| share test Sharpe>0 of top 50 train", (q.nlargest(50, "tr_sharpe").te_sharpe > 0).mean(), "| all", round((q.te_sharpe > 0).mean(), 2))
    print("SPY train", stat(spy, s0, SPLIT), "test", stat(spy, SPLIT, T)); print("cash test", stat(cash, SPLIT, T)["cagr"])
    print("TOP 15 on 2013-2020\n", q.nlargest(15, "tr_sharpe").to_string(index=False)); print("best on test (hindsight only)\n", q.nlargest(8, "te_sharpe").to_string(index=False))
    # walk-forward: each January take the 5 best past Sharpes, equal weight, trade one year
    keys = [k for k in RR if ((V.topic == k[0]) & (V.votes == k[1]) & (V["filter"] == k[2]) & (V.dir == k[3]) & (V.hold == k[4]) & (V.legs == k[5]) & (V.n_train >= 60)).any()]
    M_ = np.array([RR[k] for k in keys]); wf = np.full(T, np.nan); yr = idx.year.values
    for y in range(2018, 2027):
        past = (yr < y) & (np.arange(T) >= s0); ex = M_[:, past] - cash[past]; sh = ex.mean(1) / ex.std(1); top = np.argsort(-sh)[:5]; m = yr == y; wf[m] = M_[top][:, m].mean(0)
        print(y, "picked", keys[top[0]], "| year return", round(100 * (np.prod(1 + wf[m]) - 1), 1), "SPY", round(100 * (np.prod(1 + spy[m]) - 1), 1))
    a = idx.searchsorted(pd.Timestamp("2018-01-02")); print("WALK-FORWARD 2018-26", stat(wf, a, T), "SPY", stat(spy, a, T))
