"""New idea 95 (engine/reports/new_ideas_2026-12-26.md), 2026-12-26: container freight rate spikes -> retailers (XRT) avoid,
shippers buy-only. Drewry WCI / Freightos FBX history is not free, so two free proxies:
  (a) FRED PCU483111483111, PPI deep sea freight transportation (monthly since 1988), known ~45 days after the month
      (PPI release mid-month + margin). Spike = 3-month change in the top quintile of its 2006-2019 distribution.
  (b) BDRY (Breakwave dry bulk shipping ETF, daily 2018 ->) 20-session return in its top decile (expanding, lagged).
Forward 20 sessions after the first day the spike is known (one event per 60 sessions): XRT - SPY, ZIM / MATX (shippers,
where history exists), SPY. Per half (<2020, 2020-23, 2024+)."""
import sys; sys.path.insert(0, 'engine/experiments/ideas100')
import puts as P
exec(open('engine/experiments/ideas100b/evh.py').read())
USE_EOD = True   # EODHD daily history 2005 -> (cached ETF files start 2016-12)
ppi = pd.read_csv('engine/.cache/fred/PCU483111483111.csv', index_col=0, parse_dates=True).iloc[:, 0]
ppi = pd.to_numeric(ppi, errors='coerce').dropna()
c3 = ppi.pct_change(3); c3.index = c3.index + pd.offsets.MonthEnd(0) + pd.Timedelta(days=45)
thr = c3[(c3.index >= '2006-06-01') & (c3.index < '2020-01-01')].quantile(.8)
print(f"PPI deep sea freight 3m change: top-quintile cut (2006-19) {thr:+.2%}; months above: {(c3 > thr).sum()} of {len(c3)}")
spy = pxc('SPY'); cal = spy.index


def events(flag, gap=60):
    out, last = [], None
    for d in flag[flag].index:
        i = cal.searchsorted(d)
        if i >= len(cal): continue
        if last is None or i - last >= gap: out.append(cal[i]); last = i
    return out


def study(lbl, ds):
    rows = []
    for d in ds:
        o = {'d': d}
        for tk in ('XRT', 'ZIM', 'MATX', 'SPY'):
            e = evret(tk, d, hs=(20,), bm='SPY', lag=1)
            o[tk] = (e or {}).get('x20' if tk != 'SPY' else 'r20', np.nan)
        rows.append(o)
    E = pd.DataFrame(rows)
    print(f"\n== {lbl}: {len(E)} events: {', '.join(str(x.date()) for x in E.d)}")
    for c in ('XRT', 'ZIM', 'MATX', 'SPY'):
        for nm, m in (('<2020', E.d < '2020'), ('2020-23', (E.d >= '2020') & (E.d < '2024')), ('2024+', E.d >= '2024')):
            print("    " + ann(f"{c:4s}{'-SPY' if c != 'SPY' else '    '} 20d {nm:8s}", E.loc[m, c]))
    return E


study('a. PPI deep sea freight 3m change top quintile', events(c3 > thr))
# control: XRT - SPY over every 20-session window
x = pxc('XRT').reindex(cal); xr = (x.shift(-20) / x - 1) - (spy.shift(-20) / spy - 1)
for nm, a, b in (('<2020', '2006-07', '2020'), ('2020-23', '2020', '2024'), ('2024+', '2024', '2030')):
    print("    " + ann(f"control XRT-SPY 20d all days {nm}", xr[(xr.index >= a) & (xr.index < b)]))
b = pd.read_parquet('engine/.cache/econ/BDRY_eod.parquet'); b = b.set_index(pd.to_datetime(b.date))['adjusted_close'].astype(float)
r20 = b.pct_change(20)
q = r20.expanding(250).quantile(.9).shift(1)
study('b. BDRY 20-session return above its expanding 90th percentile (known at the close)', events(r20 > q))
