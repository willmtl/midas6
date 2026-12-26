"""New idea 77 (engine/reports/new_ideas_2026-12-26.md), 2026-12-26: China Golden Week (National Day, mainland closed about
Oct 1-7, Hong Kong and the US open). US-listed China ETFs / ADRs around the holiday, per year 2012-2025. Earlier work
(china_calendar_scan.md) found no National Day edge on the mainland indexes; this checks the US listings.
Windows (US sessions): L = last session before Oct 1; F = first session on or after Oct 8 (mainland reopening, approximate).
  pre:  close of L-3 -> close of L        run-up into the closure
  hol:  close of L -> close of F-1        while the mainland is shut
  post: close of F-1 -> close of F+4      reopening catch-up
  full: close of L-3 -> close of F+4      the Lunar New Year lead's window shape
Raw and minus SPY; same-length window of each year's other weeks as a control (median over the year's non-October days)."""
import sys; sys.path.insert(0, 'engine/experiments/ideas100')
import puts as P
exec(open('engine/experiments/ideas100b/evh.py').read())
TK = ['FXI', 'MCHI', 'KWEB', 'ASHR', 'ASHS', 'BABA', 'EWH']
spy = pxc('SPY')
rows = []
for tk in TK:
    s = pxc(tk)
    if s is None: continue
    for y in range(2012, 2026):
        iL = s.index.searchsorted(pd.Timestamp(f'{y}-10-01')) - 1; iF = s.index.searchsorted(pd.Timestamp(f'{y}-10-08'))
        if iL - 3 < 0 or iF + 4 >= len(s) or s.index[iL - 3].year != y: continue
        def r(a, b): return s.iloc[b] / s.iloc[a] - 1
        def x(a, b):
            bb = spy.reindex(s.index[[a, b]]).to_numpy(); return r(a, b) - (bb[1] / bb[0] - 1)
        # control: every other 8-session... same-length (iF+4 - (iL-3)) windows starting in the same year outside Sep 15 - Oct 31
        n = iF + 4 - (iL - 3); yy = s[str(y)]
        st = [i for i in range(s.index.searchsorted(yy.index[0]), s.index.searchsorted(yy.index[-1]) - n, 5)
              if not (pd.Timestamp(f'{y}-09-15') <= s.index[i] <= pd.Timestamp(f'{y}-10-31'))]
        ctl = np.median([s.iloc[i + n] / s.iloc[i] - 1 for i in st]) if st else np.nan
        rows.append(dict(tk=tk, y=y, d=pd.Timestamp(f'{y}-10-01'), pre=r(iL - 3, iL), hol=r(iL, iF - 1), post=r(iF - 1, iF + 4),
                         full=r(iL - 3, iF + 4), xfull=x(iL - 3, iF + 4), xhol=x(iL, iF - 1), ctl=ctl))
E = pd.DataFrame(rows)
for tk in TK:
    e = E[E.tk == tk]
    if len(e) == 0: continue
    print(f"\n{tk} ({e.y.min()}-{e.y.max()}): full window per year " + " ".join(f"{y % 100:02d}:{v:+.1%}" for y, v in zip(e.y, e.full)))
    for nm, m in (('2012-19', e.y < 2020), ('2020-23', (e.y >= 2020) & (e.y < 2024)), ('2024-25', e.y >= 2024)):
        z = e[m]
        if len(z) == 0: continue
        print(f"  {nm}: " + " | ".join(f"{c} med {z[c].median():+.2%} hit {(z[c] > 0).mean():.0%}" for c in ('pre', 'hol', 'post', 'full', 'xfull', 'ctl')) + f"  n {len(z)}")
evtable("all tickers pooled (2024+ = OOS)", E, ['pre', 'hol', 'post', 'full', 'xfull', 'ctl'])
