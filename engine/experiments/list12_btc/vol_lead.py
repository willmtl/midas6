# Idea 95: does offshore BTC vol (Deribit DVOL, 30d) lead IBIT listed option pricing?
# IBIT ATM IV at 15:50 ET: expiry nearest 30 calendar days, strike nearest spot, mean of call and put mid IVs (Black-Scholes, r=0).
# DVOL sampled at 15:50 ET from hourly bars (15:00 ET bar close ~ 16:00; use the last bar ending at or before 15:50 ET).
# Tests: (1) same-window beta dIBIT ~ dDVOL; (2) lead: dDVOL(t-1->t) and the IBIT-DVOL gap at t vs dIBIT(t->t+1).
import os, sys, json, time, urllib.request, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from opts import chains, iv
if not os.path.exists('dvol_BTC_1h.parquet'):
    rows, end = [], int(time.time() * 1000)
    while True:
        r = json.load(urllib.request.urlopen(f'https://www.deribit.com/api/v2/public/get_volatility_index_data?currency=BTC&start_timestamp=1730419200000&end_timestamp={end}&resolution=3600', timeout=60))['result']
        rows += r['data']
        if not r.get('continuation'): break
        end = r['continuation']
    H = pd.DataFrame(rows, columns=['t', 'o', 'h', 'l', 'c']).drop_duplicates('t')
    H.index = pd.to_datetime(H.t, unit='ms'); H.sort_index()[['c']].rename(columns={'c': 'dvol'}).to_parquet('dvol_BTC_1h.parquet')
H = pd.read_parquet('dvol_BTC_1h.parquet').dvol / 100
H.index = H.index.tz_localize('UTC').tz_convert('America/New_York') + pd.Timedelta(hours=1)   # bar close time
Y = pd.read_parquet('yf.parquet'); S = Y['IBIT'].Close.dropna()
C = chains('IBIT').reset_index()
rows = []
for d, g in C.groupby('date'):
    if d not in S.index: continue
    s = S[d]; dte = (g.expiration - d).dt.days; g = g[dte >= 7]
    if g.empty: continue
    x = g.expiration.iloc[np.argmin(np.abs((g.expiration - d).dt.days - 30))]; gx = g[g.expiration == x]
    k = gx.strike.iloc[np.argmin(np.abs(gx.strike - s))]; T = (x - d).days / 365
    v = [iv((r.bid + r.ask) / 2, s, k, T, r.right) for r in gx[gx.strike == k].itertuples()]
    t0 = pd.Timestamp(d).tz_localize('America/New_York') + pd.Timedelta(hours=15, minutes=50)
    hv = H[:t0]
    if len(hv) == 0 or t0 - hv.index[-1] > pd.Timedelta(hours=2): continue
    rows.append(dict(date=d, ibit=np.nanmean(v), dvol=hv.iloc[-1]))
D = pd.DataFrame(rows).set_index('date').dropna()
D['d_ibit'], D['d_dvol'] = D.ibit.diff(), D.dvol.diff()
D['gap'] = D.ibit - D.dvol
D['next_d_ibit'] = D.d_ibit.shift(-1)
D = D.dropna()
print(f"days {len(D)} ({D.index.min().date()} -> {D.index.max().date()}); level corr {D.ibit.corr(D.dvol):.2f}; gap median {D.gap.median():+.3f}")
beta = lambda y, x: np.cov(y, x)[0, 1] / np.var(x, ddof=1)
print(f"same window: dIBIT on dDVOL beta {beta(D.d_ibit, D.d_dvol):.2f}, corr {D.d_ibit.corr(D.d_dvol):.2f}")
print(f"lead: next dIBIT on today's dDVOL beta {beta(D.next_d_ibit, D.d_dvol):+.3f}, corr {D.next_d_ibit.corr(D.d_dvol):+.2f}; on gap corr {D.next_d_ibit.corr(D.gap):+.2f}")
for lab, m in (('first half', D.index < D.index[len(D) // 2]), ('second half', D.index >= D.index[len(D) // 2])):
    g = D[m]; q = g.d_dvol.quantile([.2, .8])
    up, dn = g[g.d_dvol >= q[.8]], g[g.d_dvol <= q[.2]]
    print(f"  {lab}: corr {g.next_d_ibit.corr(g.d_dvol):+.2f} | DVOL top-20% up days -> next dIBIT median {up.next_d_ibit.median()*100:+.2f} vol pts (n {len(up)}), "
          f"bottom-20% -> {dn.next_d_ibit.median()*100:+.2f} | other {g[(g.d_dvol > q[.2]) & (g.d_dvol < q[.8])].next_d_ibit.median()*100:+.2f}")
