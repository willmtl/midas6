# UNG after winter heating-demand forecast revisions. Forecasts as issued at the time: Open-Meteo previous-runs archive of
# GFS (gfs_seamless, archived from 2021-04), 2 m temperature at lead 1..7 days for 12 gas-heating metros, population
# weighted. Revision on day d = sum over target days d+1..d+6 of HDD(issued on d) - HDD(issued on d-1) (65 F base).
# Day d's last GFS run (18z) lands ~17:30-18:30 ET, so a trade can only start at the next open. Winter sessions Nov-Mar.
# UNG returns: same day (c(d-1)->c(d), partly known intraday), next open->close, next close->close, +5 sessions drift.
# IS winters to 2023-12, OOS 2024+. Output: engine/reports/ung_hdd_revision.txt
import json, time, urllib.error, urllib.request, numpy as np, pandas as pd
import engine.data as D
CITIES = {   # lat, lon, metro population (millions)
    'NYC': (40.71, -74.01, 19.5), 'CHI': (41.88, -87.63, 9.4), 'BOS': (42.36, -71.06, 4.9), 'PHL': (39.95, -75.17, 6.2),
    'DET': (42.33, -83.05, 4.3), 'MSP': (44.98, -93.27, 3.7), 'CMH': (39.96, -83.00, 2.1), 'PIT': (40.44, -80.00, 2.4),
    'DCA': (38.90, -77.04, 6.3), 'ATL': (33.75, -84.39, 6.2), 'DFW': (32.78, -96.80, 7.9), 'MKE': (43.04, -87.91, 1.6)}
V = [f'temperature_2m_previous_day{n}' for n in range(1, 8)]
def fetch(c, y):
    lat, lon, _ = CITIES[c]
    def build():
        u = (f'https://previous-runs-api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&hourly={",".join(V)}'
             f'&models=gfs_seamless&start_date={y}-01-01&end_date={min(pd.Timestamp(f"{y}-12-31"), pd.Timestamp.today() - pd.Timedelta(days=2)).date()}')
        for k in range(6):   # free tier: weighted per-minute limit, 429 means wait a minute
            try: return pd.DataFrame(json.load(urllib.request.urlopen(u, timeout=180))['hourly'])
            except Exception as e:   # also transient SSL EOFs
                if k == 5 or getattr(e, 'code', 429) not in (429, 500, 502, 503): raise
                time.sleep(65)
    return D._cached(f'openmeteo/prev_gfs/{c}_{y}', build, final=y < pd.Timestamp.today().year)
hdd = 0
for c, (_, _, w) in CITIES.items():
    h = pd.concat([fetch(c, y) for y in range(2021, 2027)]).set_index('time'); h.index = pd.to_datetime(h.index)
    d = h.resample('D').mean().where(h.resample('D').count() >= 20)   # daily mean temperature by lead (deg C); target day in UTC
    hdd = hdd + w * np.maximum(0, 65 - (d * 9 / 5 + 32))
hdd = hdd / sum(w for *_, w in CITIES.values())
hdd.columns = range(1, 8)   # hdd[T, n] = forecast for target day T issued n days before
rev = pd.Series({d: sum(hdd.at[d + pd.Timedelta(days=k), k] - hdd.at[d + pd.Timedelta(days=k), k + 1]
                        for k in range(1, 7)) for d in hdd.index[:-7]}, dtype=float).dropna()
b = D.bars('UNG', '2021-01-01'); f = b.adj_close / b.close; c, o = b.adj_close, b.open * f
r = pd.DataFrame({'same': c.pct_change(), 'o2c': c.shift(-1) / o.shift(-1) - 1, 'c2c': c.shift(-1) / c - 1,
                  'drift5': c.shift(-6) / c.shift(-1) - 1})
X = r.join(rev.rename('rev'), how='inner').dropna()
X = X[X.index.month.isin([11, 12, 1, 2, 3])]
X['oos'] = X.index >= '2024-01-01'
out = [f'winter sessions with a revision: {len(X)} (IS {(~X.oos).sum()}, OOS {X.oos.sum()}); revision sd {X.rev.std():.1f} HDD over 6 days, '
       f'|rev| p90 {X.rev.abs().quantile(.9):.1f}', 'rev > 0 = colder forecast = more heating demand (UNG up expected)']
for col in ('same', 'o2c', 'c2c', 'drift5'):
    out.append(f'\n== UNG {col}')
    for o, g in X.groupby('oos'):
        q = pd.qcut(g.rev, 5, labels=False)
        hi, lo = g[col][q == 4], g[col][q == 0]
        beta = np.polyfit(g.rev, g[col], 1)[0]
        corr = g.rev.corr(g[col]); t = corr * ((len(g) - 2) / (1 - corr ** 2)) ** .5
        wk = g.groupby(g.index.to_period('W')).apply(lambda s: (s.rev * s[col]).sum())   # weekly blocks: daily overlaps
        out.append(f'  {"OOS" if o else "IS "} n {len(g)} corr {corr:+.3f} (t {t:+.1f}, weekly-block sign {(wk > 0).mean():.0%} of {len(wk)}) '
                   f'beta {beta * 1e4:+.1f} bp/HDD | colder quintile median {hi.median():+.2%} mean {hi.mean():+.2%} | '
                   f'warmer quintile median {lo.median():+.2%} mean {lo.mean():+.2%} | hi-lo ex top5% |ret| '
                   f'{hi.drop(hi.abs().nlargest(max(1, len(hi) // 20)).index).mean() - lo.drop(lo.abs().nlargest(max(1, len(lo) // 20)).index).mean():+.2%}')
print('\n'.join(out))
open('engine/reports/ung_hdd_revision.txt', 'w').write('\n'.join(out) + '\n')
