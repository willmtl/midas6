"""Item 56, clustered vs staggered expirations at about the same initial option risk (QQQ, 16:15 EOD chains 2020-2026).
Cash-secured short 0.20-delta puts sized on equity (fractional shares, delta x notional the same at every entry), sold at the
bid (spread <= 10% of mid + 0.05), $0.65 a contract, held to expiry and settled at intrinsic (assignment = cash), re-sold the
next session. Tenor k weeks (expiry closest to 7k DTE, within 7k-3..7k+5):
  clustered-k: the whole book in one put, every k weeks; staggered-k: k sub-books of 1/k each, sub-book j's first put has
  tenor j+1 weeks, then k weeks, so about 1/k of the book expires each week. k = 1 is the weekly wheel put (both the same).
Clustered-k vs staggered-k isolates the staggering from the tenor. Daily marks at the 16:15 mid (last mark if unquoted).
Cash demand = assignment notional (n x K on puts expiring ITM) per expiry date, % of book equity. Weekly book returns:
tails, mean without the top 5 weeks, IS 2020-23 / OOS 2024+; paired weekly difference staggered - clustered, week-clustered t.
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python -u -W ignore engine/experiments/ttt_56_expiry_concentration.py
shortcut: no wheel calls (assignment is cash-settled at intrinsic, as a put-only book); cash earns 0; no early exercise."""
import numpy as np, pandas as pd
from engine.experiments._chain_common import chain, spot, split_row, judge, write, fmt, metrics, FEE, IS, OOS

C = chain("QQQ"); B = spot("QQQ"); days = B.index[(B.index >= C.date.min()) & (B.index <= C.date.max())]
liq = C.ok & ((C.ask - C.bid) <= .10 * C.mid + .05) & C.delta.notna() & (C.right == "P")
P = C[liq & (C.delta.abs() - .2).abs().lt(.1)].copy()
MID = C[C.ok & (C.right == "P")].set_index(["date", "expiration", "strike"]).mid.to_dict()


PD = {d: g for d, g in P.groupby("date")}


def pick(d, wk, avoid=()):
    """0.20-delta put in the expiry closest to 7 wk DTE (7wk-3..7wk+5), or None."""
    if d not in PD:
        return None
    g = PD[d]; g = g[g.dte.between(7 * wk - 3, 7 * wk + 5) & ~g.expiration.isin(list(avoid))]
    if not len(g):
        return None
    g = g[(g.dte - 7 * wk).abs() == (g.dte - 7 * wk).abs().min()]
    return g.loc[(g.delta.abs() - .2).abs().idxmin()]


def book(k, stag):
    """daily equity, demand per date (assignment notional, $), 1.0 start."""
    nb = k if stag else 1
    cash = np.full(nb, 1.0 / nb); pos = [None] * nb; first = [True] * nb; mark = [0.0] * nb
    eq, dem = pd.Series(np.nan, days), pd.Series(0.0, days)
    for d in days:
        S = B.close[d]
        for j in range(nb):
            p = pos[j]
            if p is not None and d >= p["x"]:
                itm = max(p["K"] - S, 0) * p["n"]; cash[j] -= itm
                dem[d] += p["K"] * p["n"] if S < p["K"] else 0.0
                pos[j] = None; mark[j] = 0.0
            elif p is not None:
                m = MID.get((d, p["x"], p["K"])); mark[j] = m * p["n"] if m is not None else mark[j]
            if pos[j] is None:
                wk = (j + 1) if (stag and first[j]) else k
                c = pick(d, wk, {q["x"] for q in pos if q is not None})
                if c is not None and c.expiration <= days[-1]:
                    n = cash[j] / c.strike; cash[j] += n * c.bid - FEE * n / 100
                    pos[j] = dict(x=c.expiration, K=c.strike, n=n); mark[j] = c.mid * n; first[j] = False
        eq[d] = cash.sum() - sum(mark)
    return eq.ffill(), dem


rows, txt, W = [], [], {}
tab = ["| book | CAGR | Sharpe | Omega | MaxDD | weekly q10 | q50 | q90 | mean | mean ex top 5 wk | IS Sharpe/Omega | OOS Sharpe/Omega | "
       "assign dates/yr | demand q90 | demand max | worst week |", "|---" * 16 + "|"]
for k in (1, 2, 3, 4):
    for stag in ((False,) if k == 1 else (False, True)):
        nm = f"{'staggered' if stag else 'clustered'}-{k}w"
        eq, dem = book(k, stag)
        r = eq.pct_change().dropna(); w = eq.resample("W-FRI").last().pct_change().dropna(); W[nm] = w
        m, mi, mo = metrics(r), metrics(r[IS[0]:IS[1]]), metrics(r[OOS[0]:OOS[1]])
        dp = (dem / eq.shift(1)).loc[lambda s: s > 0]
        yrs = (days[-1] - days[0]).days / 365.25
        tab.append(f"| {nm} | {m['CAGR']:.2f} | {m['Sharpe']:.2f} | {m['Omega']:.2f} | {m['MaxDD']:.2f} | {100 * w.quantile(.1):.2f} | "
                   f"{100 * w.median():.2f} | {100 * w.quantile(.9):.2f} | {100 * w.mean():.3f} | {100 * w.sort_values().iloc[:-5].mean():.3f} | "
                   f"{mi['Sharpe']:.2f}/{mi['Omega']:.2f} | {mo['Sharpe']:.2f}/{mo['Omega']:.2f} | {len(dp) / yrs:.1f} | "
                   f"{100 * dp.quantile(.9):.1f}% | {100 * dp.max():.1f}% | {100 * w.min():.2f} |")
for k in (2, 3, 4):
    a, b = W[f"staggered-{k}w"], W[f"clustered-{k}w"]
    x = (a - b).dropna()
    rows.append(split_row(f"staggered-{k}w - clustered-{k}w weekly return", x, cluster=None))
    rows.append(split_row(f"staggered-{k}w - clustered-{k}w weekly |return| (smoother?)", (a.abs() - b.abs()).dropna(), cluster=None))
    bad = b <= b.quantile(.05)
    txt.append(f"k={k}: in the clustered book's worst 5% weeks ({bad.sum()}), clustered mean {100 * b[bad].mean():.2f}%, staggered "
               f"{100 * a[bad].mean():.2f}%; weekly return corr {a.corr(b):.2f}")
R = judge(rows)
body = "\n".join(tab) + "\n\n" + "\n".join(txt) + "\n\n## Paired tests (weekly, IS / OOS; BH across the item)\n\n" + fmt(R) + "\n"
pas = R[R["pass"]]
body += "\n**Verdict:** " + ("passes: " + "; ".join(pas.test) if len(pas) else "no test passes (same sign, |t|>2 both halves, q<0.10)") + ".\n"
write("ttt_56_expiry_concentration", __doc__, body)
