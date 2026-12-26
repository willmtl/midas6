"""Re-judge the 100-ideas leads against the main strategy (user 2026-12-26: "judge them again"). Stricter than mix_new.py:
- main weights fixed as adopted (mix_sweep IS Sharpe >= 3.1); only the lead's weight x is picked, on IS 2020-23, from 0..30% by 2%:
  max IS CAGR with IS Sharpe >= the main's IS Sharpe (no Sharpe given up);
- no margin on ANY day: when overlays + lead want more than equity, all overlays are cut pro rata (mix_new capped IS only, CALM
  peaked at 116%);
- verdict needs: OOS CAGR and Sharpe both above the main; still above with the lead's 10 best days removed; paired stationary block
  bootstrap (mean block 20 days, 1000 paths) P(better CAGR and Sharpe); episodes (runs of activity) and the share of the gain
  from the best episode.
Leads: crypto rotation while BTC > 50d (87), SMH 0.20-delta weekly put while SMH > 200d (6), CALM while egg price 3m > +20% (84),
ITB while lumber PPI 3m < 0 (28 inverted). Streams built by mix_new.py (its code up to the triggers).
Usage: python -W ignore engine/experiments/ideas100/rejudge.py > engine/reports/ideas100_rejudge.txt"""
src = open('engine/experiments/ideas100/mix_new.py').read()
exec(src[:src.index('q = P.pick(')])
W0 = np.array([.72, .22, 0, .04, 0, 0, .18, .20, .44])               # adopted 2026-12-25, order of O.columns
L['smh put'] = smh(pd.Series(1., ix))
bv = bill.to_numpy(); base_u = Av @ W0; base_r = Ov @ W0


def ev4(x, r, a, cost=2e-4):
    u = base_u + x * a; k = np.where(u > 1, 1 / np.where(u > 1, u, 1), 1); s = np.clip(1 - u, 0, 1)
    return k * (base_r + x * a * (r - bv)) + s * Gv - np.abs(np.diff(s, prepend=s[0])) * cost


sha = lambda e: e.mean() / e.std() * 252 ** .5
cg = lambda e, b: np.prod(1 + e + b) ** (252 / len(e)) - 1
e0 = ev4(0, 0, 0); t0 = sha(e0[IS])
print(f"main IS Sharpe {t0:.2f}")
print(f"\nrow                                full CAGR / Sharpe / DD | IS | OOS | ex-2020 | ex best 10 days of the mix | CAGR by year {sorted(set(ix.year))}")
row("main strategy", pd.Series(e0, ix))
rng = np.random.default_rng(0)


def sbb(N, L_=20):
    i = np.empty(N, int); i[0] = rng.integers(N)
    for t in range(1, N): i[t] = rng.integers(N) if rng.random() < 1 / L_ else (i[t - 1] + 1) % N
    return i


BI = [sbb(len(ix)) for _ in range(1000)]
picked = {}
for k, (r, a) in L.items():
    r, a = r.reindex(ix).fillna(0).to_numpy(), a.reindex(ix).fillna(0).to_numpy()
    best = (np.log1p(e0[IS] + bv[IS]).sum(), 0.)
    for x in np.arange(.02, .31, .02):
        e = ev4(x, r, a)[IS]
        if sha(e) >= t0 and np.log1p(e + bv[IS]).sum() > best[0] + 1e-9: best = (np.log1p(e + bv[IS]).sum(), x)
    x = best[1]; act = a > 0
    runs = np.flatnonzero(np.diff(np.r_[0, act.astype(int)]) == 1); ends = np.flatnonzero(np.diff(np.r_[act.astype(int), 0]) == -1)
    print(f"\n=== {k}: active {act.mean():.0%} of days, {len(runs)} episodes; IS-picked weight {x:.0%}")
    if x == 0:
        xs = np.arange(.02, .31, .02); f = [(sha(ev4(v, r, a)[IS]), cg(ev4(v, r, a)[IS], bv[IS])) for v in xs]
        print("  no weight raises IS CAGR at IS Sharpe >= main (weight: IS Sharpe/CAGR): " + ", ".join(f"{v:.0%}: {s_:.2f}/{c_:.1%}" for v, (s_, c_) in zip(xs[::3], f[::3]))); continue
    picked[k] = (r, a, x); e = ev4(x, r, a); row(f"main + {k} {x:.0%}", pd.Series(e, ix))
    row("    same, 5 bp per stack change", pd.Series(ev4(x, r, a, 5e-4), ix))
    d = e - e0; top = np.argsort(d)[-10:]; e_t = e.copy(); e_t[top] = e0[top]
    row("    lead's 10 best days removed", pd.Series(e_t, ix))
    eg = [d[i:j + 1].sum() for i, j in zip(runs, ends)]
    print(f"    max use {(base_u + x * a).max():.0%} before the cut; days cut {(base_u + x * a > 1).mean():.0%}")
    print(f"    gain by episode (sum of daily excess over main): " + " ".join(f"{g_:+.1%}" for g_ in eg)
          + f" | positive {sum(g_ > 0 for g_ in eg)}/{len(eg)}; best episode = {max(eg) / sum(eg) if sum(eg) > 0 else float('nan'):.0%} of the total")
    print(f"    gain by year: " + " ".join(f"{y} {d[ix.year == y].sum():+.1%}" for y in sorted(set(ix.year))))
    pb = np.array([(cg(e[i], bv[i]) > cg(e0[i], bv[i])) & (sha(e[i]) > sha(e0[i])) for i in BI])
    print(f"    bootstrap: better CAGR and Sharpe on {pb.mean():.0%} of paths")

if len(picked) > 1:
    print("\n=== all picked leads together (each at its IS weight)")
    xr = sum(x * a * (r - bv) for r, a, x in picked.values()); xa = sum(x * a for r, a, x in picked.values())
    u = base_u + xa; k = np.where(u > 1, 1 / np.where(u > 1, u, 1), 1); s = np.clip(1 - u, 0, 1)
    e = k * (base_r + xr) + s * Gv - np.abs(np.diff(s, prepend=s[0])) * 2e-4; row("main + " + " + ".join(picked), pd.Series(e, ix))
    pb = np.array([(cg(e[i], bv[i]) > cg(e0[i], bv[i])) & (sha(e[i]) > sha(e0[i])) for i in BI])
    print(f"    bootstrap: better CAGR and Sharpe on {pb.mean():.0%} of paths")
