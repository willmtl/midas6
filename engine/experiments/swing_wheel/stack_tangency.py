# Sharpe-4 check (user /goal "reach sharpe 4", 2026-12-23): upper bound = long-only max-Sharpe (tangency) mix of every stream we
# have, fit on IS 2020-03..2023 and walk-forward (refit each January on all prior days). Sharpe is leverage-free, so the bound
# ignores financing; if even this misses 4 OOS, 4 needs curve-fitting.
src = open('engine/experiments/swing_wheel/stack_new_streams.py').read()
exec(src[:src.index('yf = ns')])
s3 = open('sharpe3.py').read(); i = s3.index('def tangency'); exec(s3[i:s3.index('\n\n', i)])
Z = pd.DataFrame({'stack c3 half': sr, 'sleeve 4% slots': S5 * (Rs - Ns * sr), 'shells': SH - sr, 'flagship': FL - mr, 'BTC trend': BTC - mr, 'MR K5 above200': MR - mr})
for f in ('_eq_factor.csv', '_eq_factor2.csv'):
    E = pd.read_csv(f, index_col=0, parse_dates=True).reindex(sess).fillna(0)
    for c in E: Z[c] = E[c]
Z = Z[P]; isz, oos = Z.index < '2024-01-01', Z.index >= '2024-01-01'
w = tangency(Z[isz]); r = Z @ w
print("IS tangency weights", w[w > .005].round(3).to_dict())
print(f"IS-fit: all {fmt(r)}  IS {fmt(r[isz])}  OOS {fmt(r[oos])}  by yr " + ' '.join(f"{v:.1f}" for v in r.groupby(r.index.year).apply(sh)))
wf = pd.Series(0., Z.index)
for y in range(2021, 2027):
    te = Z.index.year == y; wy = tangency(Z[Z.index < f'{y}-01-01']); wf[te] = Z[te] @ wy
    print(f"  {y} weights", wy[wy > .02].round(2).to_dict())
x = wf[Z.index >= '2021-01-01']
print(f"walk-forward 2021+: {fmt(x)}  OOS {fmt(wf[oos])}  by yr " + ' '.join(f"{v:.1f}" for v in x.groupby(x.index.year).apply(sh)))
w2 = tangency(Z[oos]); print(f"hindsight: tangency fit on OOS itself, OOS Sharpe {sh((Z @ w2)[oos]):.2f} (cheating ceiling)", w2[w2 > .02].round(2).to_dict())
w3 = tangency(Z); print(f"hindsight full period: Sharpe {sh(Z @ w3):.2f}  by yr " + " ".join(f"{v:.1f}" for v in (Z @ w3).groupby(Z.index.year).apply(sh)))
