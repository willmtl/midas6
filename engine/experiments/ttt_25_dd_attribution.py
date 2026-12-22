"""Item 25, drawdown source attribution for the live stack (A+3D take 4x, wait; 1x all-in, 2020-03+), from the per-leg daily
returns of ttt_stack_legs.py (cached QQQ EOD chains; run that first). Legs: wheel (puts / assigned shares / calls), A
(held-shares put spread, incl. its assignment-to-next-open adj), D (3x weekly double calendar, incl. margin interest), H (2/8%
put spread, take 4x). Every drawdown of the stack deeper than 4% (peak -> trough -> recovery): exact additive contribution
of each leg to the peak-to-trough loss (sum of r_leg x equity_{t-1} / equity_peak), share of sessions each leg was inactive
(zero P&L), the wheel's loss on share-held vs put days, QQQ move, each leg's correlation with QQQ inside the window
(shared exposure), diversifiers (legs with a gain), and recovery time. Checked against swing_calls.md ('full DD -10.98 is
the wheel's').
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python -u -W ignore engine/experiments/ttt_25_dd_attribution.py
shortcut: leg P&L / wheel-alone equity applied to the stack's equity (stack_realism.comp), so legs are additive by
  construction; the L late-take leg is not in this variant; 1x, not the 1.25x account."""
import numpy as np, pandas as pd
from engine.experiments._chain_common import write

X = pd.read_parquet("/app/engine/.cache/studies/ttt_stack_legs.parquet")
X["A"] += X.adj; X["D"] += X.mgn
LEGS = ["wheel", "A", "D", "H"]
G = (1 + X.tot).cumprod(); q = X.S.pct_change().fillna(0)
dd = G / G.cummax() - 1

eps, i, n = [], 0, len(G)
while i < n:
    if dd.iloc[i] < 0:
        j = i
        while j < n and dd.iloc[j] < 0:
            j += 1
        pk = i - 1; w = dd.iloc[i:j]; tr = w.idxmin()
        if w.min() <= -0.04:
            eps.append((G.index[pk], tr, G.index[j] if j < n else None))
        i = j
    else:
        i += 1

tab = ["| peak | trough | DD % | sess to trough | sess to recover | QQQ % | wheel | A | D | H | wheel on held days | inactive % (A/D/H) | corr w/ QQQ (wheel/A/D/H) | diversifiers |",
       "|---" * 14 + "|"]
rows = []
for pk, tr, rc in eps:
    w = X.loc[pk:tr].iloc[1:]; base = G.shift(1).loc[w.index] / G[pk]
    c = {l: 100 * (w[l] * base).sum() for l in LEGS}
    ch = 100 * (w.wheel * base * w.held.shift(1).reindex(w.index).fillna(w.held)).sum()
    ina = "/".join(f"{100 * (w[l].abs() < 1e-12).mean():.0f}" for l in ("A", "D", "H"))
    cor = "/".join(f"{w[l].corr(q.loc[w.index]):.2f}" if w[l].std() > 0 else "-" for l in LEGS)
    div = ", ".join(l for l in LEGS if c[l] > 0) or "none"
    ns = len(w); nr = len(X.loc[tr:rc]) - 1 if rc is not None else None
    rows.append(dict(pk=pk, tr=tr, dd=100 * (G[tr] / G[pk] - 1), **c, ns=ns, nr=nr))
    tab.append(f"| {pk:%Y-%m-%d} | {tr:%Y-%m-%d} | {100 * (G[tr] / G[pk] - 1):.2f} | {ns} | {nr if nr is not None else 'open'} | "
               f"{100 * (X.S[tr] / X.S[pk] - 1):.1f} | {c['wheel']:.2f} | {c['A']:.2f} | {c['D']:.2f} | {c['H']:.2f} | {ch:.2f} | {ina} | {cor} | {div} |")
E = pd.DataFrame(rows)
tot = {l: E[l].sum() for l in LEGS}
txt = [f"{len(E)} drawdowns deeper than 4% (IS 2020-23: {(E.pk < '2024').sum()}, OOS 2024+: {(E.pk >= '2024').sum()}); stack 1x all-in "
       f"max DD {100 * dd.min():.2f}% on {dd.idxmin():%Y-%m-%d}.",
       "Summed over all episodes, peak-to-trough contribution (% of peak equity): " + ", ".join(f"{l} {v:+.2f}" for l, v in tot.items()) + ".",
       f"Episodes where the wheel is the largest loss: {sum(E[LEGS].idxmin(axis=1) == 'wheel')} of {len(E)}; where H is a diversifier: "
       f"{(E.H > 0).sum()}; where D adds to the loss: {(E.D < 0).sum()}; where A adds to the loss: {(E.A < 0).sum()}.",
       f"Recovery sessions: median {E.nr.dropna().median():.0f}, max {E.nr.dropna().max():.0f}; still open: {E.nr.isna().sum()}.",
       f"Leg share of the summed loss excluding the deepest episode: " + ", ".join(
           f"{l} {E.sort_values('dd').iloc[1:][l].sum():+.2f}" for l in LEGS) + "."]
body = "\n".join(tab) + "\n\n" + "\n".join(txt) + "\n"
write("ttt_25_dd_attribution", __doc__, body)
