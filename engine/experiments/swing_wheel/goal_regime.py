"""Switch the main strategy by market condition, low-parameter only (user goal 2026-12-26: "keep iterating ... higher cagr and higher
sharpe, preference for less margin and less leverage ... switch strategy depending on conditions"). Per-regime full refits overfit
before (best_mix_regime.md: IS 3.96, OOS 2.00), so each candidate adds 1-3 parameters to the main weights:
  1. stack guard: stack x level while condition (prior close), rest in bills. Conditions: QQQ 5d vol > 30/35/40% (main: 35%, x0.5),
     QQQ < 200d, VXN > 30; level fitted (0..1).
  2. overlays x m while stressed (QQQ < 200d, or VXN > 25 / 30); m fitted (0..2).
  3. per-leg trend switch: each overlay leg off while QQQ < 200d, picked greedily on IS.
Every candidate refits the 9 overlay weights with the main objective (max IS CAGR, IS Sharpe >= 3.1). No margin on any day: overlays
cut pro rata above equity. Pass = full, IS and OOS CAGR and Sharpe all >= main, and ex best 10 days >= main; then paired block
bootstrap P(better CAGR and Sharpe).
Usage: python -W ignore engine/experiments/swing_wheel/goal_regime.py > engine/reports/goal_regime.txt"""
src = open('engine/experiments/swing_wheel/mix_sweep2.py').read()
exec(src[:src.index('A2 = A.copy()')])
import glob
W0 = np.array([.72, .22, 0, .04, 0, 0, .18, .20, .44]); bv = bill.to_numpy()
qc = D_.bars('QQQ').close.astype(float); qc.index = pd.to_datetime(qc.index).normalize()
below = (qc < qc.rolling(200).mean()).shift(1).reindex(ix).fillna(False).to_numpy().astype(bool)
vx = pd.read_parquet(sorted(glob.glob('engine/.cache/fred/VXNCLS_*.parquet'))[-1])
vx = vx.set_index(pd.to_datetime(vx['date']))['value'] if 'date' in vx else vx.iloc[:, 0]
vxn = vx.shift(1).reindex(ix.union(vx.index)).ffill().reindex(ix).to_numpy()
v5 = vol5.shift(1).reindex(ix).to_numpy()
sha = lambda e: e.mean() / e.std() * 252 ** .5
cg = lambda e, b: np.prod(1 + e + b) ** (252 / len(e)) - 1


def evp(w, G, mult=None, cost=2e-4):
    Wt = w[None, :] * (1 if mult is None else mult)
    u = (Av * Wt).sum(1); kk = np.minimum(1, 1 / np.maximum(u, 1e-9)); s = np.clip(1 - u, 0, 1)
    return kk * (Ov * Wt).sum(1) + s * G - np.abs(np.diff(s, prepend=s[0])) * cost


objp = lambda e: ocg(e) if sha(e) >= 3.1 else -1e9 + sha(e)


def fitw(G, mult=None, w=W0, hi=1):
    f = lambda v: objp(evp(v, G, mult)[IS]); best = f(w)
    while True:
        moved = False
        for i in range(len(w)):
            for d in (.02, -.02):
                v = w.copy(); v[i] = min(max(v[i] + d, 0), hi)
                if v[i] != w[i] and f(v) > best + 1e-9: w, best, moved = v, f(v), True
        if not moved: return w, best


e0 = ev(W0); rng = np.random.default_rng(0)


def sbb(N, L_=20):
    i = np.empty(N, int); i[0] = rng.integers(N)
    for t in range(1, N): i[t] = rng.integers(N) if rng.random() < 1 / L_ else (i[t - 1] + 1) % N
    return i


BI = [sbb(len(ix)) for _ in range(500)]
st = lambda e: [f(e[m], bv[m]) for m in (slice(None), IS, ~IS) for f in (cg, lambda x, b: sha(x))] + [sha(np.sort(e)[:-10])]
s0 = st(e0); res = []


def judge(lbl, e, note=""):
    row(lbl, pd.Series(e, ix)); s = st(e); ok = all(a >= b - 1e-9 for a, b in zip(s, s0))
    print(f"    {note}; pass {'YES' if ok else 'no'}")
    if ok:
        pb = np.mean([(cg(e[i], bv[i]) > cg(e0[i], bv[i])) & (sha(e[i]) > sha(e0[i])) for i in BI])
        print(f"    bootstrap: better CAGR and Sharpe on {pb:.0%} of paths")
    res.append((lbl, s))


print(f"regimes on: QQQ < 200d {below.mean():.0%} of days, VXN > 25 {(vxn > 25).mean():.0%}, VXN > 30 {(vxn > 30).mean():.0%}, QQQ 5d vol > 35% {(v5 > .35).mean():.0%}")
print(f"\nrow                                full CAGR / Sharpe / DD | IS | OOS | ex-2020 | ex best 10 days of the mix | CAGR by year {sorted(set(ix.year))}")
row("main strategy", pd.Series(e0, ix))

print("\n== 1. stack guard: condition x level (weights refit)")
CONDS = {'5d vol > 30%': v5 > .30, '5d vol > 35%': v5 > .35, '5d vol > 40%': v5 > .40, 'QQQ < 200d': below, 'VXN > 30': vxn > 30}
for cn, c in CONDS.items():
    best = None
    for lv in (0, .25, .5, .75, 1):
        G = Gfull * np.where(c, lv, 1.); w, f = fitw(G)
        if best is None or f > best[0]: best = (f, lv, w, G)
    f, lv, w, G = best
    judge(f"guard {cn} x{lv:.2f}", evp(w, G), "weights " + " ".join(f"{x:.2f}" for x in w))

print("\n== 2. overlays x m while stressed (stack guard as main)")
for cn, c in {'QQQ < 200d': below, 'VXN > 25': vxn > 25, 'VXN > 30': vxn > 30}.items():
    best = None
    for m in (0, .5, 1.5, 2):
        mult = np.where(c, m, 1.)[:, None]; w, f = fitw(Gv, mult)
        if best is None or f > best[0]: best = (f, m, w, mult)
    f, m, w, mult = best
    judge(f"overlays x{m} while {cn}", evp(w, Gv, mult), "weights " + " ".join(f"{x:.2f}" for x in w))

print("\n== 3. per-leg off while QQQ < 200d (greedy on IS)")
off, w, f, macc = [], W0, fitw(Gv)[1], None
while True:
    tries = []
    for j in set(range(len(W0))) - set(off):
        mult = np.ones((len(ix), len(W0))); mult[below[:, None].repeat(len(W0), 1) & np.isin(np.arange(len(W0)), off + [j])[None, :]] = 0
        tries.append((*fitw(Gv, mult, w)[::-1], j, mult))
    fb, wb, j, mult = max(tries, key=lambda t: t[0])
    if fb <= f + 1e-9: break
    f, w, off, macc = fb, wb, off + [j], mult; print(f"  + {O.columns[j]} off below 200d: IS objective {f:.4f}")
if off: judge("legs off below 200d: " + ", ".join(O.columns[j] for j in off), evp(w, Gv, macc), "weights " + " ".join(f"{x:.2f}" for x in w))
else: print("  no leg gains from a trend switch")
