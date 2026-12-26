"""Goal round 2 (user 2026-12-26: "higher cagr and higher sharpe, less margin ... switch by conditions"). Round 1 (goal_regime.md):
overlays x0.5 below the 200-day raised Sharpe everywhere but pinned the shares weight at its 1.0 bound. Here:
  1. weight bound 2 (still no margin: overlays cut pro rata above equity), main and overlays x0.5 below 200d;
  2. shares leg on a wider universe: pullback10 4%-day trades of the top-300 list (swing_entry_top300.csv), alone and merged
     with the main trades (same ticker and entry day kept once), cap 20 / 30 open trades, 5% per trade at weight 1.
Same fit, pass rule and bootstrap as goal_regime.py.
Usage: python -W ignore engine/experiments/swing_wheel/goal_round2.py > engine/reports/goal_round2.txt"""
src = open('engine/experiments/swing_wheel/goal_regime.py').read()
exec(src[:src.index('print(f"regimes on')])
wfmt = lambda w: "weights " + " ".join(f"{x:.2f}" for x in w)
print(f"\nrow                                full CAGR / Sharpe / DD | IS | OOS | ex-2020 | ex best 10 days of the mix | CAGR by year {sorted(set(ix.year))}")
row("main strategy", pd.Series(e0, ix))
half = np.where(below, .5, 1.)[:, None]

print("\n== 1. weight bound 2")
for lbl, mult in (("main, bound 2", None), ("overlays x0.5 below 200d, bound 2", half)):
    w, f = fitw(Gv, mult, hi=2); judge(lbl, evp(w, Gv, mult), wfmt(w))

print("\n== 2. shares leg universe")
T300 = pd.read_csv('engine/.cache/swing_entry_top300.csv', parse_dates=['d_in', 'd_out'])
T300 = T300[(T300.entry == 'pullback10') & T300.rule.str.contains('4%')]
base_ = V['pullback10']
U = {'top300': T300, 'main + top300': pd.concat([base_, T300]).drop_duplicates(['t', 'd_in'])}
print(f"tickers: main {base_.t.nunique()}, top300 {T300.t.nunique()}, merged {U['main + top300'].t.nunique()}")
O0, A0 = Ov[:, 0].copy(), Av[:, 0].copy()
for un, TU in U.items():
    TT, M = mat(TU)
    for cap in (20, 30):
        k = capped(cap); Mk = M[k]; no = (Mk != 0).sum(0)
        Ov[:, 0] = Mk.sum(0) * .5 * 20 / cap - no / cap * bv; Av[:, 0] = np.minimum(no / cap, 1)   # weight 1 = 100% / cap per trade
        print(f"  {un} cap {cap}: {k.sum()} trades taken of {len(TT)}")
        for lbl, mult in (("", None), (", x0.5 below 200d", half)):
            w, f = fitw(Gv, mult, hi=2); judge(f"{un} cap {cap}{lbl}", evp(w, Gv, mult), wfmt(w))
Ov[:, 0], Av[:, 0] = O0, A0
