"""Long earnings straddles on 57 high-event names (the chain_evt cache of underdog_superstar.py: ThetaData closing quotes
for the session before each report and the reaction session, DTE <= 30), bought only when the implied move is cheap vs
the name's own past reactions: the binary-event follow-up to long_straddle_search (149, 150).
Trade: ATM straddle (strike nearest the parity spot), nearest expiry after the reaction session, bought at the closing
ask before the report, sold at the closing bid of the reaction session. Implied move = straddle ask / spot; reaction =
|parity spot reaction / spot - 1|. Signals use the name's earlier reports only (at least 4):
  ratio    implied / mean past reaction < 0.8, < 0.6
  hits     share of past reports whose reaction beat their own implied move >= 0.6
  last     the previous report's reaction beat its implied move
Book: one week = equal premium in each trade of the week, cash in weeks without one; Sharpe = weekly mean / sd * sqrt(52).
Halves 2020..2022 | 2023+; pass = Sharpe >= 3 in both. Tails per trade. Shortcut: today's names (survivorship).
  cd backend && deck-stack exec backend -- env PYTHONPATH=/app python -m engine.experiments.earnings_straddle_cheap"""
import glob
import os
import numpy as np
import pandas as pd

def spot(g):   # parity spot from the nearest expiry
    x = g[g.expiration == g.expiration.min()].pivot_table(index="strike", columns="right", values="mid").dropna()
    if not {"C", "P"} <= set(x.columns) or x.empty:
        return np.nan
    k = (x.C - x.P).abs().idxmin()
    return k + x.C[k] - x.P[k]

ev = []
for fp in sorted(glob.glob("/app/engine/.cache/chain_evt/*/*.parquet")):
    d = pd.read_parquet(fp)
    d = d[(d.bid > 0) & (d.ask >= d.bid)].assign(mid=lambda x: (x.bid + x.ask) / 2)
    if d.date.nunique() < 2:
        continue
    d0, d1 = d.date.min(), d.date.max()
    g0, g1 = d[d.date == d0], d[d.date == d1]
    s0, s1 = spot(g0), spot(g1)
    g0 = g0[g0.expiration > d1]
    if g0.empty or np.isnan(s0) or np.isnan(s1):
        continue
    g0 = g0[g0.expiration == g0.expiration.min()]
    k = g0.strike.iloc[(g0.strike - s0).abs().argmin()]
    a = g0[g0.strike == k].set_index("right")
    b = g1[(g1.expiration == g0.expiration.iloc[0]) & (g1.strike == k)].set_index("right")
    if not {"C", "P"} <= set(a.index) or not {"C", "P"} <= set(b.index):
        continue
    cost = a.ask["C"] + a.ask["P"]
    ev.append((fp.split("/")[-2], d0, cost / s0, abs(s1 / s0 - 1), (b.bid["C"] + b.bid["P"]) / cost - 1))
E = pd.DataFrame(ev, columns=["tk", "d", "im", "move", "ret"]).sort_values(["tk", "d"])
g = E.groupby("tk")
E["n_past"] = g.cumcount()
E["mean_move"] = g.move.transform(lambda x: x.shift(1).expanding().mean())
E["beat"] = (E.move > E.im).astype(float)
E["hits"] = g.beat.transform(lambda x: x.shift(1).expanding().mean())
E["last_beat"] = g.beat.shift(1)
E = E[E.n_past >= 4]
r = E.im / E.mean_move
sig = {"all": E.ret.notna(), "implied/past < 0.8": r < 0.8, "implied/past < 0.6": r < 0.6, "hits >= 0.6": E.hits >= 0.6,
       "last beat": E.last_beat == 1, "implied/past < 0.8 + hits >= 0.6": (r < 0.8) & (E.hits >= 0.6)}
weeks = pd.date_range(E.d.min(), E.d.max(), freq="W-FRI")
out = [f"{len(E)} reports ({E.tk.nunique()} names) with >= 4 earlier ones, {E.d.min().date()}..{E.d.max().date()}; "
       f"move > implied in {E.beat.mean():.0%}, median implied {E.im.median():.3f} vs move {E.move.median():.3f}",
       f"{'signal':34s} {'sh1':>6s} {'n1':>4s} {'sh2':>6s} {'n2':>4s} {'sh':>6s} {'n':>4s} {'q10':>7s} {'q50':>7s} {'q90':>7s} {'mean':>7s} {'trim':>7s}"]
for sn, s in sig.items():
    t = E[s.fillna(False).astype(bool)]
    wk = t.groupby(t.d.dt.to_period("W-FRI").dt.end_time.dt.normalize()).ret.mean().reindex(weeks.normalize(), fill_value=0.0)
    row = f"{sn:34s}"
    for a, b in (("2020", "2022-12-31"), ("2023", "2026-12-31"), ("2020", "2026-12-31")):
        w = wk[a:b]
        row += f" {w.mean() / w.std() * np.sqrt(52) if w.std() > 0 else np.nan:6.2f} {len(t[(t.d >= a) & (t.d <= b)]):4d}"
    x = t.ret
    row += f" {x.quantile(.1):+7.3f} {x.median():+7.3f} {x.quantile(.9):+7.3f} {x.mean():+7.3f} {x[x < x.quantile(.95)].mean():+7.3f}"
    out.append(row)
print("\n".join(out))
p = "/app/engine/reports/earnings_straddle_cheap.md"
open(p + ".tmp", "w").write(__doc__ + "\n```\n" + "\n".join(out) + "\n```\n")
os.replace(p + ".tmp", p)
