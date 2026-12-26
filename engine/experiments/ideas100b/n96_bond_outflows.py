"""New idea 96 (engine/reports/new_ideas_2026-12-26.md), 2026-12-26: bond fund outflow streaks -> buy HYG / LQD.
Data: ICI flows (engine/.cache/ici/ici_flows.parquet). Monthly mutual-fund bond_total (2007 ->) is complete; weekly is
gappy (Wayback snapshots), so it is used only where consecutive weeks exist.
Monthly: event = the month a run of negative mutual-fund bond flows reaches k months (k = 2, 3), known 30 days after the
month end (ICI's monthly release lag). Weekly: run of k = 3, 4 consecutive negative weeks (each week present and 7 days
after the previous), known 7 days after the week date (ICI weekly is released the following Wednesday).
Forward 20 sessions: HYG, LQD, and their excess over IEF; control = every 20-session window. Per half (<2020, 2020-23, 2024+)."""
import sys; sys.path.insert(0, 'engine/experiments/ideas100')
import puts as P
exec(open('engine/experiments/ideas100b/evh.py').read())
USE_EOD = True   # EODHD daily history 2005 -> (cached ETF files start 2016-12)
I = pd.read_parquet('engine/.cache/ici/ici_flows.parquet')
I['date'] = pd.to_datetime(I.date)
spy = pxc('SPY'); cal = spy.index
TK = ('HYG', 'LQD')
px = {t: pxc(t).reindex(cal) for t in TK + ('IEF',)}
F = {t: px[t].shift(-20) / px[t] - 1 for t in px}


def table(lbl, ds):
    ds = sorted(set(cal[cal.searchsorted(d)] for d in ds if cal.searchsorted(d) < len(cal) - 21))
    E = pd.DataFrame({'d': ds})
    for t in TK:
        E[t] = F[t].reindex(ds).to_numpy(); E[t + '-IEF'] = (F[t] - F['IEF']).reindex(ds).to_numpy()
    print(f"\n== {lbl}: {len(E)} events")
    for c in ('HYG', 'LQD', 'HYG-IEF', 'LQD-IEF'):
        base = F[c] if '-' not in c else F[c[:3]] - F['IEF']
        for nm, a, b in (('<2020', '2000', '2020'), ('2020-23', '2020', '2024'), ('2024+', '2024', '2030')):
            m = (E.d >= a) & (E.d < b); bb = base[(base.index >= a) & (base.index < b)]
            print("    " + ann(f"{c:7s} {nm:7s}", E.loc[m, c]) + f" | control med {bb.median():+6.2%} hit {(bb > 0).mean():.0%}")
    return E


m = I[(I.freq == 'monthly') & (I.fund == 'mf') & (I.series == 'bond_total')].drop_duplicates('date', keep='last').set_index('date').value.sort_index()
print(f"monthly mf bond_total: {len(m)} months {m.index[0].date()} .. {m.index[-1].date()}")
neg = m < 0
run = neg.groupby((~neg).cumsum()).cumsum()
for k in (2, 3):
    ev = run[run == k].index + pd.offsets.MonthEnd(0) + pd.Timedelta(days=30)
    E = table(f"monthly: {k}th consecutive month of mutual-fund bond outflows", ev)
    print("    dates:", ', '.join(str(x.date()) for x in E.d))
print("monthly coverage by year (months, outflow months):", m.groupby(m.index.year).agg(lambda x: f"{len(x)}/{(x < 0).sum()}").to_dict())
table("monthly: every month inside a run of >= 2 outflow months", run[run >= 2].index + pd.offsets.MonthEnd(0) + pd.Timedelta(days=30))
table("monthly: every month with inflows (comparison)", m[m > 0].index + pd.offsets.MonthEnd(0) + pd.Timedelta(days=30))
w = I[(I.freq == 'weekly') & (I.fund == 'mf') & (I.series == 'bond_total')].drop_duplicates('date', keep='last').set_index('date').value.sort_index()
cons = w.index.to_series().diff().dt.days.eq(7)
print(f"\nweekly mf bond_total: {len(w)} weeks, {int(cons.sum())} with the previous week present")
r, runs = 0, {}
for d, v in w.items():
    r = (r + 1 if cons[d] else 1) if v < 0 else 0
    runs[d] = r
runs = pd.Series(runs)
for k in (3, 4):
    E = table(f"weekly: {k}th consecutive week of mutual-fund bond outflows", runs[runs == k].index + pd.Timedelta(days=7))
    print("    dates:", ', '.join(str(x.date()) for x in E.d))
