"""New ideas 32-40 (cross-asset, engine/reports/new_ideas_2026-12-26.md), 2026-12-26: gates and overlays inside the main strategy
(mix_sweep, unlevered; harness mixh.py + xh.py). Every signal uses data known at the US close (or earlier) and is applied from
the next session (pv). Stack gate cost 20 bp per unit change (2 bp check line).
32 OVX (FRED OVXCLS) 5-day % jump above its IS 95th percentile -> stack 50% for 5 sessions (also 0%, and the 90th percentile).
   The "skip new calendars" half is not separable: the main strategy's stack stream does not break calendars out.
33 GVZ (FRED GVZCLS) 5-day % change in its IS top quintile while VXN (VXNCLS) 5-day % change is within +-5% -> screen QQQ next
   5/20 days; gate stack 50% for 5 sessions.
34 JGB 10y (MoF, engine/.cache/jgb) up >= 15 bp in 10 business days -> stack 50% / 0% for 10 sessions; per episode.
35 SMH vs IGV by 3-month (63-day) relative return, held as an all-days shares overlay, vs a plain QQQ shares overlay; also
   swapping a slice of the stack.
36 EUFN close more than 10% below its 20-day high -> stack 50% while on; per episode and false alarms.
37 TIC foreign net purchases of US equities (s1 eqty_net to 2023-01, SLT table 1 for_lt_eqty_net after), known ~ obs month
   + 80 days: 3-month mean above its 12-month mean ("turning up") -> QQQ shares overlay.
38 BTC (UTC close of the day before) at a 20-day closing high while QQQ is below its 20-day high -> QQQ shares 5 sessions.
39 KRW and TWD (FRED DEXKOUS, DEXTAUS, re-dated +7 days: H.10 is published weekly) both down 3%+ vs USD in 20 days -> screen
   SMH next 20 days; stack 50% while on.
40 JPY and CHF both up 1%+ vs USD in 5 days, from FXY and FXF closes (FRED is too slow for a 5-day signal) -> screen stack next
   5 days; stack 50% for 5 sessions."""
exec(open('engine/experiments/ideas100b/mixh.py').read())
exec(open('engine/experiments/ideas100b/xh.py').read())
w0 = main()
ISd = lambda s: s[(s.index >= '2020-01-01') & (s.index < '2024-01-01')]


def cut(fl, lvl=.5):
    return pd.Series(np.where(fl > 0, lvl, 1.), ix)


def eps_fwd(fl, r, h, nm):                                            # per episode: stream return over h sessions from the first flagged day
    on = fl.astype(bool); st = ix[(on & ~on.shift(1, fill_value=False)).to_numpy()]
    y = r[::-1].rolling(h, min_periods=1).sum()[::-1]
    out = [f"{d.date()} {y[d] * 100:+.1f}%" for d in st]
    print(f"  episodes ({len(st)}), {nm} next {h} sessions from the first flagged session: " + ", ".join(out))
    return y.reindex(st)


print("\n=== 32: OVX 5-day jump above IS 95th percentile ===")
ovx = fredc('OVXCLS', 0); j = ovx.pct_change(5)
for qn in (.95, .90):
    thr = ISd(j).quantile(qn); fl = hold(pv(j > thr), 5)
    print(f"  q{qn:.2f}: OVX 5d change > {thr:.1%}; on {fl[ix >= '2020-04'].mean():.0%} of days; IS {fl[IS].mean():.0%} OOS {fl[~IS].mean():.0%}")
    print("  episodes: " + ", ".join(episodes(fl)[:40]))
    onoff(f"OVX jump q{qn:.2f}", fl)
    for lvl in ((.5, 0.) if qn == .95 else (.5,)):
        gate(f"32 OVX 5d jump > q{qn:.2f} -> stack {lvl:.0%} for 5 sessions", cut(fl, lvl))

