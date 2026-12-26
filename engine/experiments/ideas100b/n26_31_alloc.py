"""New ideas 26-31 (engine/reports/new_ideas_2026-12-26.md), 2026-12-26: allocation, sizing and cash inside the main strategy
(mix_sweep, unlevered: overlays take weight x activity, the stack holds the rest; harness mixh.py).
26 Exponentiated-gradient online weights. Experts: the stack, and each overlay with its idle capital in the stack
   (x_k = O_k + (1 - A_k) G), so any simplex mix is the mix_sweep book with use <= 1. p_j <- p_j exp(eta x_j / (1 + p.x)),
   walk-forward from uniform, eta picked on IS. 2 bp per unit change of the stack's share.
27 James-Stein-style shrinkage of the main weights w0 toward equal weights (same IS max use): lambda from the leave-one-IS-year-out
   (jackknife) variance of refitted weights, plus a lambda grid.
28 Maximum diversification (Choueifaty): max (q . sigma) / sqrt(q' S q) over the stack and the overlay streams on IS, overlay
   weights scaled to IS max use 1 (idle capital to the stack), and unscaled (q itself).
29 Max CAGR subject to IS 5% (and 1%) daily CVaR no worse than the stack alone's.
30 Quarterly profit ratchet: once the stack's quarter-to-date return >= X (known at the close), 50% of the stack goes to bills
   (or QQQ shares) until quarter end. X in 5/10/15%, picked on IS. 20 bp per unit change (2 bp check).
31 Correlation throttle: an overlay's O and A columns x 0.5 when its 60-day correlation to the stack (to yesterday) > 0.6 (0.4
   check). Main weights and refit; down-week tails (weekly compounded) vs the main strategy."""
exec(open('engine/experiments/ideas100b/mixh.py').read())
import puts as P
qq = P.px('QQQ').pct_change().reindex(ix).fillna(0)
w0 = main(); e0 = pd.Series(ev(w0), ix)
K = len(O.columns); bl = bill.reindex(ix).fillna(0).to_numpy()
Gn = G0.to_numpy(); On, An = O0.to_numpy(), A0.to_numpy()


def weekly_tails(lbl, e):
    x = (1 + e + bill.reindex(ix).fillna(0)).groupby(ix.to_period('W')).prod() - 1
    out = []
    for nm, m in (('full', slice(None)), ('IS', x.index.year < 2024), ('OOS', x.index.year >= 2024)):
        y = x[m]; out.append(f"{nm} p5 {y.quantile(.05):+.2%} p1 {y.quantile(.01):+.2%} worst {y.min():+.2%} weeks<-3% {(y < -.03).sum()}")
    print(f"    down weeks {lbl}: " + " | ".join(out))


weekly_tails("MAIN", e0)

print("\n=== 26: exponentiated-gradient online weights ===")
X = np.column_stack([Gn] + [On[:, k] + (1 - An[:, k]) * Gn for k in range(K)])     # expert excess streams


def eg(eta, p0=None, start=0):
    p = np.full(K + 1, 1 / (K + 1)) if p0 is None else p0.copy(); P_ = np.zeros((len(ix), K + 1))
    for t in range(len(ix)):
        if t >= start:
            P_[t] = p; g = X[t] / (1 + p @ X[t] + bl[t]); p = p * np.exp(eta * g); p /= p.sum()
        else:
            P_[t] = p
    w = P_[:, 1:]; s = np.clip(1 - (An * w).sum(1), 0, 1)
    e = (On * w).sum(1) + s * Gn - np.abs(np.diff(s, prepend=s[0])) * 2e-4
    return pd.Series(e, ix), w
res = {}
for eta in (0, .5, 1, 2, 5, 10, 20, 50):
    e, w = eg(eta); res[eta] = (e, w)
    print(f"  eta {eta:4}: IS CAGR {np.expm1(ocg(e[IS].to_numpy()) / IS.sum() * 252):6.1%} Sharpe {osh(e[IS]) * 252 ** .5:4.2f} | "
          f"final weights " + ", ".join(f"{c} {v:.0%}" for c, v in zip(O.columns, w[-1]) if v > .02))
best = max((k for k in res if k > 0), key=lambda k: osh(res[k][0][IS]))
print(f"  eta picked on IS Sharpe: {best}")
row(f"EG eta {best} (walk-forward from uniform)", res[best][0]); row("EG eta 0 (uniform, static)", res[0][0])
weekly_tails(f"EG eta {best}", res[best][0])
# from the main weights at the start of OOS: map w0 to the expert simplex (p_k = w0_k / sum, overlays only) is not
# possible (sum w0 > 1 because activity < 1), so the OOS version starts from the IS end state of the walk-forward.

print("\n=== 27: shrink the main weights toward equal weights ===")
IS0 = IS.copy(); wj = []
for y in sorted(set(ix.year[IS0])):
    IS = IS0 & (ix.year != y)
    w, nt = fitw([w0]); wj.append(w); print(f"  refit without IS year {y}{nt}: " + ", ".join(f"{c} {v:.0%}" for c, v in zip(O.columns, w) if v > .005))
