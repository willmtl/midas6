"""Entry round 2 inside the main model: shares leg (4% day trades + 3% day trades, cap 20, main weights W1, VIX/VIX3M gate, no refit,
no margin) with its 4% day entry swapped. Variants from swing_entry2.py: pullback10 (live rule), gap2 (next open 2% below the signal
close), gap2 else pullback10, pullback5_15, pullback2_10; then the capitulation reversal rule (20-40% off the high, -10% over 5 sessions, +3% day;
swing_capit.csv) added with the pullback10 entry. Usage: python -W ignore engine/experiments/swing_wheel/goal_entry2.py"""
import contextlib, io
src = open('engine/experiments/swing_wheel/goal_dd.py').read()
with contextlib.redirect_stdout(io.StringIO()): exec(src[:src.index('print("== part 1')])
E2 = pd.read_csv('engine/.cache/swing_entry2.csv', parse_dates=['d_in', 'd_out']); E2 = E2[E2.rule.str.contains('4%')]
key = lambda g: g.t + g.rule + g.dd.round(6).astype(str)          # one key per signal
pb, gp = E2[E2.entry == 'pullback10'], E2[E2.entry == 'gap2']
V = {'pullback10 (live)': pb, 'gap2 only': gp, 'gap2 else pullback10': pd.concat([gp, pb[~key(pb).isin(key(gp))]]),
     'pullback5_15': E2[E2.entry == 'pullback5_15'], 'pullback2_10': E2[E2.entry == 'pullback2_10'], 'next open (k0)': E2[E2.entry == 'k0']}
CP = pd.read_csv('engine/.cache/swing_capit.csv', parse_dates=['d_in', 'd_out']); CP = CP[(CP.rule == 'BUY new') & (CP.entry == 'pullback10')]
V['pullback10 + capitulation reversal pullback10'] = pd.concat([pb, CP]).drop_duplicates(['t', 'd_in'])   # NEW rule: /tmp/ruleA, see report
print(f"{'shares leg 4% entry':44s}| full CAGR Sharpe DD | IS CAGR DD | OOS CAGR DD | top-5 DD avg | goal")
row("main model as run (swing_entry.csv)", e1)
for lbl, g in V.items():
    TT, M = mat(pd.concat([g, T3]).sort_values('d_in'))
    k = capped(20); Mk = M[k]; no = (Mk != 0).sum(0)
    Ov[:, 0] = Mk.sum(0) * .5 - no / 20 * bv; Av[:, 0] = np.minimum(no / 20, 1)
    row(f"{lbl} ({k.sum()} trades)", evp(W1, Gv, GM))