print("\n=== 33: GVZ rising while VXN flat ===")
gvz = fredc('GVZCLS', 0); vxn = P.fred('VXNCLS')
g5 = gvz.pct_change(5); v5 = vxn.reindex(gvz.index).ffill().pct_change(5)
thr = ISd(g5).quantile(.8); raw = (g5 > thr) & (v5.abs() < .05); fl = pv(raw)
print(f"  GVZ 5d change > {thr:.1%} and |VXN 5d change| < 5%: on {fl[ix >= '2020-04'].mean():.0%} of days (IS {fl[IS].mean():.0%}, OOS {fl[~IS].mean():.0%})")
for h in (5, 20): onoff(f"GVZ up, VXN flat vs QQQ", fl, r=qq, h=h)
onoff("GVZ up, VXN flat vs stack", fl)
gate("33 GVZ up & VXN flat -> stack 50% for 5 sessions", cut(hold(fl, 5)))

print("\n=== 34: JGB 10y up >= 15 bp in 10 business days ===")
jg = pd.read_parquet(sorted(_g.glob('engine/.cache/jgb/jgbcme_*.parquet'))[-1])['10Y'].dropna()
d10 = jg.diff(10); raw = d10 >= .15; fl = pv(raw)
print(f"  flagged {fl[ix >= '2020-01'].mean():.0%} of days; JGB days >= 15bp since 2019: {int(raw['2019':].sum())}")
print("  episodes: " + ", ".join(episodes(fl[ix >= '2020-01'])))
eps_fwd(fl, qq, 10, 'QQQ'); eps_fwd(fl, G0, 10, 'stack')
onoff("JGB jump vs stack", fl, h=10)
for lvl in (.5, 0.):
    gate(f"34 JGB 10y +15bp/10d -> stack {lvl:.0%} for 10 sessions", cut(hold(fl, 10), lvl))

print("\n=== 35: SMH vs IGV 3-month relative trend in a shares overlay ===")
smh, igv = px_r('SMH'), px_r('IGV')
rs = (1 + smh).rolling(63).apply(np.prod, raw=True) / (1 + igv).rolling(63).apply(np.prod, raw=True)
pick_smh = (rs.shift(1) > 1).astype(float)                           # known the day before
tilt = pick_smh * smh + (1 - pick_smh) * igv
print(f"  SMH held {pick_smh[ix >= '2020-04'].mean():.0%} of days, switches {int(pick_smh.diff().abs().sum())}")
tilt = tilt - pick_smh.diff().abs().fillna(0) * 2 * 5e-4             # 5 bp per side per switch
for nm, r in (('QQQ', qq), ('SMH', smh), ('IGV', igv), ('SMH/IGV tilt', tilt)): row(f"  alone: {nm}", r - bill)
one = pd.Series(1., ix)
overlay("MAIN + QQQ shares overlay (all days)", {'qqq shares': (qq, one)})
overlay("MAIN + SMH/IGV tilt shares overlay (all days)", {'smh/igv tilt': (tilt, one)})
for k in (.2, .5):
    gate(f"35 {k:.0%} of stack -> SMH/IGV tilt", pd.Series(1 - k, ix), c=0, alt=tilt - bill)
    gate(f"35 {k:.0%} of stack -> QQQ (control)", pd.Series(1 - k, ix), c=0, alt=qq - bill)

print("\n=== 36: EUFN 20-day drawdown beyond 10% ===")
eu = P.px('EUFN'); eu.index = pd.to_datetime(eu.index)
raw = eu / eu.rolling(20).max() - 1 < -.10; fl = pv(raw)
print(f"  on {fl[ix >= '2020-04'].mean():.0%} of days (IS {fl[IS].mean():.0%}, OOS {fl[~IS].mean():.0%})")
print("  episodes: " + ", ".join(episodes(fl[ix >= '2020-01'])))
y = eps_fwd(fl, G0, 20, 'stack'); eps_fwd(fl, qq, 20, 'QQQ')
print(f"  false alarms (stack next 20 sessions > 0): {(y > 0).sum()} of {len(y)}")
onoff("EUFN stress vs stack", fl)
gate("36 EUFN 20d DD < -10% -> stack 50%", cut(fl))
gate("36 EUFN 20d DD < -10% -> stack 0%", cut(fl, 0.))

