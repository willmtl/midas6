"""New idea 69 (engine/reports/new_ideas_2026-12-26.md), 2026-12-26: Dow Jones Industrial Average additions and deletions,
drift 1-60 sessions after the announcement, both legs buy-only (buy the added name; buy the deleted name as a rebound).
Changes from engine/.cache/dow (Wikipedia). Announcement dates are the S&P Dow Jones Indices press-release dates (hand list,
after the close); entry = close of the next session (lag=2). Mechanical changes (2019 DowDuPont spin-off, 2020 UTX->RTX
merger) are left out. 2026-06-29 (GOOGL for VZ): press date not on file, entry approximated as effective date - 5 sessions.
Returns raw and minus DIA (the Dow ETF). Event study only: about 25 events in 22 years, too few for a sleeve in the main strategy."""
import sys; sys.path.insert(0, 'engine/experiments/ideas100'); import puts as P
exec(open('engine/experiments/ideas100b/evh.py').read())
ANN = {'2004-04-08': '2004-04-01', '2008-02-19': '2008-02-11', '2008-09-22': '2008-09-18', '2009-06-08': '2009-06-01',
       '2012-09-24': '2012-09-14', '2013-09-23': '2013-09-10', '2015-03-19': '2015-03-06', '2018-06-26': '2018-06-19',
       '2020-08-31': '2020-08-24', '2024-02-26': '2024-02-20', '2024-11-08': '2024-11-01'}
SKIP = {'2019-04-02', '2020-04-06'}
ch = pd.read_parquet('engine/.cache/dow/dow_components.parquet'); ch = ch[ch.date >= '2000-01-01']
rows = []
for _, r in ch.iterrows():
    eff = f"{r.date:%Y-%m-%d}"
    if eff in SKIP: continue
    if eff in ANN: d, lag = ANN[eff], 2
    else: d, lag = (pd.Timestamp(eff) - pd.tseries.offsets.BDay(5)).strftime('%Y-%m-%d'), 1
    for leg, tk in (('add', r.ticker_added), ('del', r.ticker_removed)):
        if pd.isna(tk): continue
        tk = {'KFT': 'MDLZ'}.get(tk, tk) if pd.Timestamp(d) > pd.Timestamp('2012-10-01') else tk
        o = evret(tk, d, hs=(1, 5, 20, 60), bm='DIA', lag=lag)
        s = pxc(tk)
        if o is None or s is None or s.index[0] > pd.Timestamp(d) - pd.Timedelta(days=30):
            print(f"  no bars before event: {leg} {tk} {d}"); continue
        o.update(leg=leg, eff=eff); rows.append(o)
E = pd.DataFrame(rows)
pd.set_option('display.width', 250)
print(E[['leg', 'tk', 'd', 't0', 'r5', 'x5', 'x20', 'x60']].to_string(float_format=lambda v: f"{v:+.1%}"))
for leg in ('add', 'del'):
    evtable(f"{leg}: raw and DIA-adjusted return from the close after the announcement", E[E.leg == leg],
            ['r1', 'x5', 'x20', 'x60'])
# announcement-to-effective window (index buying pressure), the classic version
print("\n  check: DIA-adjusted return of added names from the first close after the announcement (tradable) to the effective-date close")
w = []
for _, r in E[E.leg == 'add'].iterrows():
    s, b = pxc(r.tk), pxc('DIA'); a, e = r.t0, pd.Timestamp(r.eff)
    i0 = s.index.searchsorted(r.t0); i1 = s.index.searchsorted(e)
    if i1 < len(s): w.append(dict(d=r.d, x=s.iloc[i1] / s.iloc[i0] - 1 - (b.reindex([s.index[i1]]).iloc[0] / b.reindex([s.index[i0]]).iloc[0] - 1)))
evtable("add, entry -> effective date", pd.DataFrame(w), ['x'])
E.to_csv('/tmp/n69.csv')
