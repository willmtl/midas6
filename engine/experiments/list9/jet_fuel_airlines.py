# Airline downside after a jump in the jet-fuel premium over crude (List 9 #3). EIA daily spot EER_EPJK_PF4_RGC_DPG (Gulf Coast
# jet, $/gal = FRED DJFUELUSGULF) and RWTC (WTI Cushing, $/bbl). Crack = jet x 42 - WTI. Signal: 10-session change in the crack >= 2 sd of its trailing
# 250-session 10-day changes; crude-only signal: WTI 10-session % change >= 2 sd. One event per 21 sessions. Entry at
# the open 2 sessions after the print date (FRED/EIA spot lands a day late). Forward 5/21/42 sessions minus SPY, per
# airline and for baskets: unhedged (UAL AAL JBLU; disclosed little/no fuel hedging) and hedged-ish (LUV ALK DAL).
# Output: engine/reports/jet_fuel_airlines.txt
import json, urllib.request, numpy as np, pandas as pd
import engine.data as D
from engine.experiments.list9.ev import bars, fwd, tails
def eia(s):   # EIA API v2 daily spot (FRED copies time out); cached monthly
    def build():
        d = json.load(urllib.request.urlopen(f'https://api.eia.gov/v2/seriesid/PET.{s}.D?api_key=DEMO_KEY&length=5000', timeout=60))['response']['data']
        return pd.DataFrame({'period': pd.to_datetime([r['period'] for r in d]), 'v': [float(r['value']) for r in d]})
    return D._cached(f'eia/{s}_{D._today():%Y%m}', build).set_index('period').v.sort_index()
jet, wti = eia('EER_EPJK_PF4_RGC_DPG'), eia('RWTC')
x = pd.concat([jet, wti], axis=1).dropna(); x.columns = ['jet', 'wti']; x = x[x.index >= '2014-01-01']
x['crack'] = x.jet * 42 - x.wti
def events(s):
    z = s / s.rolling(250).std().shift(10)
    out, last = [], None
    for d, v in z.items():
        if v >= 2 and (last is None or (x.index.get_loc(d) - x.index.get_loc(last)) > 21): out.append(d); last = d
    return out
EV = {'crack': events(x.crack.diff(10)), 'crude': events(x.wti.pct_change(10).where(x.wti > 5))}
TK = {'UAL': 'u', 'AAL': 'u', 'JBLU': 'u', 'LUV': 'h', 'ALK': 'h', 'DAL': 'h', 'JETS': 'e'}
B = {t: bars(t) for t in TK}
out = [f'events: crack {len(EV["crack"])}, crude {len(EV["crude"])}, both within 10 sessions '
       f'{sum(any(abs((a - b).days) <= 14 for b in EV["crude"]) for a in EV["crack"])}']
rows = []
for sig, ds in EV.items():
    for d in ds:
        for t, grp in TK.items():
            b = B[t]
            if b is None: continue
            k = b.index.searchsorted(d) + 2
            if k >= len(b): continue
            rows.append(dict(sig=sig, d=d, t=t, grp=grp, **{f'f{h}': fwd(b, k, h) for h in (5, 21, 42)}))
R = pd.DataFrame(rows); R.to_csv('engine/reports/jet_fuel_airlines_rows.csv', index=False)
for sig in EV:
    out.append(f'\n== {sig} signal: event dates ' + ' '.join(f'{d:%Y-%m}' for d in EV[sig]))
    for grp, lab in (('u', 'unhedged UAL/AAL/JBLU'), ('h', 'hedged LUV/ALK/DAL'), ('e', 'JETS ETF')):
        g = R[(R.sig == sig) & (R.grp == grp)].groupby('d')[['f5', 'f21', 'f42']].mean()   # one row per event
        out.append(f' {lab}')
        for h in (5, 21, 42):
            out.append('  ' + tails(g[f'f{h}'], f'{h:2d}d all') + ' || ' + tails(g[g.index < '2024'][f'f{h}'], 'IS') + ' || '
                       + tails(g[g.index >= '2024'][f'f{h}'], 'OOS'))
    g = R[(R.sig == sig) & (R.grp == 'u')].groupby('d').f21.mean()
    out.append('  unhedged 21d by event: ' + ' '.join(f'{d:%y%m%d} {v:+.1%}' for d, v in g.items()))
# baseline: all non-event 21d windows, unhedged basket
u = pd.concat({t: B[t].close for t in ('UAL', 'AAL', 'JBLU')}, axis=1).dropna(); s = D.bars('SPY', start='2015-01-01').close
base = (u.pct_change(21).shift(-21).mean(1) - s.pct_change(21).shift(-21)).dropna()
out.append('\nbaseline unhedged 21d minus SPY, every day: ' + tails(base, 'all') + ' || ex-2020 ' + tails(base[base.index.year != 2020], ''))
print('\n'.join(out)); open('engine/reports/jet_fuel_airlines.txt', 'w').write('\n'.join(out) + '\n')
