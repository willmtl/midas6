"""Goal round 8 (user 2026-12-26: "keep iterating until you reach 3+ sharpe without leverage or margin"). Baseline = main + VIX /
VIX3M > 1.05 overlays x0.5 (69.2 / 2.99). Two leads from goal_rotation.md, re-checked for hidden margin:
  1. bigger shares leg: goal_rotation_shares.py clipped the leg's capital use at 1 while its returns scaled x1.5 (understated use);
     here use = open trades x size / 20, unclipped, so the no-margin cut (overlays pro rata above equity) sees it.
  2. GLD sleeve: goal_rotation.py added it on top of a fully used account (= margin); here funded from equity:
     e = (1 - h) x mix + h x (GLD - bills).
Usage: python -W ignore engine/experiments/swing_wheel/goal_round8.py > engine/reports/goal_round8.txt"""
src = open('engine/experiments/swing_wheel/goal_rotation_shares.py').read()
exec(src[:src.index('run("all trades, cap')])
r8 = open('engine/experiments/swing_wheel/goal_rotation.py').read()
exec(r8[r8.index('def show_e('):r8.index('def show_e(') + r8[r8.index('def show_e('):].index('\n\n')])


def leg(filt, size=None):                                            # as goal_rotation_shares.leg, capital use unclipped
    keep, open_ = np.zeros(len(TT), bool), []
    for i in d_in.sort_values(kind='stable').index:
        open_ = [o for o in open_ if o > TT.d_in[i]]
        if filt[i] and len(open_) < 20: keep[i] = True; open_.append(TT.d_out[i])
    sz = np.ones(len(TT)) if size is None else size
    n_ = ((M[keep] != 0) * sz[keep, None]).sum(0)
    return (M[keep] * sz[keep, None]).sum(0) * .5 - n_ / 20 * bv, n_ / 20


def build(size):
    global Ov, Av
    Ov, Av = O0.copy(), A0.copy(); Ov[:, j], Av[:, j] = leg(np.ones(len(TT), bool), np.full(len(TT), size))


e0 = evp(np.array([.86, .24, 0, .04, 0, 0, .20, .20, .44]), Gv, vixm); s0 = st(e0)
print(f"baseline main + VIX gate: {' '.join(f'{x:.3f}' for x in s0)}")
print(f"{'candidate':42s}| full CAGR Sharpe DD | IS CAGR Sharpe | OOS CAGR Sharpe | ex10 | goal | strict | boot | weights")
best = {}
for size in (1., 1.25, 1.5, 2.):
    build(size); w, _ = fitw(Gv, vixm); best[size] = (w, evp(w, Gv, vixm))
    show(f"shares size x{size} (use unclipped)", Gv, vixm)
    use = (Av * w[None, :] * vixm).sum(1); print(f"    overlay use: max {use.max():.2f}, days > 1 {np.mean(use > 1):.1%} (cut pro rata)")
g = ret('GLD')
print("== GLD funded from equity, on the best size")
for size, (w, e) in best.items():
    for h in (.05, .1, .15, .2):
        x = (1 - h) * e + h * (g - bv)
        show_e(f"size x{size} + GLD {h:.0%} funded", x)
print("\n== by year (CAGR / Sharpe), baseline vs each size + GLD 10%")
for lbl, x in [('baseline', e0)] + [(f'x{s} + GLD 10%', .9 * best[s][1] + .1 * (g - bv)) for s in best]:
    print(f"  {lbl:16s} " + " ".join(f"{y}: {cg(x[ix.year == y], bv[ix.year == y]):6.1%} {sha(x[ix.year == y]):4.2f}" for y in sorted(set(ix.year))))
    srt = np.argsort(x); print(f"  {'':16s} ex best 20 days Sharpe {sha(np.delete(x, srt[-20:])):.2f}, ex worst 20 {sha(np.delete(x, srt[:20])):.2f}")

print("\n== IS Sharpe floor of the refit raised (objective: max IS CAGR s.t. IS Sharpe >= floor; shares x1, no margin)")
build(1.)
for fl in (3.2, 3.3, 3.4, 3.6):
    objp = lambda e, fl=fl: ocg(e) if sha(e) >= fl else -1e9 + sha(e)
    w, _ = fitw(Gv, vixm); e = evp(w, Gv, vixm); dd = lambda x: (np.cumprod(1 + x + bv) / np.maximum.accumulate(np.cumprod(1 + x + bv)) - 1).min()
    s = st(e); print(f"floor {fl}: full {s[0]:6.1%} {s[1]:4.2f} DD {dd(e):6.1%} | IS {s[2]:6.1%} {s[3]:4.2f} | OOS {s[4]:6.1%} {s[5]:4.2f} | ex10 {s[6]:4.2f} | "
                     + " ".join(f"{v:.2f}" for v in w))
    for h in (.1, .2):
        x = (1 - h) * e + h * (g - bv); s = st(x)
        print(f"   + GLD {h:.0%} funded: full {s[0]:6.1%} {s[1]:4.2f} DD {dd(x):6.1%} | IS {s[2]:6.1%} {s[3]:4.2f} | OOS {s[4]:6.1%} {s[5]:4.2f} | ex10 {s[6]:4.2f}")
    print("   by year Sharpe: " + " ".join(f"{y}: {sha(e[ix.year == y]):4.2f}" for y in sorted(set(ix.year))))
