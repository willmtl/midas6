# List 12 #75: Mexico shipment data vs recent EWW returns. EODHD calendar MX 'Auto Exports' and 'Industrial Production'
# (INEGI, released ~06:00 CT, before the US open). Surprise = actual - estimate (sign; rows without an estimate use
# actual - previous). Divergence rule: long EWW when the surprise is positive but EWW fell over the previous 21
# sessions, short when negative after a rise; entry at the release day's US open, exit after 5 / 21 sessions.
# Peso-only control: the same divergence rule with the sign of the peso's previous-21-session move (EODHD
# USDMXN.FOREX close) in place of the data surprise, on every release day. Options only if the data rule beats the
# peso rule IS 2019-23 and OOS 2024+, ex top events. Prints only.
import json, os, urllib.parse, numpy as np, pandas as pd
import engine.data as data

def ev(country, start, end, types):
    out = []
    for m in pd.date_range(start, end, freq='MS'):
        q = urllib.parse.urlencode({'api_token': os.environ['EODHD_API_KEY'], 'fmt': 'json', 'country': country, 'limit': 1000,
                                    'from': f'{m:%Y-%m-%d}', 'to': f'{m + pd.offsets.MonthEnd():%Y-%m-%d}'})
        out += [e for e in json.loads(data._get('https://eodhd.com/api/economic-events?' + q)) if e['type'] in types and e['actual'] is not None]
    E = pd.DataFrame(out); E['date'] = pd.to_datetime(E['date']).dt.tz_localize(None).dt.normalize()
    return E

E = ev('MX', '2019-01-01', '2026-12-31', {'Auto Exports', 'Industrial Production'})
E = E.drop_duplicates(['date', 'type', 'comparison'] if 'comparison' in E else ['date', 'type'])
base = E.estimate.where(E.estimate.notna(), E.previous).astype(float)
E['surp'] = np.sign(E.actual.astype(float) - base)
b = data.bars('EWW', start='2018-06-01'); b.index = pd.to_datetime(b.index).tz_localize(None).normalize()
fx = pd.DataFrame(json.loads(data._get('https://eodhd.com/api/eod/USDMXN.FOREX?fmt=json&from=2018-06-01&api_token=' + os.environ['EODHD_API_KEY'])))
fx = pd.Series(fx.close.values, pd.to_datetime(fx.date))
o, c, idx = b.open, b.close, b.index
rows = []
for _, r in E.iterrows():
    i = idx.searchsorted(r.date)
    if i < 22 or i + 21 >= len(idx): continue
    past = c.iloc[i - 1] / c.iloc[i - 22] - 1
    peso = -(fx.asof(idx[i - 1]) / fx.asof(idx[i - 22]) - 1)   # + = peso stronger
    rows.append({'date': idx[i], 'type': r.type, 'surp': r.surp, 'past': past * 100, 'peso': peso * 100,
                 'f5': (c.iloc[i + 4] / o.iloc[i] - 1) * 100, 'f21': (c.iloc[i + 20] / o.iloc[i] - 1) * 100})
F = pd.DataFrame(rows).sort_values('date').reset_index(drop=True)   # several releases share a date: keep a plain index
F['per'] = np.where(F.date < '2024', 'IS 2019-23', 'OOS 2024+')
F['rev'] = -np.sign(F.past)   # reversal-only control: fade the last 21 sessions on the same release days
out = [f'MX releases matched: {len(F)} ({F.date.min():%Y-%m}..{F.date.max():%Y-%m}) by type {F.groupby("type").size().to_dict()}; EWW % from the release-day open',
       'divergent = signal sign opposite to the 21d EWW move; "1/month" keeps the first such release per month (less overlap)']
for per, g in F.groupby('per'):
    for name, sig in (('data surprise', g.surp), ('peso 21d', np.sign(g.peso)), ('reversal only', g.rev)):
        div = g[(sig != 0) & (np.sign(sig) != np.sign(g.past))]
        for h in ('f5', 'f21'):
            for tag, d in (('all', div), ('1/month', div.groupby(div.date.dt.to_period('M')).head(1))):
                pnl = np.sign(sig[d.index]) * d[h]
                ex = pnl.sort_values().iloc[:-max(1, len(pnl) // 10)]
                out.append(f'{per:10s} {name:13s} {h:3s} {tag:7s} n {len(d):3d} rule sum {pnl.sum():+7.1f} median {pnl.median():+.2f} '
                           f'win {(pnl > 0).mean():.0%} ex-top10% {ex.sum():+7.1f}')
print('\n'.join(out))
