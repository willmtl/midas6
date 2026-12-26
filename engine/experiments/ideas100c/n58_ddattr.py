"""Idea 58 (engine/reports/new_ideas_2026-12-26b.md), 2026-12-26: drawdown attribution of the rerun main strategy (bh.py
baseline, main weights). Top 10 non-overlapping drawdowns of the equity (excess + bills); each leg's P&L from peak to trough:
overlay k = w_k O_k, stack = clip(1 - A w, 0, 1) x stack stream, bills, cost/other = remainder. Share = leg loss / total loss.
Kill: no leg owns > 40% of the loss in >= 3 episodes."""
exec(open('engine/experiments/ideas100c/bh.py').read())
base_rows()
e = EB; x = (1 + e + bill).cumprod()
Pt = pd.DataFrame(Ov * w0[None, :], ix, O.columns)
Pt['stack'] = np.clip(1 - Av @ w0, 0, 1) * Gv; Pt['bills'] = bill
Pt['cost/other'] = e + bill - Pt.sum(1)
Pt = Pt.loc[:, (Pt.abs().sum() > 0)]
eps, used = [], np.zeros(len(ix), bool)
dd = x / x.cummax() - 1
while len(eps) < 10:
    z = dd.where(~used)
    if z.min() >= -0.005: break
    t = z.idxmin(); p = x[:t].idxmax(); ti, pi = ix.get_loc(t), ix.get_loc(p)
    rec = x[t:][x[t:] >= x[p]]; r = rec.index[0] if len(rec) else ix[-1]
    used[pi:ix.get_loc(r) + 1] = True
    if (used[pi:ti + 1].sum() < ti - pi + 1) and any(a <= t and p <= b for a, b, *_ in eps): continue
    eps.append((p, t, x[t] / x[p] - 1, r))
print(f"\ntop {len(eps)} drawdowns of the rerun main strategy (main weights); leg P&L peak->trough as % of start equity, share of the loss")
own = {}
rows = []
for p, t, d, r in sorted(eps, key=lambda z: z[2]):
    m = (ix > p) & (ix <= t); c = Pt[m].sum(); tot = c.sum()
    sh_ = (c / tot).where(c < 0, 0)
    top = sh_.idxmax(); own.setdefault(top, []).append(sh_.max())
    rows.append((p, t, d, (ix[m].size), top, sh_.max()))
    print(f"  {p:%Y-%m-%d} -> {t:%Y-%m-%d} ({m.sum():3d} d) {d * 100:6.1f}% | biggest loser {top} {sh_.max():.0%} | " +
          ", ".join(f"{k} {v * 100:+.1f}" for k, v in c.items() if abs(v) >= .002))
print("\nlegs owning > 40% of an episode's loss: " + (", ".join(f"{k}: {sum(v > .4 for v in vs)} of 10" for k, vs in own.items()) or 'none'))
hit = {k: sum(v > .4 for v in vs) for k, vs in own.items()}
print("kill test (a leg owns > 40% in >= 3 episodes): " + ("PASSED by " + ", ".join(k for k, n in hit.items() if n >= 3) if any(n >= 3 for n in hit.values()) else "KILL"))
for nm, m in (('IS', IS), ('OOS', ~IS)):
    print(f"  {nm} share of total P&L by leg: " + ", ".join(f"{k} {Pt[m][k].sum() * 100:+.0f}" for k in Pt.columns))
