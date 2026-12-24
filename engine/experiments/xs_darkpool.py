"""FINRA OTC transparency weekly data (free API api.finra.org otcMarket/weeklySummary, NMS Tier 1, history from 2021-12):
ATS_W_SMBL = dark-pool (ATS) shares per stock per week, OTC_W_SMBL = non-ATS OTC shares (mostly wholesaler retail
internalisation). Tier 1 weeks are published ~2 weeks late, so a week counts from weekStart + 18 days. Signals per stock at
month end over the last 4 known weeks: ATS share of volume (Buti, Rindi & Werner 2017 JFE: dark-pool activity rises with
informed/liquid trading), ATS abnormal volume (4 weeks / prior 26, "dark pool accumulation"), change in ATS share, retail
OTC share and its change. Top 500 by dollar volume (xs_cgo.py loader and quintile sort), next-month returns 2022+.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/xs_darkpool.py"""
import json
import os
import urllib.request
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.auditor_scan import prices

TOP, D = 500, 0.7


def members(year):   # same as volume_batch.py
    for day in range(2, 12):
        g = data._polygon(f"/v2/aggs/grouped/locale/us/market/stocks/{year}-01-{day:02d}", adjusted="false")
        if g:
            break
    g = [r for r in g if r['T'].isalpha() and r['c'] >= 5]
    return [r['T'] for r in sorted(g, key=lambda r: -r['c'] * r['v'])[:TOP]]


cols = {}
for y in range(2021, 2027):
    for tk in members(y):
        try:
            b = prices(tk, y - 1)
        except Exception:
            continue
        b = b[b.index < f'{y + 1}-02-01']   # + January: next-month return of names that leave the universe
        if len(b) < 260 or b.index[-1] < pd.Timestamp(f'{y}-01-31'):
            continue
        for k, s in (('c', b.adj_close), ('v', b.volume)):   # shares as reported, like FINRA
            cols.setdefault(k, {}).setdefault(tk, []).append(s)
        cols.setdefault('live', {}).setdefault(tk, []).append(pd.Series(True, b[f'{y}':f'{y}'].index))   # member in year y only
P = {k: pd.DataFrame({tk: pd.concat(v).groupby(level=0).last() for tk, v in d.items()}).sort_index() for k, d in cols.items()}
c = P["c"]["2020":]
live = P['live'].reindex(c.index).fillna(False).astype(bool)
r = c.pct_change(fill_method=None)
spy = data.bars('SPY', '2016-01-01').adj_close.pct_change().reindex(c.index)
rm = r.where(live).mean(1)
mon = c.index.to_period('M')



def week(typ, w):
    fn = f'engine/.cache/finra/{typ}_{w:%Y-%m-%d}.json'
    if not os.path.exists(fn):
        rows = []
        while True:
            q = {"limit": 5000, "offset": len(rows), "fields": ["issueSymbolIdentifier", "totalWeeklyShareQuantity"],
                 "compareFilters": [{"compareType": "EQUAL", "fieldName": k, "fieldValue": v} for k, v in
                                    (("summaryTypeCode", typ), ("tierIdentifier", "T1"), ("weekStartDate", f'{w:%Y-%m-%d}'))]}
            rq = urllib.request.Request("https://api.finra.org/data/group/otcMarket/name/weeklySummary", json.dumps(q).encode(),
                                        {"Content-Type": "application/json", "Accept": "application/json"})
            b = urllib.request.urlopen(rq, timeout=120).read()
            got = json.loads(b) if b.strip() else []
            rows += got
            if len(got) < 5000:
                break
        os.makedirs('engine/.cache/finra', exist_ok=True)
        if not rows:   # week not published yet: don't cache an empty file forever
            return pd.Series(dtype=float)
        _tmp = str(fn) + ".tmp"
        json.dump(rows, open(_tmp, 'w'))
        os.replace(_tmp, fn)
    return pd.Series({r['issueSymbolIdentifier']: r['totalWeeklyShareQuantity'] for r in json.load(open(fn))}, dtype=float)


W = pd.date_range('2021-12-06', pd.Timestamp.today() - pd.Timedelta(days=18), freq='W-MON')
A = pd.DataFrame({w + pd.Timedelta(days=18): week('ATS_W_SMBL', w) for w in W}).T
O = pd.DataFrame({w + pd.Timedelta(days=18): week('OTC_W_SMBL', w) for w in W}).T
print(f"FINRA weeks {len(W)} ({W[0].date()}..{W[-1].date()}), ATS names/week {A.notna().sum(1).median():.0f}", flush=True)
lc = np.log(c).resample('ME').last()
lc.index = lc.index.to_period('M')
dv = P['v'].reindex(c.index)
wk = lambda X: X.reindex(columns=c.columns).sort_index()
A, O = wk(A), wk(O)
vw = dv.resample('W-FRI').sum()   # exchange + OTC consolidated weekly shares, by Friday
vw.index = vw.index + pd.Timedelta(days=14)   # Fri + 14 = Mon + 18: same week as FINRA's weekStart (Mon) + 18 days
vw = vw.reindex(A.index, method='nearest', tolerance=pd.Timedelta(days=3))
m4 = lambda X: X.rolling(4, min_periods=3).sum()
ats, ret = m4(A) / m4(vw), m4(O) / m4(vw)
abn = m4(A) / A.rolling(26, min_periods=20).sum().shift(4) * 26 / 4
mo = lambda X: X.resample('ME').last().pipe(lambda z: z.set_axis(z.index.to_period('M')))
SIGS = {'ATS (dark pool) share of volume': mo(ats), 'ATS abnormal volume (4w / prior 26w)': mo(abn),
        'change in ATS share (vs 3 months ago)': mo(ats) - mo(ats).shift(3), 'retail OTC share of volume': mo(ret),
        'change in retail OTC share': mo(ret) - mo(ret).shift(3), '12-2 momentum (control)': lc.shift(1) - lc.shift(12)}
for k in list(SIGS)[:5]:
    print(f"{k}: median {SIGS[k].stack().median():.3f}")
nxt = (1 + r).groupby(mon).prod() - 1
if c.index[-1] != c.index[-1] + pd.offsets.BMonthEnd(0):   # partial last month (data ends mid-month): no next-month return
    nxt = nxt.iloc[:-1]
nxt = nxt.shift(-1).where(live.groupby(mon).last())   # members at formation: leavers and mid-month delistings keep their return to the last close
alive = live.groupby(mon).last()
print("Q1 = low signal; mean next-month return %  [2022+ | 2022-2023 | 2024+]")
for lab, sig in SIGS.items():
    sig = sig.where(alive)
    q = sig.rank(axis=1, pct=True).mul(5).clip(upper=4.999).floordiv(1)
    Q = pd.DataFrame({k: nxt.where(q == k).mean(1) for k in range(5)}).dropna()
    Q = Q.loc['2022-02':]
    ew = nxt.where(sig.notna()).mean(1).reindex(Q.index)
    Q.index = Q.index.to_timestamp()
    ew.index = Q.index
    print(f"{lab}: n months {len(Q)}  quintiles " + ' '.join(f"{Q[k].mean() * 100:+.2f}" for k in range(5)))
    for bl, x in (('Q1-Q5', Q[0] - Q[4]), ('Q1-EW', Q[0] - ew), ('Q5-EW', Q[4] - ew)):
        print(f"  {bl}  " + ' | '.join(f"{s.mean() * 100:+.2f}% t {s.mean() / s.std() * len(s) ** .5:+.1f}" for s in (x, x[:'2023'], x['2024':])))
