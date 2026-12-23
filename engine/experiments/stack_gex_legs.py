"""QQQ dealer GEX on the live stack's other legs (user: "does it help with our other techniques"), 2026-12-23.
The bare wheel's put entry gated on GEX is already refuted (wheel_gex.py). Here: stack_iter_check.py's stack ("A+3D take 4x,
wait") with one leg at a time gated on gex_regime.gex_series (QQQ, 15:50 surface x that morning's OI, known at the decision):
  D weekly double calendar 3x: off when GEX < 0 / only when GEX < 0 / 4x GEX>0 + 2x GEX<0 / 2x GEX>0 + 4x GEX<0 (by entry day);
  monthly 2/8% put spread (4x take profit): bought only when GEX < 0 / only when GEX > 0 / +1x extra when GEX < 0;
  A held-shares put spread: kept only for trades opened when GEX < 0 / > 0.
  shortcut: gated A keeps all A trades in the margin need and the assignment adjustment (small), exact only for its P&L path.
Then each leg's per-trade P&L (% of wheel equity at entry) by GEX regime and quintile, IS 2020-23 vs OOS 2024+, with tails.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_1550.py engine/experiments/stack_gex_legs.py"""
s = open('engine/experiments/stack_iter_check.py').read()
old = s[s.index("base = spread(fr=F3)"):s.index("O = t.bars.open\"\"\"")]
new = """from engine.experiments.gex_regime import gex_series
GX = gex_series(bt, 'QQQ').reindex(sess).ffill()   # shortcut: a session without OI keeps the last GEX
neg = set(GX.index[GX < 0]); pos = set(sess) - neg
DP, DN = calendar(0.15, 30, on=pos), calendar(0.15, 30, on=neg)
add('base (mid)', spread(fr=F3))
b4 = spread(fr=F3, k=4)
add('take 4x, wait', b4)
add('cal off GEX<0', b4, D=DP)
add('cal only GEX<0', b4, D=DN)
add('cal 4x GEX>0 2x GEX<0', b4, D=(4 * DP + 2 * DN) / 3)
add('cal 2x GEX>0 4x GEX<0', b4, D=(2 * DP + 4 * DN) / 3)
add('spread only GEX<0', spread(fr=F3 & neg, k=4))
add('spread only GEX>0', spread(fr=F3 & pos, k=4))
x4 = spread(fr=F3 & neg, k=4)
add('spread +1x GEX<0', (b4[0] + x4[0], b4[1] + x4[1]))
dA = pA.diff().fillna(pA.iloc[0])
for nm_, reg in (('A only GEX<0', neg), ('A only GEX>0', pos)):
    m_ = pd.Series(0.0, sess)
    for a_, b_, _, _, _ in logA:
        if a_ in reg:
            m_[(sess > a_) & (sess <= b_)] = 1.0
    add(nm_, b4)
    V[f'A+3D {nm_}'] = (dA * m_).cumsum() + 3 * D0 + b4[0]
"""
s = s.replace(old, new).replace('stack_iter_check.txt', 'stack_gex_legs.txt')
exec(s)

# per-trade P&L by regime: (entry day, % of wheel equity); a trade still open is marked at the last session (asof)
dc = B6.dcal_weeks(bt, 0.15)   # shortcut: unpatched weeks (a missing quote drops the week), the variants use the patched ones
legs_ = {'D calendar 1x': [(d, (D0.asof(r.x) - D0[d]) / e[d] * 100) for d, r in dc.iterrows() if r.x in D0.index],
         'monthly spread': [(a_, (b4[0].asof(b_) - b4[0][a_]) / e[a_] * 100) for a_, b_, *_ in b4[1]],
         'A held spread': [(a_, (pA.asof(b_) - pA[a_]) / e[a_] * 100) for a_, b_, *_ in logA]}
out = ['', 'Per-trade P&L, % of wheel equity at entry, by QQQ GEX at entry: n, mean, q05 q25 median q75 q95, min, max, '
       'share of the leg\'s top-10% wins / bottom-10% losses in that bucket']
for leg, tr in legs_.items():
    x = pd.Series([v for _, v in tr], [d for d, _ in tr]).sort_index()
    gx = GX.reindex(x.index)
    hi, lo = x >= x.quantile(0.9), x <= x.quantile(0.1)
    out.append(f'{leg}: {len(x)} trades')
    for per, pm in (('all', x.index == x.index), ('IS', x.index.year <= 2023), ('OOS', x.index.year >= 2024)):
        for reg, rm in (('GEX<0', gx < 0), ('GEX>=0', gx >= 0)):
            y = x[pm & rm]
            if len(y):
                q = y.quantile([0.05, 0.25, 0.5, 0.75, 0.95]).values
                out.append(f'  {per:3s} {reg:6s} n {len(y):4d} mean {y.mean():+6.3f}  q {" ".join(f"{v:+6.3f}" for v in q)}  '
                           f'min {y.min():+6.3f} max {y.max():+6.3f}  top10 {hi[pm & rm].sum() / max(hi[pm].sum(), 1):4.0%} '
                           f'bot10 {lo[pm & rm].sum() / max(lo[pm].sum(), 1):4.0%}')
    qn = pd.qcut(gx, 5, labels=False)
    out.append('  GEX quintile (1 = most negative) median / mean / IS mean / OOS mean: ' + '; '.join(
        f'Q{i + 1} {x[qn == i].median():+.3f} / {x[qn == i].mean():+.3f} / {x[(qn == i) & (x.index.year <= 2023)].mean():+.3f}'
        f' / {x[(qn == i) & (x.index.year >= 2024)].mean():+.3f}' for i in range(5)))
out.append(f'GEX < 0 on {(GX < 0).mean():.0%} of sessions')
open('engine/reports/stack_gex_legs.txt', 'a').write('\n'.join(out) + '\n')
print('\n'.join(out))
