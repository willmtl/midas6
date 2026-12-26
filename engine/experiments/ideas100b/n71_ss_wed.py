"""New idea 71 (engine/reports/new_ideas_2026-12-26.md), 2026-12-26: Social Security payment Wednesdays. SSA pays most
benefits on the 2nd, 3rd and 4th Wednesday of the month (by birth date) -> does retail flow lift speculative names and IBIT
on those days (or the day after)? Calendar is deterministic (known in advance), so no lag issue.
Groups (daily close-to-close and open-to-close): pay Wednesdays (2nd-4th Wednesday) vs other Wednesdays (1st, 5th) vs the
Tuesday and Thursday of the pay weeks (day-of-month control: same part of the month, no payment). Names: ARKK, IBIT (2024+),
GME, AMC, MSTR, IWM, QQQ, plus the main strategy's stack stream."""
exec(open('engine/experiments/ideas100b/mixh.py').read())
exec(open('engine/experiments/ideas100b/xh.py').read())
exec(open('engine/experiments/ideas100b/evh.py').read())
d = pd.bdate_range('2016-01-01', '2026-12-24')
cal = pd.DataFrame(index=d); cal['wd'] = d.weekday; cal['wom'] = (d.day - 1) // 7 + 1
cal['grp'] = np.where((cal.wd == 2) & cal.wom.between(2, 4), 'pay Wed', np.where(cal.wd == 2, 'other Wed',
             np.where(cal.wd.isin([1, 3]) & cal.wom.between(2, 4), 'Tue/Thu pay wks', None)))
cal['grp1'] = cal.grp.shift(1).where(cal.wd == 3)                    # the Thursday after (flows may land a day late)


def stats(r, lbl):
    r = r.dropna(); g = cal.grp.reindex(r.index); out = []
    for nm, m in (('IS', r.index < '2024'), ('OOS', r.index >= '2024')):
        z = pd.DataFrame({'g': g[m], 'r': r[m]}).dropna()
        out.append(f"    {nm:3s} " + " | ".join(f"{k}: {v.r.median() * 1e4:+.0f} / {v.r.mean() * 1e4:+.0f} / {(v.r > 0).mean():.0%} ({len(v)})"
                                          for k, v in z.groupby('g')))
    print(f"  {lbl}: median / mean bp / hit (n)"); print("\n".join(out))


def ocret(tk):
    b = pd.read_parquet(sorted(__import__('glob').glob(f'engine/.cache/bars/{tk}_*.parquet'), key=lambda f: f[-29:-8])[-1])
    b.index = pd.to_datetime(b.index); return b.close / b.open - 1


for tk in ('ARKK', 'IBIT', 'GME', 'AMC', 'MSTR', 'IWM', 'QQQ'):
    s = pxc(tk)
    if s is None: print(f"  no bars {tk}"); continue
    s = s['2024-01-12':] if tk == 'IBIT' else s['2016':]; stats(s.pct_change(), f"{tk} close-to-close")
    try: stats(ocret(tk)['2024-01-12' if tk == 'IBIT' else '2016':], f"{tk} open-to-close")
    except Exception as e: print('   oc fail', tk, e)
stats(G0, "main strategy stack stream")
# basket and the Thursday-after check
bk = pd.concat([pxc(t)['2016':].pct_change() for t in ('ARKK', 'GME', 'AMC', 'MSTR')], axis=1).mean(axis=1)
stats(bk, "speculative basket (ARKK GME AMC MSTR equal weight) close-to-close")
g1 = cal.grp1.reindex(bk.index)
for nm, m in (('IS', bk.index < '2024'), ('OOS', bk.index >= '2024')):
    z = pd.DataFrame({'g': g1[m], 'r': bk[m]}).dropna()
    print(f"    Thursday after, {nm}: " + " | ".join(f"after {k} n {len(v)} med {v.r.median() * 1e4:.1f} hit {(v.r > 0).mean():.0%}" for k, v in z.groupby('g')))
