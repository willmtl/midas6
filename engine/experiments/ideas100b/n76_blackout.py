"""New idea 76 (engine/reports/new_ideas_2026-12-26.md), 2026-12-26: Fed speech blackout window. FOMC decision days from
engine/.cache/econ/us_events_2020_2026.parquet ('Fed Interest Rate Decision'); the blackout runs from the second Saturday before
the meeting's first day (decision day - 1) through the decision day. Calendar known in advance, so no lag. Splits the blackout
into its body (blackout minus the decision day and the day before: the known pre-FOMC drift) and the last two days.
QQQ and the main strategy's stack stream per session inside vs outside, per half; then gates (stack 50% inside the blackout
body, and stack 50% outside it)."""
exec(open('engine/experiments/ideas100b/mixh.py').read())
exec(open('engine/experiments/ideas100b/xh.py').read())
exec(open('engine/experiments/ideas100b/evh.py').read())
w0 = main()
EC = pd.read_parquet('engine/.cache/econ/us_events_2020_2026.parquet')
F = pd.DatetimeIndex(pd.to_datetime(EC[EC.type == 'Fed Interest Rate Decision'].date).dt.tz_localize(None).dt.normalize().unique()).sort_values()
print(f"decision days: {len(F)} ({F[0].date()} .. {F[-1].date()}): " + " ".join(d.strftime('%y%m%d') for d in F))
body, last2, dd = (pd.Series(False, index=ix) for _ in range(3))
for d in F:
    first = d - pd.Timedelta(days=1)
    sat = first - pd.Timedelta(days=(first.weekday() - 5) % 7 or 7) - pd.Timedelta(days=7)
    i_d = ix.searchsorted(d)
    if i_d < 1 or i_d >= len(ix) or ix[i_d] != d: continue      # ix starts 2020-03-03; skips Sunday emergency cut
    m = (ix >= sat) & (ix < ix[i_d - 1]); body[m] = True
    last2.iloc[i_d - 1] = True; dd.iloc[i_d] = True
print(f"sessions: blackout body {int(body.sum())}, day before decision {int(last2.sum())}, decision day {int(dd.sum())}, of {len(ix)}")
qd = P.px('QQQ').pct_change().reindex(ix)
def tab(lbl, r):
    print(f"  {lbl} per session (bp): ")
    for nm, m in (('IS 2020-23', IS), ('OOS 2024+', ~IS)):
        out = []
        for k, fl in (('body', body), ('day before', last2), ('decision', dd), ('outside', ~(body | last2 | dd))):
            z = r[m & fl].dropna()
            zt = z.drop(z.abs().nlargest(5).index) if len(z) > 20 else z
            out.append(f"{k} n {len(z)} med {z.median() * 1e4:5.1f} mean {z.mean() * 1e4:5.1f} hit {(z > 0).mean():.0%} (mean ex 5 largest |r| {zt.mean() * 1e4:5.1f})")
        print(f"    {nm}: " + " | ".join(out))
tab("QQQ", qd); tab("stack stream", G0)
# whole-window returns per meeting (body only): QQQ and stack, per half
rw = []
for d in F:
    m = body & (ix <= d) & (ix >= d - pd.Timedelta(days=20))
    if m.sum(): rw.append((d, (1 + qd[m]).prod() - 1, (1 + G0[m]).prod() - 1))
RW = pd.DataFrame(rw, columns=['d', 'q', 's'])
evtable("blackout body, compounded per meeting", RW, ['q', 's'])
onoff("blackout body vs stack", body.astype(float), h=1)
gate("76a stack 50% inside the blackout body", pd.Series(np.where(body, .5, 1.0), index=ix))
gate("76b stack 50% outside the blackout (body + last 2 days)", pd.Series(np.where(body | last2 | dd, 1.0, .5), index=ix))
