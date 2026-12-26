"""New idea 94 (engine/reports/new_ideas_2026-12-26.md), 2026-12-26: Indeed Hiring Lab software-development job postings
(FRED IHLIDXUSTPSOFTDEVE, daily 7-day average, 2020-02 ->) momentum -> IGV / QQQ tilt. Monthly regime test.
Signal at each month end (known with a 7-day lag: Indeed publishes with about a one-week delay): 3-month change of the
postings index, and the same relative to all postings (IHLIDXUS). Forward 21 sessions: IGV, QQQ, IGV - QQQ, IGV - SPY.
Per half (2020-23 vs 2024+), top vs bottom half of the signal. Then a stack-gate overlay (stack 50% when momentum is in
the bottom third)."""
exec(open('engine/experiments/ideas100b/mixh.py').read())
exec(open('engine/experiments/ideas100b/xh.py').read())
exec(open('engine/experiments/ideas100b/evh.py').read())
w0 = main()


def fr(sid):
    s = pd.read_csv(f'engine/.cache/fred/{sid}.csv', index_col=0, parse_dates=True).iloc[:, 0]
    s = pd.to_numeric(s, errors='coerce').dropna(); s.index = s.index + pd.Timedelta(days=7); return s


sw, al = fr('IHLIDXUSTPSOFTDEVE'), fr('IHLIDXUS')
px = {t: pxc(t) for t in ('IGV', 'QQQ', 'SPY')}
cal = px['SPY'].index
me = pd.Series(cal, index=cal).groupby(cal.to_period('M')).last()
rows = []
for d in me:
    a = sw[sw.index <= d]; b = al[al.index <= d]
    if len(a) < 100 or d >= cal[-22]: continue
    m3 = a.iloc[-1] / a[a.index <= d - pd.Timedelta(days=91)].iloc[-1] - 1
    r3 = m3 - (b.iloc[-1] / b[b.index <= d - pd.Timedelta(days=91)].iloc[-1] - 1)
    i = cal.get_loc(d); o = dict(d=d, m3=m3, r3=r3)
    for t in ('IGV', 'QQQ', 'SPY'):
        s = px[t].reindex(cal); o[t] = s.iloc[i + 21] / s.iloc[i] - 1
    rows.append(o)
E = pd.DataFrame(rows); E['IGV-QQQ'] = E.IGV - E.QQQ; E['IGV-SPY'] = E.IGV - E.SPY
print(f"months {len(E)}  {E.d.min().date()} .. {E.d.max().date()}")
for sig in ('m3', 'r3'):
    print(f"\n== signal {sig}: top half vs bottom half (median split within each period)")
    for nm, m in (('2020-23', E.d < '2024-01-01'), ('2024+', E.d >= '2024-01-01')):
        e = E[m]; hi = e[sig] >= e[sig].median()
        for c in ('IGV', 'QQQ', 'IGV-QQQ'):
            print(f"  {nm:7s} {c:7s} high n {hi.sum():2d} med {e.loc[hi, c].median():+6.2%} hit {(e.loc[hi, c] > 0).mean():4.0%} | "
                  f"low n {(~hi).sum():2d} med {e.loc[~hi, c].median():+6.2%} hit {(e.loc[~hi, c] > 0).mean():4.0%}")
    print(f"  rank corr {sig} vs IGV-QQQ: 2020-23 {E[E.d < '2024'][[sig, 'IGV-QQQ']].corr('spearman').iloc[0, 1]:+.2f}, "
          f"2024+ {E[E.d >= '2024'][[sig, 'IGV-QQQ']].corr('spearman').iloc[0, 1]:+.2f}; vs QQQ "
          f"{E[E.d < '2024'][[sig, 'QQQ']].corr('spearman').iloc[0, 1]:+.2f} / {E[E.d >= '2024'][[sig, 'QQQ']].corr('spearman').iloc[0, 1]:+.2f}")
    # fixed threshold from 2020-23 terciles, applied out of sample
    lo = E.loc[E.d < '2024', sig].quantile(1 / 3)
    for nm, m in (('2020-23', E.d < '2024-01-01'), ('2024+', E.d >= '2024-01-01')):
        e = E[m]; b = e[sig] <= lo
        print(f"  bottom third (IS cut {lo:+.3f}) {nm}: QQQ n {b.sum():2d} med {e.loc[b, 'QQQ'].median():+6.2%} vs rest "
              f"{e.loc[~b, 'QQQ'].median():+6.2%}")
print("\nper month (last 12):"); print(E.tail(12).round(4).to_string(index=False))

# stack gate: stack 50% during months that start with m3 in the IS bottom third
lo = E.loc[E.d < '2024', 'm3'].quantile(1 / 3)
flag = pd.Series(False, index=ix)
for _, r in E.iterrows():
    if r.m3 <= lo:
        i0 = ix.searchsorted(r.d) + 1; flag.iloc[i0:i0 + 21] = True
gate('94 software postings 3m momentum bottom third -> stack 50%', pd.Series(np.where(flag.to_numpy(), .5, 1.), index=ix))
