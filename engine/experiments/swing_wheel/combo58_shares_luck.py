"""Is pullback10's edge over next open in the 58.1% mix luck (a few big trades) or broad (user 2026-12-25: "is it just luck or is
it many trades")? Shares leg at 2% per trade, rest of the mix fixed (combo58_shares_entry.py). Checks: drop each side's best / worst
trades, per-year mix CAGR, per-trade quantiles, and a bootstrap of trades (each side resampled with replacement, 2000 draws).
Usage: python -m engine.experiments.swing_wheel.combo58_shares_luck > engine/reports/combo58_shares_luck.txt"""
import numpy as np
import pandas as pd
src = open('engine/experiments/swing_wheel/combo58_shares_entry.py').read()
exec(src[:src.index("mix = lambda")])

mix = lambda P: S.G + .2 * P + .1 * S.bb + .4 * S.nb - .7 * .005 / 252
V = {'pullback10': pd.concat([T[T.entry == 'pullback10'], T3]), 'next open': T[T.entry == 'k0']}


def mat(TT):                                                       # one row per trade: its daily P contribution
    TT = TT.query("d_in >= '2020-01-01'").reset_index(drop=True); M = np.zeros((len(TT), len(ix)))
    for i, r in enumerate(TT.itertuples()):
        p = np.r_[1., np.array(r.path.split(), float)]; d = sess[sess >= r.d_in][:len(p)]
        M[i] = (.1 * pd.Series(p[:len(d)], d).diff().fillna(0)).reindex(ix).fillna(0).values
    return TT, M


R = {k: mat(TT) for k, TT in V.items()}
for k, (TT, M) in R.items():
    r = TT.r
    print(f"{k}: {len(r)} trades, per-trade % p10 {r.quantile(.1):+.1%} p25 {r.quantile(.25):+.1%} median {r.median():+.1%} "
          f"p75 {r.quantile(.75):+.1%} p90 {r.quantile(.9):+.1%} win {(r > 0).mean():.0%} | median IS {r[TT.d_in < '2024'].median():+.1%} "
          f"OOS {r[TT.d_in >= '2024'].median():+.1%}")

print("\ndrop trades (by trade return), mix full CAGR / Sharpe | IS | OOS:")
for lbl, f in (('all', lambda r: r.index), ('drop best 5', lambda r: r.drop(r.nlargest(5).index).index),
               ('drop best 10', lambda r: r.drop(r.nlargest(10).index).index), ('drop best 20', lambda r: r.drop(r.nlargest(20).index).index),
               ('drop best 10%', lambda r: r.drop(r.nlargest(len(r) // 10).index).index),
               ('drop worst 10', lambda r: r.drop(r.nsmallest(10).index).index)):
    out = []
    for k, (TT, M) in R.items():
        e = mix(pd.Series(M[f(TT.r)].sum(0), ix)); x = e + bill
        out.append(f"{k} {cagr(x):6.1%} {sh(e):4.2f} | {cagr(x[IS]):6.1%} {sh(e[IS]):4.2f} | {cagr(x[~IS]):6.1%} {sh(e[~IS]):4.2f}")
    print(f"  {lbl:14s} " + "   ||   ".join(out))

print("\nmix CAGR by year (pullback10 / next open / difference):")
E = {k: mix(pd.Series(M.sum(0), ix)) + bill for k, (TT, M) in R.items()}
for y in sorted(set(ix.year)):
    a, b = (cagr(E[k][ix.year == y]) for k in E)
    print(f"  {y}: {a:6.1%} / {b:6.1%} / {a - b:+6.1%}")

rng = np.random.default_rng(0)
B = {k: [] for k in R}
for _ in range(2000):
    for k, (TT, M) in R.items():
        e = mix(pd.Series(M[rng.integers(0, len(M), len(M))].sum(0), ix)); x = e + bill
        B[k].append((cagr(x), sh(e), cagr(x[~IS]), sh(e[~IS])))
A, Bn = np.array(B['pullback10']), np.array(B['next open'])
print("\nbootstrap of trades, 2000 draws: share of draws pullback10 > next open (independent draws)")
for i, n in enumerate(('full CAGR', 'full Sharpe', 'OOS CAGR', 'OOS Sharpe')):
    print(f"  {n:11s} {(A[:, i] > Bn[:, i]).mean():.0%}   pullback10 p5..p95 {np.quantile(A[:, i], .05):.3f}..{np.quantile(A[:, i], .95):.3f}"
          f"   next open {np.quantile(Bn[:, i], .05):.3f}..{np.quantile(Bn[:, i], .95):.3f}")
