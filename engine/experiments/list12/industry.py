# List 12 industry-activity ideas that public data can reach (#62 airlines, #64 trucking, #67 hyperscaler capex).
# Share proxy: forward returns of an equal-weight stock basket minus a benchmark; options are priced only if a signal survives.
# Public monthly series are current FRED vintages (revisions ignored) entered with a conservative release lag.
#  #62 BTS air revenue passenger miles (AIRRPMTSID11, SA; month m out ~m+3.5, entry 1st session of m+4) vs CPI airline
#      fares (CUSR0000SETG01, SA). 3-month log changes, z vs trailing 36 months. Basket DAL UAL LUV ALK AAL minus SPY.
#  #64 Cass freight shipments / expenditures (FRGSHPUSM649NCIS, FRGEXPUSM649NCIS, NSA; out ~15th of m+1, entry 1st session
#      on/after the 20th). YoY of shipments and of expenditure per shipment. Basket ODFL SAIA JBHT KNX XPO CHRW ARCB WERN minus XLI.
#  #67 SEC companyfacts capex (OCF - FCF, de-cumulated) of MSFT GOOGL AMZN META; event = last of the four filings for a
#      calendar quarter, entry next open; signal = change in aggregate capex YoY growth. Basket NVDA AVGO ANET AMD MU MRVL minus SMH.
# Output: engine/reports/list12_industry.txt
import io, urllib.request, numpy as np, pandas as pd
import engine.data as D
from engine.experiments.list9.ev import tails
from engine.experiments.mag7_rebound_fundamentals import _cik_map, _get, _extract_reports