print("\n=== 37: TIC foreign net purchases of US equities turning up ===")
t = pd.read_parquet('engine/.cache/treasury/tic_monthly.parquet'); t = t[t.country == 'Grand Total']
eq = pd.concat([t[(t.source == 's1') & (t.series == 'eqty_net')].set_index('month').value,
                t[(t.source == 'slt_table1') & (t.series == 'for_lt_eqty_net')].set_index('month').value]).sort_index()
eq = eq[~eq.index.duplicated(keep='last')]
print("  monthly eqty_net 2021-07..2023-06 (s1 -> SLT splice at 2023-02): " + " ".join(f"{v:,.0f}" for v in eq['2021-07':'2023-06']))
reg = (eq.rolling(3).mean() > eq.rolling(12).mean()).astype(float); reg.index = reg.index + pd.Timedelta(days=80)
fl = pv(reg)
print(f"  regime on {fl[ix >= '2020-04'].mean():.0%} of days (IS {fl[IS].mean():.0%}, OOS {fl[~IS].mean():.0%})")
mq = (1 + qq).groupby(ix.to_period('M')).prod() - 1; mf = fl.groupby(ix.to_period('M')).first()
for nm, m in (('IS', mq.index < pd.Period('2024-01')), ('OOS', mq.index >= pd.Period('2024-01'))):
    a, b = mq[m & (mf > 0)], mq[m & (mf == 0)]
    print(f"    QQQ month {nm}: regime on n {len(a)} med {a.median():.2%} hit {(a > 0).mean():.0%} | off n {len(b)} med {b.median():.2%} hit {(b > 0).mean():.0%}")
onoff("TIC regime vs stack", fl, h=20)
overlay("MAIN + QQQ shares while TIC regime on", {'qqq tic': (qq, fl)})

print("\n=== 38: BTC at a 20-day high while QQQ is not -> QQQ 5 sessions ===")
bc = btc.reindex(btc.index.union(ix)).ffill().shift(1).reindex(ix)     # UTC close of the day before the session (known at the US close)
qc = P.px('QQQ').reindex(ix)
raw = (bc >= bc.rolling(20).max()) & (qc < qc.rolling(20).max()); fl = pv(raw); act = hold(fl, 5)
print(f"  signal days {int(raw[ix >= '2020-01'].sum())} (IS {int(raw[IS].sum())}, OOS {int(raw[~IS].sum())}); QQQ held {act[ix >= '2020-04'].mean():.0%} of days")
onoff("BTC breakout, QQQ not vs QQQ", fl, r=qq, h=5)
overlay("MAIN + QQQ shares 5 sessions after BTC-only breakout", {'qqq btc lead': (qq, act)})

print("\n=== 39: KRW and TWD both down 3%+ in 20 days ===")
kr, tw = fredc('DEXKOUS', 7), fredc('DEXTAUS', 7)
x = pd.concat([kr, tw], axis=1).ffill(); raw = (x.iloc[:, 0].pct_change(20, fill_method=None) >= .03) & (x.iloc[:, 1].pct_change(20, fill_method=None) >= .03); fl = pv(raw)
print(f"  on {fl[ix >= '2020-04'].mean():.0%} of days (IS {fl[IS].mean():.0%}, OOS {fl[~IS].mean():.0%})")
print("  episodes: " + ", ".join(episodes(fl[ix >= '2020-01'])))
onoff("Asia FX stress vs SMH", fl, r=smh, h=20); onoff("Asia FX stress vs stack", fl)
gate("39 KRW & TWD -3%/20d -> stack 50%", cut(fl))

print("\n=== 40: JPY and CHF both up 1%+ vs USD in 5 days (FXY, FXF) ===")
fy, ff = P.px('FXY'), P.px('FXF')
raw = (fy.pct_change(5) >= .01) & (ff.pct_change(5) >= .01); fl = pv(raw.reindex(ix).fillna(False))
print(f"  signal days {int(raw[raw.index >= '2020-01'].sum())}; on {fl[ix >= '2020-04'].mean():.0%} of days")
onoff("safe-haven bid vs stack", fl); onoff("safe-haven bid vs QQQ", fl, r=qq)
gate("40 JPY & CHF +1%/5d -> stack 50% for 5 sessions", cut(hold(fl, 5)))
