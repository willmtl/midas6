"""Three follow-ups on the adopted idle-capital-to-stack mix (mix_sweep.py, IS Sharpe >= 3.1 row; user 2026-12-25 "do it"):
  1. stack's idle half: when QQQ 5d vol > 35% the stack holds half its slice in bills; that free half goes to extra overlay
     weights w2 (each scaled down so they never use more than the free half that day). Reference: guard off (stack at full size).
  2. noise band funded only on days its filter allows trading (activity = filter on, known before the open) instead of every day.
  4. (user 2026-12-25: "qqq weight depending on volatility, when qqq is a 10% volatility its almost worthless to do put sell")
     stack return by VXN (QQQ implied vol, FRED close of the day before); below a VXN level picked on IS the stack's slice goes to
     QQQ shares or to bills (2 bp per switch).
  3. bootstrap: paired stationary block bootstrap (mean block 20 days) of full-period returns, and refits of the weights on
     block-resampled IS days, each refit's weights read on the real OOS.
Objective everywhere: max IS CAGR with IS Sharpe >= 3.1 (below it the fit climbs Sharpe first). No leverage: IS max overlay use <= 1.
Usage: python -m engine.experiments.swing_wheel.mix_sweep2 > engine/reports/mix_sweep2.txt"""
src = open('engine/experiments/swing_wheel/mix_sweep.py').read()
exec(src[:src.index('print(f"overlay activity')])
W0 = np.array([.72, .22, 0, .04, 0, 0, .18, .20, .44])               # adopted 2026-12-25, order of O.columns
n = len(W0); Z = np.zeros(n)
import contextlib, io
with contextlib.redirect_stdout(io.StringIO()):                     # the module prints its own tables
    from engine.experiments.bull_call.bull_call_swing2 import base, vol5, sess as sess2
g = pd.Series(np.where((vol5 > .35).shift(1).fillna(False), .5, 1.), sess2)   # as combo_longonly3.py
gv = g.reindex(ix).fillna(1.).to_numpy()
Gfull = (base.reindex(ix) - bill).fillna(0).to_numpy()
A2 = A.copy(); A2['noise long'] = (~(z.reindex(ix) > z[:'2023'].quantile(.8))).astype(float)
A1v, A2v = Av, A2.to_numpy()
bv = bill.to_numpy()


def ev3(v, cost=2e-4, m=slice(None), G_=None):
    w, w2 = v[:n], v[n:]
    s = np.clip(1 - Av @ w, 0, 1); e = Ov @ w + s * (Gv if G_ is None else G_) - np.abs(np.diff(s, prepend=s[0])) * cost
    if w2.any():                                                    # idea 1: extra overlays inside the stack's idle half
        u = Av @ w2; F = s * (1 - gv)
        e = e + np.where(u > 0, np.minimum(1, F / np.where(u > 0, u, 1)), 0) * (Ov @ w2)
    return e[m]


def obj(e, t=3.1):
    b = bv[IS]; s = e.mean() / e.std() * 252 ** .5
    return np.log1p(e + b).sum() if s >= t else s - 1e3


def fit3(v, free):
    best = obj(ev3(v, m=IS))
    while True:
        moved = False
        for i in free:
            for d in (.02, -.02):
                u = v.copy(); u[i] = min(max(u[i] + d, 0), 1)
                if u[i] == v[i] or (Av[IS] @ u[:n]).max() > 1: continue
                f = obj(ev3(u, m=IS))
                if f > best + 1e-9: v, best, moved = u, f, True
        if not moved: return v


def show(lbl, v):
    row(lbl, pd.Series(ev3(v), ix))
    s = np.clip(1 - Av @ v[:n], 0, 1)
    print("    overlays: " + ", ".join(f"{c} {x:.0%}" for c, x in zip(O.columns, v[:n]) if x > .005)
          + ("; in the idle half: " + ", ".join(f"{c} {x:.0%}" for c, x in zip(O.columns, v[n:]) if x > .005) if v[n:].any() else "")
          + f" | stack weight mean {s.mean():.0%}; high-vol days {(gv < 1).mean():.0%}")
    row("    same, 5 bp per stack change", pd.Series(ev3(v, 5e-4), ix))


