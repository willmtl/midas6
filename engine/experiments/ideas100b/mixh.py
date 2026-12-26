"""Shared harness for new ideas 15-31 (engine/reports/new_ideas_2026-12-26.md), 2026-12-26. exec() this file (not import):
it runs mix_sweep.py up to its printout (main strategy = unlevered idle-capital-to-stack mix, row "max CAGR, IS Sharpe >= 3.1")
and adds:
  main()                 refit the main weights w0 and print the MAIN row (67.3 / 2.97 / -12.5 in mix_sweep.md)
  gate(lbl, g, c)        stack timing gate: stack stream S.G -> g * S.G (g in [0, 1], known the day before, rest in bills),
                         minus c per unit change of g (default 20 bp, options legs inside the stack; 2 bp line as check);
                         prints the gated stack alone, the main weights with the gated stack (no refit) and the refit mix.
  overlay(lbl, cols)     as mix_new.run: O[k] = act * (r - bill), A[k] = act, refit from w0 plus zeros.
  fwd(lbl, sig, ...)     screen: stack (or other stream) next-5-day P&L by signal tercile (IS cut-offs), IS and OOS, median/mean/hit.
  pv(s), f(s)            align a dated series to ix (ffill) and lag one day.
Refits use mix_sweep's objective (max CAGR s.t. IS Sharpe >= 3.1, IS 2020-23), OOS 2024+ read once."""
import sys; sys.path.insert(0, 'engine/experiments/ideas100')
src = open('engine/experiments/swing_wheel/mix_sweep.py').read()
exec(src[:src.index('print(f"overlay activity')])
O0, A0, G0 = O.copy(), A.copy(), S.G.copy()
f = lambda s: s.reindex(ix.union(s.index)).ffill().reindex(ix)
pv = lambda s: f(s.astype(float)).shift(1).fillna(0)                 # known the day before
obj = lambda e: ocg(e) if osh(e) * 252 ** .5 >= 3.1 else -1e9
HDR = (f"row                                full CAGR / Sharpe / DD | IS | OOS | ex-2020 | ex best 10 days of the mix | "
       f"CAGR by year {sorted(set(ix.year))}")


def fredc(sid, lag_days):                                            # FRED csv, re-dated to when it is known (obs date + lag_days)
    s = pd.read_csv(f'engine/.cache/fred/{sid}.csv', index_col=0, parse_dates=True).iloc[:, 0]
    s = pd.to_numeric(s, errors='coerce').dropna(); s.index = s.index + pd.Timedelta(days=lag_days); return s


def setG(g):
    global Gv; Gv = np.asarray(g, float)


def fitw(starts):                                                    # mix_sweep objective; if IS Sharpe 3.1 is out of reach, max Sharpe
    ws = best_of(osh); w = best_of(obj, list(starts) + [ws])
    return (w, '') if obj(ev(w, m=IS)) > -1e8 else (ws, ' (IS Sharpe 3.1 infeasible: max Sharpe)')


def main():
    global w0
    setG(G0); w0 = best_of(obj, [best_of(osh)])
    print(HDR); row("stack alone", G0); row("MAIN (max CAGR, IS Sharpe >= 3.1)", pd.Series(ev(w0), ix))
    return w0


def gate(lbl, g, c=2e-3, refit=True, alt=None):              # alt: excess-over-bills stream that takes the cut slice (default bills)
    global O, A, Ov, Av
    O, A = O0.copy(), A0.copy(); Ov, Av = O.to_numpy(), A.to_numpy()
    g = g.reindex(ix).fillna(1.).clip(0, 1)
    out = {}
    for cc in ((c, 2e-4) if c != 2e-4 else (c,)):
        G = g * G0 - g.diff().abs().fillna(0) * cc + (0 if alt is None else (1 - g) * alt.reindex(ix).fillna(0))
        setG(G); tag = f" [{cc * 1e4:.0f} bp/chg]"
        if cc == c:
            print(f"\n== {lbl}: stack on {g[ix >= '2020-04'].mean():.0%} avg exposure, {(g < 1)[ix >= '2020-04'].mean():.0%} of days cut, "
                  f"{(g.diff().abs() > 0).sum()} changes")
            row(f"  gated stack alone{tag}", G)
            row(f"  main weights, gated stack{tag}", pd.Series(ev(w0), ix))
        if refit:
            w, nt = fitw([w0]); e = pd.Series(ev(w), ix); row(f"  refit mix, gated stack{tag}" + nt, e); out[cc] = (w, e)
            if cc == c: print("    overlays: " + ", ".join(f"{k} {v:.0%}" for k, v in zip(O.columns, w) if v > .005))
    setG(G0)
    return out


def overlay(lbl, cols, G=None):
    global O, A, Ov, Av
    O, A = O0.copy(), A0.copy()
    for k, (r, a) in cols.items(): O[k] = a * (r - bill); A[k] = a
    Ov, Av = O.to_numpy(), A.to_numpy(); setG(G0 if G is None else G)
    w, nt = fitw([np.r_[w0, np.zeros(len(cols))]]); e = pd.Series(ev(w), ix); row(lbl + nt, e)
    print(f"    overlays: " + ", ".join(f"{c} {v:.0%}" for c, v in zip(O.columns, w) if v > .005) + f"; max use {(Av @ w).max():.0%}")
    row("    same, 5 bp per stack change", pd.Series(ev(w, 5e-4), ix))
    O, A = O0.copy(), A0.copy(); Ov, Av = O.to_numpy(), A.to_numpy(); setG(G0)
    return w, e


def fwd(lbl, sig, r=None, h=5, q=(1 / 3, 2 / 3), roll=None):
    """sig known at day t (already lagged); outcome = sum of r over t..t+h-1. Tercile cut-offs from IS, or (roll=n) the
    trailing n-day percentile rank of the signal (no lookahead, adapts to level shifts)."""
    r = G0 if r is None else r
    y = r[::-1].rolling(h, min_periods=h).sum()[::-1]
    s = sig.reindex(ix)
    if roll: s = s.rolling(roll, min_periods=roll // 2).rank(pct=True)
    lo, hi = (q if roll else (s[IS].quantile(q[0]), s[IS].quantile(q[1])))
    t = pd.Series(np.where(s <= lo, 0, np.where(s <= hi, 1, 2)), ix).where(s.notna())
    print(f"  {lbl}: next-{h}d stream P&L by tercile (IS cut-offs {lo:.4g} / {hi:.4g}), bp")
    for nm, m in (('IS', IS), ('OOS', ~IS)):
        z = pd.DataFrame({'t': t[m], 'y': y[m]}).dropna()
        print(f"    {nm:3s} " + " | ".join(f"T{k + 1} n {len(g):4d} med {g.y.median() * 1e4:6.1f} mean {g.y.mean() * 1e4:6.1f} "
                                          f"p5 {g.y.quantile(.05) * 1e4:7.1f} hit {(g.y > 0).mean():.0%}" for k, g in z.groupby('t')))
    return t
