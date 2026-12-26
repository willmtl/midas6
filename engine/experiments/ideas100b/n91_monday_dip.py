"""New idea 91 (engine/reports/new_ideas_2026-12-26.md), 2026-12-26: Monday-morning dip buy. QQQ 5-minute bars (bars5m,
2016-12+). Dip = the 10:30 price (close of the 10:25 bar) below the 09:30 open by more than X (X = 0, 0.3%, 0.7%). Buy at 10:30,
hold to that day's close, or to the week's last close. Control: the same rule on Tuesday-Friday (to the close / same number of
sessions), and every Monday regardless of dip. Returns are gross; 1 bp round trip would be a QQQ cost. IS 2017-23 vs OOS 2024+,
and with the 10 largest trades dropped."""
import glob, os
import numpy as np, pandas as pd
CP = 'engine/.cache/studies/ideas100b_qqq_1030.parquet'
if not os.path.exists(CP):
    R = {}
    for fn in sorted(glob.glob('engine/.cache/bars5m/QQQ/20*.parquet')):
        d = pd.read_parquet(fn); d.index = pd.to_datetime(d.index); mm = d.index.hour * 60 + d.index.minute
        a = d[mm == 570]; b = d[mm == 625]; c = d[mm == 955]
        if len(a) and len(b) and len(c): R[pd.Timestamp(os.path.basename(fn)[:10])] = (a.open.iloc[0], b.close.iloc[0], c.close.iloc[0])
    pd.DataFrame(R, index=['o', 'p1030', 'cl']).T.to_parquet(CP)
D = pd.read_parquet(CP).sort_index()
D = D[(D.cl / D.o - 1).abs() < .2]
D['dip'] = D.p1030 / D.o - 1; D['toc'] = D.cl / D.p1030 - 1
wk = D.index.to_period('W')
last = D.groupby(wk).cl.transform('last'); D['tow'] = last / D.p1030 - 1
D['wd'] = D.index.weekday
print(f"days {len(D)} ({D.index[0].date()} .. {D.index[-1].date()}); Mondays {(D.wd == 0).sum()}")
def st(z):
    z = z.dropna()
    if len(z) < 5: return f"n {len(z):3d}"
    zt = z.drop(z.nlargest(10).index) if len(z) > 30 else z
    return f"n {len(z):3d} med {z.median() * 1e4:6.1f} mean {z.mean() * 1e4:6.1f} p10 {z.quantile(.1) * 1e4:6.0f} p90 {z.quantile(.9) * 1e4:5.0f} hit {(z > 0).mean():.0%} exTop10 {zt.mean() * 1e4:6.1f}"
for hz in ('toc', 'tow'):
    print(f"\n== hold: {'10:30 -> same-day close' if hz == 'toc' else '10:30 -> last close of the week'} (bp)")
    for X in (0, .003, .007):
        for nm, m in (('IS 2017-23', D.index < '2024'), ('OOS 2024+', D.index >= '2024')):
            z = D[m]; mon = z[(z.wd == 0) & (z.dip < -X)][hz]; oth = z[(z.wd > 0) & (z.dip < -X)][hz]
            print(f"  dip>{X:.1%} {nm}: Monday {st(mon)} | Tue-Fri {st(oth) if hz == 'toc' else st(z[(z.wd == 1) & (z.dip < -X)][hz]) + ' (Tue)'}")
    for nm, m in (('IS 2017-23', D.index < '2024'), ('OOS 2024+', D.index >= '2024')):
        print(f"  every Monday {nm}: {st(D[m & (D.wd == 0)][hz])}")
