"""Drawdown goal, round 3: robustness of round 1's equal-CAGR answer (buyback cap 12% per name + GLD 10% pro rata, scaled to the
main model's CAGR, borrowed part pays bills + spread). Single candidate, nothing refit: by year, deepest drawdowns, best 10 days
removed, borrow spread 1.5% vs 3%, and a fixed 1.10x instead of the solved scale.
Usage: python -W ignore engine/experiments/swing_wheel/goal_dd3.py > engine/reports/goal_dd3.txt"""
import contextlib, io
src = open('engine/experiments/swing_wheel/goal_dd.py').read()
with contextlib.redirect_stdout(io.StringIO()): exec(src[:src.index('for lbl, x in')])
x0 = .9 * c12 + .1 * gx


def lev(k, sp): return k * x0 - max(k - 1, 0) * sp / 252


def solve(sp):
    lo, hi = 1., 1.5
    for _ in range(40):
        k = (lo + hi) / 2; lo, hi = (k, hi) if stats(lev(k, sp))[0] < m0[0] else (lo, k)
    return hi


print(f"{'candidate':44s}| full CAGR Sharpe DD | IS CAGR DD | OOS CAGR DD | top-5 DD avg | goal")
row("main model", e1)
C = {}
for sp in (.015, .03):
    k = solve(sp); C[sp] = lev(k, sp); row(f"cap 12% + GLD 10% x{k:.3f}, spread {sp:.1%}", C[sp])
for sp in (.015, .03): row(f"cap 12% + GLD 10% x1.10 fixed, spread {sp:.1%}", lev(1.10, sp))
x = C[.015]
best = np.argsort(e1)[-10:]; keep = np.ones(len(e1), bool); keep[best] = False
f = lambda v: (np.prod(1 + v[keep] + bv[keep]) ** (252 / keep.sum()) - 1)
print(f"\nmain's 10 best days removed from both: main {f(e1):.1%}, candidate {f(x):.1%}")
print("deepest drawdowns, main -> candidate (same dates):")
cx = np.cumprod(1 + x + bv)
for p, t, r, d in dds(e1):
    print(f"  {ix[p + 1].date()} .. {ix[t].date()}: {d:6.1%} -> {cx[t] / cx[p] - 1:6.1%}")
print("candidate's own 5 deepest:", ", ".join(f"{ix[t].date()} {d:.1%}" for p, t, r, d in dds(x, 5)))
print("\nyear by year (CAGR main / candidate, max DD main / candidate):")
for y in sorted(set(ix.year)):
    m = ix.year == y; g = lambda v: (np.prod(1 + v[m] + bv[m]) ** (252 / m.sum()) - 1)
    md = lambda v: (np.cumprod(1 + v[m] + bv[m]) / np.maximum.accumulate(np.cumprod(1 + v[m] + bv[m])) - 1).min()
    print(f"  {y}: {g(e1):6.1%} {g(x):6.1%} | {md(e1):6.1%} {md(x):6.1%}")
