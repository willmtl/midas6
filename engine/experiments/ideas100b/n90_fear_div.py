"""New idea 90 (engine/reports/new_ideas_2026-12-26.md), 2026-12-26: fear-price divergence at 11:00. QQQ at 11:00 (close of the
10:55 5-minute bar, bars5m) down 0.7%+ from the prior close (close of the prior day's 15:55 bar), while VXN at 11:00 (last EODHD
5m bar starting <= 10:55 ET, engine/.cache/vol_idx5m) is below its prior-day last value -> buy QQQ at 11:00, sell at the close.
Control: the same QQQ drop with VXN up. VIX version too (longer history). Gross; QQQ round trip ~1 bp. IS < 2024 vs OOS 2024+."""
import glob, os
import numpy as np, pandas as pd
CP = 'engine/.cache/studies/ideas100b_qqq_1100.parquet'
if not os.path.exists(CP):
    R = {}
    for fn in sorted(glob.glob('engine/.cache/bars5m/QQQ/20*.parquet')):
        d = pd.read_parquet(fn); d.index = pd.to_datetime(d.index); mm = d.index.hour * 60 + d.index.minute
        b = d[mm == 655]; c = d[mm == 955]
        if len(b) and len(c): R[pd.Timestamp(os.path.basename(fn)[:10])] = (b.close.iloc[0], c.close.iloc[0])
    pd.DataFrame(R, index=['p11', 'cl']).T.to_parquet(CP)
D = pd.read_parquet(CP).sort_index()
D['pc'] = D.cl.shift(1); D = D[D.index.to_series().diff().dt.days.fillna(1) <= 4]
D['r11'] = D.p11 / D.pc - 1; D['toc'] = D.cl / D.p11 - 1
D = D[D.r11.abs() < .2]
def vol(sym):
    v = pd.read_parquet(f'engine/.cache/vol_idx5m/{sym}_5m.parquet'); v.index = v.index.tz_convert('America/New_York')
    day = v.index.normalize().tz_localize(None); mm = v.index.hour * 60 + v.index.minute
    last = v.close.groupby(day).last()                     # prior day's last value (index close)
    at11 = v.close[(mm <= 655) & (mm >= 570)].groupby(day[(mm <= 655) & (mm >= 570)]).last()
    return pd.DataFrame({'v11': at11, 'vprev': last.shift(1)})
def st(z):
    z = z.dropna()
    if len(z) < 3: return f"n {len(z):3d}"
    zt = z.drop(z.nlargest(min(10, len(z) // 4)).index)
    return f"n {len(z):3d} med {z.median() * 1e4:6.1f} mean {z.mean() * 1e4:6.1f} p10 {z.quantile(.1) * 1e4:5.0f} p90 {z.quantile(.9) * 1e4:5.0f} hit {(z > 0).mean():.0%} ex-top {zt.mean() * 1e4:6.1f}"
for sym in ('VXN', 'VIX'):
    V = vol(sym); X = D.join(V, how='inner').dropna()
    X = X[(X.v11 / X.vprev - 1).abs() < 1]
    print(f"\n== {sym}: days {len(X)} ({X.index[0].date()} .. {X.index[-1].date()})")
    for thr in (.007, .005, .01):
        dn = X[X.r11 <= -thr]
        for nm, m in (('IS <2024', dn.index < '2024'), ('OOS 2024+', dn.index >= '2024')):
            z = dn[m]; div = z[z.v11 < z.vprev]; ctl = z[z.v11 >= z.vprev]
            print(f"  QQQ <= -{thr:.1%} at 11:00, {nm}: {sym} down {st(div.toc)} | {sym} up {st(ctl.toc)}")
    for nm, m in (('IS <2024', X.index < '2024'), ('OOS 2024+', X.index >= '2024')):
        print(f"  all days 11:00 -> close, {nm}: {st(X[m].toc)}")
    dv = X[(X.r11 <= -.007) & (X.v11 < X.vprev)]
    print("  divergence days (0.7%): " + " ".join(f"{d.strftime('%y%m%d')}:{r * 1e4:+.0f}" for d, r in dv.toc.items()))