print(f"high-vol days (stack at half): {(gv < 1).mean():.0%} of all, IS {(gv[IS] < 1).mean():.0%}; noise band filter on {A2['noise long'].mean():.0%} of days")
print(f"\nrow                                full CAGR / Sharpe / DD | IS | OOS | ex-2020 | ex best 10 days of the mix | CAGR by year {sorted(set(ix.year))}")
row("stack alone", S.G)
row("58.1% mix (live, levered)", S.G + .2 * S.P + .1 * S.bb + .4 * S.nb - .7 * .005 / 252)
V0 = np.r_[W0, Z]; show("adopted (mix_sweep, IS Sharpe >= 3.1)", V0)
row("reference: stack guard off (no half)", pd.Series(ev3(V0, G_=Gfull), ix))

print("\n=== 1. stack's idle half to other techniques ===")
show("refit idle-half weights only", fit3(V0, range(n, 2 * n)))
V1 = fit3(V0, range(2 * n)); show("refit all weights", V1)

print("\n=== 2. noise band funded only on filter-on days ===")
Av = A2v
show("adopted weights, new noise activity", V0)
V2 = fit3(V0, range(n)); show("refit all weights", V2)
V12 = fit3(np.r_[V2[:n], Z], range(2 * n)); show("ideas 1 + 2 together, refit", V12)
Av = A1v

print("\n=== 4. stack weight by QQQ implied vol (VXN) ===")
vxn = D_.fred('VXNCLS').shift(1); vxn.index = pd.to_datetime(vxn.index); vxn = vxn.reindex(ix).ffill().to_numpy()
qq = D_.bars('QQQ').close.astype(float); qq.index = pd.to_datetime(qq.index).normalize()
qx = (qq.pct_change().reindex(ix).fillna(0) - bill).to_numpy()
for lo, hi in ((0, 15), (15, 20), (20, 25), (25, 30), (30, 40), (40, 999)):
    k = (vxn >= lo) & (vxn < hi)
    for nm, m in (('IS', k & IS), ('OOS', k & ~IS)):
        e, q_ = S.G.to_numpy()[m], qx[m]
        print(f"  VXN {lo:2d}-{hi:3d} {nm:3s} {m.sum():4d} days | stack excess {e.mean() * 252:6.1%}/yr Sharpe {e.mean() / e.std() * 252 ** .5 if m.sum() > 5 else 0:5.2f}"
              f" | QQQ excess {q_.mean() * 252:6.1%}/yr Sharpe {q_.mean() / q_.std() * 252 ** .5 if m.sum() > 5 else 0:5.2f}")
for to, alt in (('QQQ shares', qx), ('bills', 0 * qx)):
    best4 = None
    for t in (14, 16, 18, 20, 22):
        low = vxn < t; G4 = np.where(low, alt, Gv) - np.abs(np.diff(low.astype(float), prepend=0)) * 2e-4
        f = obj(ev3(V0, m=IS, G_=G4))
        print(f"  below VXN {t}: stack slice to {to} on {low[IS].mean():.0%} of IS days, {low[~IS].mean():.0%} of OOS days; IS objective {f:.2f}")
        if best4 is None or f > best4[0]: best4 = (f, t, G4)
    row(f"adopted, below VXN {best4[1]} stack to {to}", pd.Series(ev3(V0, G_=best4[2]), ix))

print("\n=== 3. bootstrap ===")
rng = np.random.default_rng(0)


def sbb(N, L=20):                                                   # stationary block bootstrap row indices
    i = np.empty(N, int); i[0] = rng.integers(N)
    for t in range(1, N): i[t] = rng.integers(N) if rng.random() < 1 / L else (i[t - 1] + 1) % N
    return i


R = {'stack alone': S.G.to_numpy(), '58.1% mix (live, levered)': (S.G + .2 * S.P + .1 * S.bb + .4 * S.nb - .7 * .005 / 252).to_numpy(),
     'adopted': ev3(V0)}
