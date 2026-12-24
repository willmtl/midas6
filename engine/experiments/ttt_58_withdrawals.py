"""Item 58, do scheduled withdrawals force position reductions during recoveries? Live stack (A+3D take 4x, wait; 1x
all-in, 2020-03+) daily returns and the wheel's share-held mask from ttt_stack_legs.py. Accounts of $100k / $250k / $1M;
withdrawals of 4% and 8% a year of the starting value, paid monthly, quarterly or yearly (first session of the period).
Net equity E_t = E_{t-1} (1 + r_t) - W_t. Recovery = from the trough of a gross-stack drawdown deeper than 4% until the
gross stack regains its peak (ttt_25 episodes). A withdrawal forces a reduction when:
  put day: whole 0.20-delta puts (K ~ 0.97 S, 100 K collateral each) floor(E / 100K) drop by >= 1 contract;
  share-held day: the wheel's cash is spent on the shares (need ~1x equity), so it is paid by selling shares (any W > 0 on a
  held day; whole 100-share lots: ceil(W / 100 S) lots, the rest of the lot's covered call bought back).
Compared: rate of forced reductions per withdrawal in recoveries vs outside; the contract count at each recovery end vs the
no-withdrawal account (same start); sessions to regain the net account's own prior peak vs the gross stack's.
Policy: a cash reserve of one year of withdrawals held outside the stack (T-bill 0) refilled only at a new net high: forced
reductions and CAGR drag. IS 2020-23 / OOS 2024+.
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python -u -W ignore engine/experiments/ttt_58_withdrawals.py
shortcut: contracts from equity / strike, not a whole-contract replay (40 does that); the 1x stack (the 1.25x account
  borrows on held days anyway); a lot sold for a withdrawal is not re-bought until the next put cycle (not modelled)."""
import numpy as np, pandas as pd
from engine.experiments._chain_common import write, metrics, IS, OOS

X = pd.read_parquet("/app/engine/.cache/studies/ttt_stack_legs.parquet")
r, S, held = X.tot, X.S, X.held.astype(bool); idx = X.index
G = (1 + r).cumprod(); dd = G / G.cummax().clip(lower=1.0) - 1          # peak includes the starting 1.0
rec = pd.Series(False, idx); i = 0
while i < len(G):                                                      # recovery windows: trough -> regain peak, DD > 4%
    if dd.iloc[i] < 0:
        j = i
        while j < len(G) and dd.iloc[j] < 0:
            j += 1
        w = dd.iloc[i:j]
        if w.min() <= -.04:
            rec[w.idxmin():idx[j - 1]] = True
        i = j
    else:
        i += 1
K = 0.97 * S


def sched(freq):
    p = idx.to_period(freq); return pd.Series(np.r_[False, p[1:] != p[:-1]], idx)


def run(A0, rate, freq, reserve=False):
    pay = sched(freq); W = A0 * rate / {"M": 12, "Q": 4, "Y": 1}[freq]
    E, res, rows, eq = A0, (A0 * rate if reserve else 0.0), [], []
    if reserve:
        E -= res
    pk = E + res
    for d in idx:
        E *= 1 + r[d]
        if pay[d]:
            if res >= W:
                res -= W; forced = False; lots = 0
            else:
                c0 = np.floor(E / (100 * K[d])); E -= W; c1 = np.floor(max(E, 0) / (100 * K[d]))
                forced = bool(held[d]) or c1 < c0; lots = int(np.ceil(W / (100 * S[d]))) if held[d] else int(c0 - c1)
            rows.append(dict(d=d, rec=bool(rec[d]), held=bool(held[d]), forced=forced, lots=lots))
        if reserve and E + res >= pk and res < A0 * rate:              # refill at a new net high
            top = min(A0 * rate - res, E); E -= top; res += top
        pk = max(pk, E + res); eq.append(E + res)
    return pd.DataFrame(rows).set_index("d"), pd.Series(eq, idx)


def regain(eq):
    """sessions from each recovery window's start (trough) until eq regains its own pre-drawdown peak (nan if never)."""
    out, starts = [], idx[rec & ~rec.shift(1, fill_value=False)]
    for t in starts:
        pk = eq[:t].max(); after = eq[t:]; hit = after[after >= pk]
        out.append(len(eq[t:hit.index[0]]) - 1 if len(hit) else np.nan)
    return np.array(out, float)


gross = regain(G)
txt = [f"recovery windows: {int((rec & ~rec.shift(1, fill_value=False)).sum())}, {100 * rec.mean():.1f}% of sessions; share-held on "
       f"{100 * held[rec].mean():.1f}% of recovery sessions vs {100 * held[~rec].mean():.1f}% outside; gross stack regains its peak in "
       f"median {np.nanmedian(gross):.0f} sessions (max {np.nanmax(gross):.0f})", ""]
tab = ["| account | rate | paid | withdrawals | forced in recovery % | forced outside % | of which share sales (rec / out) | lots sold max | "
       "contracts at recovery ends vs none (median) | regain sessions median / max (gross) | never regained | CAGR | Sharpe | Omega | MaxDD | IS / OOS Sharpe |",
       "|---" * 16 + "|"]
for A0 in (1e5, 2.5e5, 1e6):
    _, eq0 = run(A0, 0.0, "M")
    for rate in (.04, .08):
        for freq in ("M", "Q", "Y"):
            for reserve in (False, True):
                if reserve and freq != "M":
                    continue
                w, eq = run(A0, rate, freq, reserve)
                rr = eq.pct_change().fillna(0)                          # net of withdrawals: what the owner sees
                m, mi, mo = metrics(rr), metrics(rr[IS[0]:IS[1]]), metrics(rr[OOS[0]:OOS[1]])
                ends = idx[rec & ~rec.shift(-1, fill_value=False)]
                dc = np.median([np.floor(eq[t] / (100 * K[t])) - np.floor(eq0[t] / (100 * K[t])) for t in ends])
                rg = regain(eq)
                fr = 100 * w[w.rec].forced.mean() if w.rec.any() else np.nan; fo = 100 * w[~w.rec].forced.mean()
                sh = f"{(w.rec & w.held & w.forced).sum()} / {(~w.rec & w.held & w.forced).sum()}"
                tab.append(f"| ${A0 / 1e3:.0f}k | {100 * rate:.0f}% | {freq}{' +1y reserve' if reserve else ''} | {len(w)} | {fr:.0f} | {fo:.0f} | {sh} | "
                           f"{w.lots.max()} | {dc:+.0f} | {np.nanmedian(rg):.0f} / {np.nanmax(rg):.0f} ({np.nanmedian(gross):.0f} / {np.nanmax(gross):.0f}) | "
                           f"{int(np.isnan(rg).sum())} | {m['CAGR']:.2f} | {m['Sharpe']:.2f} | {m['Omega']:.2f} | {m['MaxDD']:.2f} | "
                           f"{mi['Sharpe']:.2f} / {mo['Sharpe']:.2f} |")
body = "\n".join(txt) + "\n" + "\n".join(tab) + "\n"
write("ttt_58_withdrawals", __doc__, body)
