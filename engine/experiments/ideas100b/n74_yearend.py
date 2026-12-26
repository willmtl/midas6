"""New idea 74 (engine/reports/new_ideas_2026-12-26.md), 2026-12-26: year-end bank balance-sheet window. The last 10 sessions
of December (G-SIB scoring date Dec 31, repo stress): QQQ, SOFR and the main strategy's stack stream per year, against the last
10 sessions of every other month (and of the other quarter-end months). Calendar-only signal, so no lag issue. Gate: stack 50%
(and 0%) in the last 10 sessions of December."""
exec(open('engine/experiments/ideas100b/mixh.py').read())
exec(open('engine/experiments/ideas100b/xh.py').read())
exec(open('engine/experiments/ideas100b/evh.py').read())
w0 = main()
qx = pxc('QQQ'); qr = qx.pct_change().dropna()
sofr = fredc('SOFR', 0)
def last10(idx):
    s = pd.Series(1, index=idx); ym = idx.to_period('M')
    rk = s.groupby(ym).cumcount(ascending=False)
    return pd.Series(rk.values < 10, index=idx)
L = last10(qr.index)
rows = []
for (y, m), g in qr[L].groupby([qr[L].index.year, qr[L].index.month]):
    st = G0[(G0.index.year == y) & (G0.index.month == m)]
    st = st[last10(st.index).values] if len(st) else st
    rows.append((y, m, (1 + g).prod() - 1, (1 + st).prod() - 1 if y >= 2020 and len(st) else np.nan))
W = pd.DataFrame(rows, columns=['y', 'm', 'qqq', 'stack'])
W = W[W.y < 2026]
print("last 10 sessions of December, per year (QQQ, stack stream, SOFR max in window minus SOFR on Dec 1):")
for _, r in W[W.m == 12].iterrows():
    y = int(r.y); s = sofr[f'{y}-12-01':f'{y}-12-31'] if y >= 2018 else pd.Series(dtype=float)
    sp = f"{(s.max() - s.iloc[0]) * 100:+5.0f} bp" if len(s) else "   n/a"
    print(f"  {y}: QQQ {r.qqq:+6.2%}  stack {r['stack']:+6.2%}  SOFR {sp}" if np.isfinite(r['stack']) else f"  {y}: QQQ {r.qqq:+6.2%}  SOFR {sp}")
for nm, m in (('2005-2019', (W.y >= 2005) & (W.y < 2020)), ('2020-2023', (W.y >= 2020) & (W.y < 2024)), ('2024-2025', W.y >= 2024)):
    d, o, qe = W[m & (W.m == 12)], W[m & (W.m != 12)], W[m & W.m.isin([3, 6, 9])]
    print(f"\n  {nm}:")
    print("    QQQ   " + ann("Dec", d.qqq) + " | " + ann("other months", o.qqq).split(': ', 1)[1])
    print("    QQQ   " + ann("Mar/Jun/Sep", qe.qqq))
    if d['stack'].notna().any():
        print("    stack " + ann("Dec", d['stack']) + " | " + ann("other months", o['stack']).split(': ', 1)[1])
# SOFR spikes: year-end vs other month-ends (SOFR known daily)
s = sofr['2018-04':]; sm = s.groupby(s.index.to_period('M')).apply(lambda x: (x.max() - x.iloc[0]) * 100)
print("\nSOFR max-minus-first-day within the month (bp), Dec vs others: "
      f"Dec median {sm[sm.index.month == 12].median():.0f}, others median {sm[sm.index.month != 12].median():.0f}, "
      f"Dec values {[int(v) for v in sm[sm.index.month == 12].values]}")
# gate
Ld = last10(ix) & (ix.month == 12)
for lvl in (.5, 0.):
    gate(f"74 stack {lvl:.0%} in the last 10 sessions of December", pd.Series(np.where(Ld, lvl, 1.0), index=ix))
