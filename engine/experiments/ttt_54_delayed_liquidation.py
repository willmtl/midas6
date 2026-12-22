"""Item 54, does delayed liquidation (a trading halt) change which strategies survive a drawdown? Live stack legs from
ttt_stack_legs.py (wheel, A incl. assignment adj, D incl. margin interest, H; % of equity a day, 1x all-in, 2020-03+).
Per-leg kill switch: leg i's cumulative P&L (sum of its daily returns, % of equity) falls more than theta_i below its running
peak -> liquidation order at that close. theta_i = k x the leg's IS (2020-23) daily std x sqrt(63), k = 1.5 / 2 / 3.
Delay L = 0 / 1 / 2 / 3 / 5 sessions: the leg keeps its P&L through t+L; at t+L the order is re-checked and filled only if
the leg is still in breach (else cancelled: the leg survives). A liquidated leg sits out 63 sessions, then restarts with its
peak reset. 'Survival set' = (leg, stop date) pairs filled; compared with L = 0 (Jaccard), stops cancelled by the halt,
the leg's P&L inside the halt window (tails), stack metrics, IS 2020-23 / OOS 2024+.
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python -u -W ignore engine/experiments/ttt_54_delayed_liquidation.py
shortcut: a halt delays only the liquidation; the leg's own path (marks) keeps running as if quoted; a stopped leg's return
  is 0 (cash, no T-bill); legs are stopped independently (no portfolio-level stop)."""
import numpy as np, pandas as pd
from engine.experiments._chain_common import write, metrics, tails, IS, OOS

X = pd.read_parquet("/app/engine/.cache/studies/ttt_stack_legs.parquet")
X["A"] += X.adj; X["D"] += X.mgn
LEGS = ["wheel", "A", "D", "H"]; n = len(X); idx = X.index


def run(k, L):
    th = {l: k * X[l][IS[0]:IS[1]].std() * 63 ** .5 for l in LEGS}
    out = pd.DataFrame(0.0, idx, LEGS); fills, cancels, halt = [], [], []
    for l in LEGS:
        r = X[l].values; on, c, pk, i = True, 0.0, 0.0, 0
        while i < n:
            out.iloc[i, LEGS.index(l)] = r[i]; c += r[i]; pk = max(pk, c)
            if pk - c > th[l]:
                j = min(i + L, n - 1)
                for t in range(i + 1, j + 1):
                    out.iloc[t, LEGS.index(l)] = r[t]; c += r[t]; pk = max(pk, c)
                halt.append(100 * r[i + 1:j + 1].sum())
                if pk - c > th[l]:
                    fills.append((l, idx[i])); i = j + 64; c, pk = 0.0, 0.0
                    continue
                cancels.append((l, idx[i]))
                i = j + 1; continue
            i += 1
    return out, fills, cancels, halt, th


rows, txt = [], []
tab = ["| k | delay | stops filled | cancelled by halt | Jaccard vs L=0 | halt P&L q10 / q50 / q90 (% eq) | CAGR | Sharpe | Omega | MaxDD | "
       "IS Sharpe/Omega | OOS Sharpe/Omega | filled per leg (wheel/A/D/H) |", "|---" * 13 + "|"]
m0 = metrics(X.wheel + X.A + X.D + X.H)
for k in (1.5, 2, 3):
    base = None
    for L in (0, 1, 2, 3, 5):
        out, f, cn, h, th = run(k, L)
        s = set(f); base = s if L == 0 else base
        jac = len(s & base) / len(s | base) if s | base else 1.0
        r = out.sum(axis=1); m, mi, mo = metrics(r), metrics(r[IS[0]:IS[1]]), metrics(r[OOS[0]:OOS[1]])
        ht = tails(h) if len(h) >= 5 else {}
        hs = f"{ht['q10']:.2f} / {ht['q50']:.2f} / {ht['q90']:.2f}" if ht.get('q10') is not None else "-"
        per = "/".join(str(sum(1 for l, _ in f if l == g)) for g in LEGS)
        tab.append(f"| {k} | {L} | {len(f)} | {len(cn)} | {jac:.2f} | {hs} | {m['CAGR']:.2f} | {m['Sharpe']:.2f} | {m['Omega']:.2f} | "
                   f"{m['MaxDD']:.2f} | {mi['Sharpe']:.2f}/{mi['Omega']:.2f} | {mo['Sharpe']:.2f}/{mo['Omega']:.2f} | {per} |")
        if L in (0, 5):
            txt.append(f"k={k} L={L}: thresholds (% eq) " + ", ".join(f"{l} {100 * v:.2f}" for l, v in th.items()) + "; filled: "
                       + ", ".join(f"{l} {d:%Y-%m-%d}" for l, d in f) + ("; cancelled: " + ", ".join(f"{l} {d:%Y-%m-%d}" for l, d in cn) if cn else ""))
body = (f"No stops: CAGR {m0['CAGR']:.2f}, Sharpe {m0['Sharpe']:.2f}, Omega {m0['Omega']:.2f}, MaxDD {m0['MaxDD']:.2f}.\n\n"
        + "\n".join(tab) + "\n\n" + "\n".join(txt) + "\n")
write("ttt_54_delayed_liquidation", __doc__, body)