sc = {}
for lbl, v, a_ in (('idea 1 refit', V1, A1v), ('idea 2 refit', V2, A2v), ('ideas 1 + 2', V12, A2v)):
    Av = a_; sc[lbl] = (obj(ev3(v, m=IS)), ev3(v))
Av = A1v; best_new = (max(sc, key=lambda k: sc[k][0]),); R[best_new[0]] = sc[best_new[0]][1]
P = {k: [] for k in R}
for _ in range(1000):
    i = sbb(len(ix))
    for k, e in R.items():
        x = e[i] + bv[i]; eq = np.cumprod(1 + x)
        P[k].append((eq[-1] ** (252 / len(x)) - 1, e[i].mean() / e[i].std() * 252 ** .5, (eq / np.maximum.accumulate(eq)).min() - 1))
print("1000 paired paths over the full period, 5th / 50th / 95th percentile: CAGR | Sharpe | max DD")
for k in P:
    a = np.array(P[k]); q = lambda j: " / ".join(f"{np.percentile(a[:, j], p):{'.2f' if j == 1 else '.0%'}}" for p in (5, 50, 95))
    print(f"  {k:28s} {q(0)} | {q(1)} | {q(2)} | P(DD < -20%) {(a[:, 2] < -.2).mean():.0%}")
a, s0 = np.array(P['adopted']), np.array(P['stack alone'])
print(f"  adopted beats stack alone: CAGR {(a[:, 0] > s0[:, 0]).mean():.0%} of paths, Sharpe {(a[:, 1] > s0[:, 1]).mean():.0%}, smaller DD {(a[:, 2] > s0[:, 2]).mean():.0%}")
a1 = np.array(P[best_new[0]])
print(f"  {best_new[0]} beats adopted: CAGR {(a1[:, 0] > a[:, 0]).mean():.0%} of paths, Sharpe {(a1[:, 1] > a[:, 1]).mean():.0%}")

print("\nweights refit on 40 block-resampled IS samples (adopted objective), each read on the real OOS 2024+:")
keep = Ov, Av, Gv, gv, bv, IS
oi = np.flatnonzero(IS); WS, OO = [], []
for _ in range(40):
    j = oi[sbb(len(oi))]
    Ov, Av, Gv, gv, bv, IS = keep[0][j], keep[1][j], keep[2][j], keep[3][j], keep[4][j], np.ones(len(j), bool)
    w = fit3(np.r_[Z, Z], range(n))[:n]; WS.append(w)
    Ov, Av, Gv, gv, bv, IS = keep
    e = ev3(np.r_[w, Z], m=~IS); x = e + bv[~IS]
    OO.append((np.prod(1 + x) ** (252 / len(x)) - 1, e.mean() / e.std() * 252 ** .5))
WS, OO = np.array(WS), np.array(OO)
for c, col in enumerate(O.columns):
    print(f"  {col:18s} adopted {W0[c]:4.0%} | refits 10th / 50th / 90th {np.percentile(WS[:, c], 10):4.0%} / {np.percentile(WS[:, c], 50):4.0%} / "
          f"{np.percentile(WS[:, c], 90):4.0%} | zero in {(WS[:, c] < .005).mean():.0%}")
print(f"  OOS of the refits: CAGR 10th / 50th / 90th {np.percentile(OO[:, 0], 10):.1%} / {np.percentile(OO[:, 0], 50):.1%} / {np.percentile(OO[:, 0], 90):.1%}; "
      f"Sharpe {np.percentile(OO[:, 1], 10):.2f} / {np.percentile(OO[:, 1], 50):.2f} / {np.percentile(OO[:, 1], 90):.2f}")
e = R['stack alone'][~IS]; print(f"  (stack alone OOS: CAGR {np.prod(1 + e + bv[~IS]) ** (252 / len(e)) - 1:.1%}, Sharpe {e.mean() / e.std() * 252 ** .5:.2f}; "
                                 f"adopted OOS: CAGR {np.prod(1 + R['adopted'][~IS] + bv[~IS]) ** (252 / (~IS).sum()) - 1:.1%})")