IS = IS0
wj = np.array(wj); n = len(wj); var = (n - 1) / n * ((wj - wj.mean(0)) ** 2).sum()
weq = np.ones(K); weq /= (An[IS] @ weq).max()
lam_js = float(np.clip(var / ((w0 - weq) ** 2).sum(), 0, 1))
print(f"  jackknife weight variance {var:.3f}, distance to equal {((w0 - weq) ** 2).sum():.3f} -> lambda {lam_js:.2f}; equal weight each {weq[0]:.0%}")
for lam in sorted({0, .1, .25, .5, 1, round(lam_js, 2)}):
    w = (1 - lam) * w0 + lam * weq; w = w / max(1, (An[IS] @ w).max())
    row(f"  shrink lambda {lam:.2f}" + (" (jackknife)" if lam == round(lam_js, 2) else ""), pd.Series(ev(w), ix))

print("\n=== 28: maximum diversification ===")
Y = np.column_stack([Gn, On])[IS]; sd = Y.std(0); S_ = np.cov(Y.T)
# no scipy in the container: max diversification = long-only min variance on the correlation matrix (z), q = z / sd normalised
C_ = S_ / np.outer(sd, sd); z = np.full(K + 1, 1 / (K + 1))
for _ in range(20000):
    z = z * np.exp(-.5 * (C_ @ z)); z /= z.sum()
q = z / sd; q /= q.sum(); dr = (q @ sd) / np.sqrt(q @ S_ @ q)
print(f"  MD weights (div ratio {dr:.2f}): stack {q[0]:.0%}, " + ", ".join(f"{c} {v:.0%}" for c, v in zip(O.columns, q[1:]) if v > .005))
wq = q[1:] / (An[IS] @ q[1:]).max()
row("  MD overlays scaled to IS max use 1, idle -> stack", pd.Series(ev(wq), ix))
e = pd.Series(On @ q[1:] + q[0] * Gn, ix); row("  MD weights as is (idle -> bills)", e)
w, nt = fitw([wq]); row("  refit from MD start" + nt, pd.Series(ev(w), ix))

print("\n=== 29: max CAGR s.t. IS daily CVaR no worse than the stack alone ===")
cv = lambda e, a: e[e <= np.quantile(e, a)].mean()
for a in (.05, .01):
    c0 = cv(Gn[IS], a); ob = lambda e, a=a, c0=c0: ocg(e) if cv(e, a) >= c0 else -1e9
    w = best_of(ob, [best_of(osh), w0]); e = pd.Series(ev(w), ix)
    print(f"  {a:.0%} CVaR: stack alone {c0:.2%}, main {cv(e0.to_numpy()[IS], a):.2%}, this mix {cv(e.to_numpy()[IS], a):.2%}")
    row(f"  max CAGR s.t. {a:.0%} CVaR >= stack", e)
    print("    overlays: " + ", ".join(f"{c} {v:.0%}" for c, v in zip(O.columns, w) if v > .005))
    weekly_tails(f"{a:.0%} CVaR mix", e)

print("\n=== 30: quarterly profit ratchet ===")
qtr = ix.to_period('Q'); cum = (1 + G0 + bill.reindex(ix).fillna(0)).groupby(qtr).cumprod() - 1
for alt, an in ((None, 'bills'), (qq - bill.reindex(ix).fillna(0), 'QQQ shares')):
    for x_ in (.05, .10, .15):
        hit = (cum >= x_).astype(int).groupby(qtr).cummax()                       # reached by the close of t
        on = hit.groupby(qtr).shift(1).fillna(0)                                  # from t+1, same quarter only
        gate(f"30 QTD stack >= {x_:.0%} -> 50% of stack to {an} until quarter end", 1 - .5 * on, alt=alt, refit=(an == 'bills'))

print("\n=== 31: correlation throttle ===")
for th in (.6, .4):
    O, A = O0.copy(), A0.copy(); fr = []
    for c in O.columns:
        rc = O0[c].rolling(60, min_periods=40).corr(G0).shift(1)
        m = (rc > th).astype(float); fr.append(f"{c} {m[ix >= '2020-04'].mean():.0%}")
        O[c] = O0[c] * (1 - .5 * m); A[c] = A0[c] * (1 - .5 * m)
    Ov, Av = O.to_numpy(), A.to_numpy(); setG(G0)
    print(f"  threshold {th}: days throttled: " + ", ".join(fr))
    e = pd.Series(ev(w0), ix); row(f"  throttle > {th}, main weights", e); weekly_tails(f"throttle {th} main w", e)
    w, nt = fitw([w0]); e = pd.Series(ev(w), ix); row(f"  throttle > {th}, refit" + nt, e); weekly_tails(f"throttle {th} refit", e)
O, A = O0.copy(), A0.copy(); Ov, Av = O.to_numpy(), A.to_numpy()