def fred(s):
    df = pd.read_csv(io.BytesIO(urllib.request.urlopen(f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={s}', timeout=60).read()))
    return pd.Series(pd.to_numeric(df.iloc[:, 1], errors='coerce').values, index=pd.to_datetime(df.iloc[:, 0])).dropna()

B = {}
def close(tk):
    if tk not in B:
        try: B[tk] = D.bars(tk, start='2004-01-01')
        except Exception: B[tk] = None
    return B[tk]

def basket_fwd(tks, bench, d0, h):
    """Equal-weight basket open(d0) -> close h-1 sessions later, minus bench over the same dates."""
    b = close(bench); i = b.index.searchsorted(d0)
    if i + h - 1 >= len(b): return np.nan
    a, z = b.index[i], b.index[i + h - 1]
    r = [x.close[z] / x.open[a] - 1 for x in map(close, tks) if x is not None and a in x.index and z in x.index]
    return np.mean(r) - (b.close[z] / b.open[a] - 1) if r else np.nan

def report(out, name, ev, tks, bench, groups, is_end):
    """ev: DataFrame indexed by entry date with boolean group columns; one row per month/quarter."""
    for h in (21, 63):
        ev[f'f{h}'] = [basket_fwd(tks, bench, d, h) for d in ev.index]
    out.append(f'\n== {name}: {len(ev)} rows {ev.index.min():%Y-%m}..{ev.index.max():%Y-%m}, IS < {is_end}')
    for g in ['all'] + groups:
        e = ev if g == 'all' else ev[ev[g]]
        for h in (21, 63):
            out.append(f' {g:18s} {h}d ' + tails(e[e.index < is_end][f'f{h}'], 'IS') + ' || ' + tails(e[e.index >= is_end][f'f{h}'], 'OOS'))
    return ev

def entry(month_start, months_after, day=1):
    return pd.Timestamp(month_start) + pd.DateOffset(months=months_after) + pd.Timedelta(days=day - 1)

out = []
# ---- #62 airlines ----
rpm, fare = fred('AIRRPMTSID11'), fred('CUSR0000SETG01')
x = pd.concat([np.log(rpm).diff(3), np.log(fare).diff(3)], axis=1, keys=['dv', 'dp']).dropna()
z = (x - x.rolling(36).mean().shift(1)) / x.rolling(36).std().shift(1)
covid = (x.index >= '2020-01-01') & (x.index < '2022-01-01')
z = z[~covid & (x.index >= '2005-01-01')].dropna()
ev = pd.DataFrame({'vol_up_fare_dn': (z.dv > .5) & (z.dp < -.5), 'vol_dn_fare_up': (z.dv < -.5) & (z.dp > .5),
                   'both_up': (z.dv > .5) & (z.dp > .5), 'vol_up_only': z.dv > .5, 'vol_dn_only': z.dv < -.5,
                   'fare_up_only': z.dp > .5}).set_axis([entry(m, 4) for m in z.index])
air = report(out, '#62 airline traffic vs fares (basket minus SPY)', ev, ['DAL', 'UAL', 'LUV', 'ALK', 'AAL'], 'SPY',
             list(ev.columns), '2018-01-01')

# ---- #64 trucking ----
sh, ex = fred('FRGSHPUSM649NCIS'), fred('FRGEXPUSM649NCIS')
gs, gr = np.log(sh).diff(12), np.log(ex / sh).diff(12)
c = pd.concat([gs, gr], axis=1, keys=['gs', 'gr']).dropna()
ev = pd.DataFrame({'ship_up_rate_dn': (c.gs > 0) & (c.gr < 0), 'ship_dn_rate_up': (c.gs < 0) & (c.gr > 0),
                   'both_up': (c.gs > 0) & (c.gr > 0), 'both_dn': (c.gs < 0) & (c.gr < 0),
                   'ship_up_only': c.gs > 0, 'ship_dn_only': c.gs < 0}).set_axis([entry(m, 1, 20) for m in c.index])
TRUCK = ['ODFL', 'SAIA', 'JBHT', 'KNX', 'XPO', 'CHRW', 'ARCB', 'WERN']
tr = report(out, '#64 Cass shipments vs revenue per shipment (carriers minus XLI)', ev, TRUCK, 'XLI', list(ev.columns), '2022-01-01')
# own-return control: carriers' trailing 21d return minus XLI at entry
tr['own21'] = [-basket_fwd(TRUCK, 'XLI', d - pd.Timedelta(days=31), 21) for d in tr.index]
out.append(' rank corr (signal gr - gs) vs f63: %.2f; own trailing 21d vs f63: %.2f' % (
    pd.Series((c.gr - c.gs).values, index=tr.index).corr(tr.f63, method='spearman'), tr.own21.corr(tr.f63, method='spearman')))

# ---- #67 hyperscaler capex ----
cik, cap = _cik_map(), {}
for tk in ('MSFT', 'GOOGL', 'AMZN', 'META'):
    r = pd.DataFrame(_extract_reports(_get(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{cik[tk]:010d}.json')))
    r = r.dropna(subset=['avail_date', 'operating_cash_flow', 'free_cash_flow'])
    r['q'] = pd.to_datetime(r.period_end).dt.to_period('Q')
    cap[tk] = r.assign(capex=r.operating_cash_flow - r.free_cash_flow, filed=pd.to_datetime(r.avail_date)).drop_duplicates('q').set_index('q')
q = sorted(set.intersection(*[set(v.index) for v in cap.values()]))
agg = pd.DataFrame({'capex': [sum(cap[t].capex[p] for t in cap) for p in q],
                    'filed': [max(cap[t].filed[p] for t in cap) for p in q]}, index=pd.PeriodIndex(q))
agg['yoy'] = np.log(agg.capex).diff(4); agg['accel'] = agg.yoy.diff()
agg = agg.dropna()
ev = pd.DataFrame({'accel_up': agg.accel.values > 0, 'accel_dn': agg.accel.values <= 0,
                   'yoy_gt_25pct': agg.yoy.values > np.log(1.25)}, index=agg.filed + pd.Timedelta(days=1))
hy = report(out, '#67 hyperscaler capex acceleration (suppliers minus SMH)', ev, ['NVDA', 'AVGO', 'ANET', 'AMD', 'MU', 'MRVL'], 'SMH',
            list(ev.columns), '2022-01-01')
out.append(' quarters: ' + ' '.join(f'{p}:{y:+.0%}/{a:+.0%}' for p, y, a in zip(agg.index, np.expm1(agg.yoy), agg.accel)))
hy['bench_sector63'] = [basket_fwd(['SMH'], 'SPY', d, 63) for d in hy.index]
out.append(' SMH minus SPY 63d after events: accel_up ' + tails(hy[hy.accel_up].bench_sector63, '') + ' || accel_dn ' + tails(hy[hy.accel_dn].bench_sector63, ''))
print('\n'.join(out))
