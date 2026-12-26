"""New idea 73 (engine/reports/new_ideas_2026-12-26.md), 2026-12-26: negative pre-announcement count as a stack gate.
Data: engine/.cache/edgar/8k/<cik>.parquet (form, filingDate, items), 11k CIKs. An 8-K with Item 2.02 (results of operations)
filed in the last 21 calendar days of a calendar quarter is "unusual" when that CIK filed Item 2.02 at least twice in the 400
days before and none of those fell in the last 21 days of a quarter (so off-cycle fiscal-year reporters, whose regular
earnings land there, are excluded). Unusual late-window 2.02s are mostly pre-announcements (usually warnings).
Signal per quarter: unusual count / CIKs with 2+ Item 2.02 in the prior 400 days (per 1000), known at the quarter-end close,
applied from the next session (pv). Q1 windows (late March) are annual-results season for small caps, so they are dropped;
the forward market is DIA (spliced daily history back to 2005) plus the stack stream from 2020. Tests: QQQ and stack next 21 / 63 sessions after each quarter end, high vs low quarters
(split at the IS median and top quarter), per half; gate stack 50% for 21 / 63 sessions after a high quarter."""
import os
exec(open('engine/experiments/ideas100b/mixh.py').read())
exec(open('engine/experiments/ideas100b/xh.py').read())
exec(open('engine/experiments/ideas100b/evh.py').read())
w0 = main()
CP = 'engine/.cache/studies/ideas100b_8k_202.parquet'
if not os.path.exists(CP):
    L = []
    for fn in _g.glob('engine/.cache/edgar/8k/*.parquet'):
        d = pd.read_parquet(fn)
        d = d[d['items'].fillna('').str.contains('2.02', regex=False) & d.form.str.startswith('8-K')]
        if len(d): L.append(pd.DataFrame({'cik': os.path.basename(fn)[:-8], 'd': pd.to_datetime(d.filingDate)}))
    pd.concat(L).drop_duplicates().to_parquet(CP)
E = pd.read_parquet(CP); E['qe'] = E.d.dt.to_period('Q').dt.end_time.dt.normalize()
E['late'] = (E.qe - E.d).dt.days < 21
print(f"Item 2.02 8-Ks: {len(E)}, CIKs {E.cik.nunique()}, {E.d.min().date()} .. {E.d.max().date()}")
print("  per year: " + " ".join(f"{y}:{n}" for y, n in E.groupby(E.d.dt.year).size().items()))
G = {k: v.sort_values('d') for k, v in E.groupby('cik')}
rows = []
for qe in pd.period_range('2005Q1', '2026Q3', freq='Q').end_time.normalize():
    w0d = qe - pd.Timedelta(days=20)
    act = unus = late_all = 0
    for k, v in G.items():
        p = v[(v.d < w0d) & (v.d >= w0d - pd.Timedelta(days=400))]
        inw = ((v.d >= w0d) & (v.d <= qe)).any()
        late_all += inw
        if len(p) >= 2:
            act += 1
            if inw and not p.late.any(): unus += 1
    rows.append((qe, act, late_all, unus))
Q = pd.DataFrame(rows, columns=['qe', 'active', 'late_all', 'unusual']).set_index('qe')
Q['rate'] = Q.unusual / Q.active.clip(lower=1) * 1e3
Q = Q[Q.active >= 200]
print(f"\nquarters with >= 200 active filers: {len(Q)}  ({Q.index[0].date()} .. {Q.index[-1].date()})")
print("  rate per 1000 by quarter: " + " ".join(f"{d.year}Q{d.quarter}:{r:.1f}" for d, r in Q.rate.items()))
# forward returns after each quarter end (from the close of the first session after qe: known at the qe close, trade next)
qx = pxc('DIA')        # the spliced QQQ history is broken before 2016 (unadjusted early file); DIA splice checks out (idea 69)
qx = qx[qx.pct_change().abs().fillna(0) < .25]
def fr(s, d, h):
    i = s.index.searchsorted(d, side='right')
    return s.iloc[i + h - 1] / s.iloc[i - 1] - 1 if i + h - 1 < len(s) else np.nan
G0c = (1 + G0).cumprod()
for h in (21, 63):
    Q[f'q{h}'] = [fr(qx, d, h) for d in Q.index]
    Q[f's{h}'] = [fr(G0c, d, h) if d >= pd.Timestamp('2020-01-01') else np.nan for d in Q.index]
Q['chg'] = Q.rate - Q.rate.shift(4)                              # vs the same quarter a year earlier (Q1 is annual-results season)
print('  Q1 rate is the small-cap annual-results season (35-60 per 1000 every year); the tests below drop Q1 and also use the y/y change')
Q = Q[Q.index.quarter != 1]
isq = Q.index < '2020-01-01'                                     # for the QQQ test the long history gives an earlier IS
for sig in ('rate', 'chg'):
    med = Q.loc[isq, sig].median(); top = Q.loc[isq, sig].quantile(.75)
    print(f"\n== signal {sig}: pre-2020 median {med:.2f}, top quarter {top:.2f}")
    for c in ('q21', 'q63', 's21', 's63'):  # q = DIA
        for nm, m in (('<2020', Q.index < '2020'), ('2020-23', (Q.index >= '2020') & (Q.index < '2024')), ('2024+', Q.index >= '2024')):
            z = Q[m & Q[c].notna()]
            if len(z) < 3: continue
            hi, lo = z[z[sig] > med][c], z[z[sig] <= med][c]; tp = z[z[sig] > top][c]
            print(f"  {c} {nm:7s} high n {len(hi):2d} med {hi.median():+6.2%} hit {(hi > 0).mean():4.0%} | low n {len(lo):2d} med {lo.median():+6.2%} "
                  f"hit {(lo > 0).mean():4.0%} | top-quarter n {len(tp):2d} med {tp.median():+6.2%} min {tp.min():+6.2%}")
    print(f"  rank corr {sig} vs q63: pre-2020 {Q.loc[isq, [sig, 'q63']].corr('spearman').iloc[0, 1]:+.2f}, "
          f"2020+ {Q.loc[~isq, [sig, 'q63']].corr('spearman').iloc[0, 1]:+.2f}; vs s63 2020+ {Q.loc[~isq, [sig, 's63']].corr('spearman').iloc[0, 1]:+.2f}")
# gates: stack 50% for 21 / 63 sessions after a high (top-quarter, pre-2020 threshold) quarter
for sig in ('rate', 'chg'):
    top = Q.loc[isq, sig].quantile(.75)
    ev_ = pd.Series(0.0, index=ix)
    for d in Q.index[Q[sig] > top]:
        i = ix.searchsorted(d, side='right')
        if i < len(ix): ev_.iloc[i] = 1
    for n in (21, 63):
        g = 1 - .5 * hold(ev_, n)
        print("  quarters flagged 2020+: " + ", ".join(f"{d.year}Q{d.quarter}" for d in Q.index[(Q[sig] > top) & ~isq]))
        gate(f"73 {sig} top quarter -> stack 50% for {n} sessions", g)
