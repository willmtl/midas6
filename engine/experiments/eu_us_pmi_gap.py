# List 12 #71: Europe-US manufacturing survey gap -> FEZ, adjusted for EUR/USD. Point-in-time releases from the EODHD
# calendar: EU 'HCOB Manufacturing PMI' (flash and final, latest actual known) and US 'ISM Manufacturing PMI'.
# Signal on each ISM release day (~10:00 ET, after the EU final): gap = EU - US; d = gap - gap at the release 3 months
# earlier. Return from that day's close over the next 21 sessions: FEZ - FXE (currency-hedged Europe) - SPY (the
# equity pair, USD leg removed). Options only if the share/pair effect holds IS 2019-23 and OOS 2024+, ex top events.
# Prints only (runs from a container that mounts only the project folder: python -c "$(cat this)").
import json, os, urllib.parse, numpy as np, pandas as pd
import engine.data as data

def ev(country, start, end, types):
    out = []
    for m in pd.date_range(start, end, freq='MS'):
        q = urllib.parse.urlencode({'api_token': os.environ['EODHD_API_KEY'], 'fmt': 'json', 'country': country, 'limit': 1000,
                                    'from': f'{m:%Y-%m-%d}', 'to': f'{m + pd.offsets.MonthEnd():%Y-%m-%d}'})
        out += [e for e in json.loads(data._get('https://eodhd.com/api/economic-events?' + q)) if e['type'] in types and e['actual'] is not None]
    E = pd.DataFrame(out); E['date'] = pd.to_datetime(E['date']).dt.tz_localize(None)
    return E.sort_values('date')

def px(tk):
    b = data.bars(tk, start='2016-01-01'); b.index = pd.to_datetime(b.index).tz_localize(None).normalize()
    return b.close

eu = ev('EU', '2016-01-01', '2026-12-31', {'HCOB Manufacturing PMI', 'Manufacturing PMI'})
us = ev('US', '2016-01-01', '2026-12-31', {'ISM Manufacturing PMI'})
C = pd.DataFrame({t: px(t) for t in ('FEZ', 'FXE', 'SPY')}).dropna()
rel = (C.FEZ.shift(-21) / C.FEZ - 1) - (C.FXE.shift(-21) / C.FXE - 1) - (C.SPY.shift(-21) / C.SPY - 1)
raw = (C.FEZ.shift(-21) / C.FEZ - 1) - (C.SPY.shift(-21) / C.SPY - 1)
rows = []
for _, r in us.iterrows():
    d = r.date.normalize()
    e = eu[eu.date <= r.date]
    if not len(e): continue
    s = C.index[C.index >= d]
    if not len(s): continue
    rows.append({'date': s[0], 'us': float(r.actual), 'eu': float(e.actual.iloc[-1])})
F = pd.DataFrame(rows).drop_duplicates('date', keep='last').set_index('date')
F['gap'] = F.eu - F.us
F['d'] = F.gap - F.gap.shift(3)
F['rel'] = rel.reindex(F.index) * 100; F['raw'] = raw.reindex(F.index) * 100
F = F.dropna()
F['per'] = np.where(F.index < '2024', 'IS 2019-23', 'OOS 2024+')
out = [f'ISM releases matched: {len(F)} ({F.index.min():%Y-%m}..{F.index.max():%Y-%m}); d = 3-month change in EU-US PMI gap (pts); '
       'returns over 21 sessions in %, rel = FEZ - FXE - SPY (EUR-hedged pair), raw = FEZ - SPY']
for per, g in F.groupby('per'):
    for c in ('rel', 'raw'):
        hi, lo = g[g.d > g.d.quantile(2 / 3)][c], g[g.d < g.d.quantile(1 / 3)][c]
        ls = pd.concat([hi, -lo])
        ex = ls.sort_values().iloc[:-max(1, len(ls) // 10)]
        out.append(f'{per:10s} {c:3s} widening n {len(hi):2d} median {hi.median():+.2f} up {(hi > 0).mean():.0%} | narrowing n {len(lo):2d} median {lo.median():+.2f} '
                   f'up {(lo > 0).mean():.0%} | long-short sum {ls.sum():+6.1f} median {ls.median():+.2f} win {(ls > 0).mean():.0%} ex-top10% {ex.sum():+6.1f} | '
                   f'rank corr(d, r) {g.d.rank().corr(g[c].rank()):+.3f}')
print('\n'.join(out))
print(F.tail(3).round(2).to_string())
