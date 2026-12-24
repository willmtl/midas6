# List 12 #72: divergent ECB vs Fed rate-path surprises -> FXE, only beyond what the euro already did.
# Decision days: EODHD calendar EU 'ECB Interest Rate Decision' / 'Deposit Facility Rate' and US 'Fed Interest Rate
# Decision'. Rate path proxy = 2y yields: US EODHD US2Y.GBOND, euro area ECB AAA curve 2y (data-api.ecb.europa.eu, end of day
# CET, so a 14:00 ET FOMC shows up in the next day's euro print). Window w = close before the decision -> close of the
# day after: div = dUS2y - dEA2y (bp, + = dollar rates up vs euro). Already done = FXE return over w. Residual =
# div minus its IS fit on that FXE move. Follow-through = FXE from the close of the day after over the next 5 / 10
# sessions. Options only if the residual predicts it IS 2019-23 and OOS 2024+. Prints only.
import io, json, os, urllib.parse, numpy as np, pandas as pd
import engine.data as data

def ev(country, start, end, match):
    out = []
    for m in pd.date_range(start, end, freq='MS'):
        q = urllib.parse.urlencode({'api_token': os.environ['EODHD_API_KEY'], 'fmt': 'json', 'country': country, 'limit': 1000,
                                    'from': f'{m:%Y-%m-%d}', 'to': f'{m + pd.offsets.MonthEnd():%Y-%m-%d}'})
        out += [e['date'][:10] for e in json.loads(data._get('https://eodhd.com/api/economic-events?' + q)) if match(e['type'])]
    return pd.DatetimeIndex(sorted(set(out)))

ecb = ev('EU', '2019-01-01', '2026-12-31', lambda t: t in ('ECB Interest Rate Decision', 'Deposit Facility Rate'))
fed = ev('US', '2019-01-01', '2026-12-31', lambda t: t == 'Fed Interest Rate Decision')
ea = pd.read_csv(io.BytesIO(data._get('https://data-api.ecb.europa.eu/service/data/YC/B.U2.EUR.4F.G_N_A.SV_C_YM.SR_2Y?format=csvdata&startPeriod=2018-06-01')))
ea = pd.Series(ea.OBS_VALUE.values, pd.to_datetime(ea.TIME_PERIOD))
us = pd.DataFrame(json.loads(data._get('https://eodhd.com/api/eod/US2Y.GBOND?fmt=json&from=2018-06-01&api_token=' + os.environ['EODHD_API_KEY'])))
us = pd.Series(us.close.values, pd.to_datetime(us.date))   # FRED DGS2 times out from the backend container
b = data.bars('FXE', start='2018-06-01'); b.index = pd.to_datetime(b.index).tz_localize(None).normalize()
c = b.close
idx = c.index
rows = []
for kind, days in (('ECB', ecb), ('FOMC', fed)):
    for d in days:
        i = idx.searchsorted(d)
        if i < 1 or i + 11 >= len(idx): continue
        d0, d1 = idx[i - 1], idx[i + 1]
        u = us.asof(d1) - us.asof(d0); e = ea.asof(d1) - ea.asof(d0)
        rows.append({'date': idx[i], 'kind': kind, 'div': (u - e) * 100, 'fxe_w': (c[d1] / c[d0] - 1) * 100,
                     'f5': (c.iloc[i + 6] / c[d1] - 1) * 100, 'f10': (c.iloc[i + 11] / c[d1] - 1) * 100})
F = pd.DataFrame(rows).dropna().set_index('date').sort_index()
F['per'] = np.where(F.index < '2024', 'IS 2019-23', 'OOS 2024+')
IS = F[F.per == 'IS 2019-23']
beta = np.polyfit(IS.fxe_w, IS['div'], 1)
F['res'] = F['div'] - np.polyval(beta, F.fxe_w)
out = [f'decisions: {len(F)} (ECB {sum(F.kind == "ECB")}, FOMC {sum(F.kind == "FOMC")}), {F.index.min():%Y-%m}..{F.index.max():%Y-%m}; '
       f'div bp (+ = US 2y up vs EA 2y), FXE % ; IS fit div = {beta[0]:+.2f} * fxe_w {beta[1]:+.2f}; rank corr(div, fxe_w) all {F["div"].rank().corr(F.fxe_w.rank()):+.2f}']
for per, g in F.groupby('per'):
    for s in ('div', 'res'):
        q = g[s].abs().quantile(0.5)
        big = g[g[s].abs() > q]
        for h in ('f5', 'f10'):
            pnl = -np.sign(big[s]) * big[h]   # dollar rates up vs euro -> short FXE
            ex = pnl.sort_values().iloc[:-max(1, len(pnl) // 10)]
            out.append(f'{per:10s} signal {s:3s} {h:3s} |sig|>{q:4.1f} n {len(big):3d} rule sum {pnl.sum():+6.2f} median {pnl.median():+.2f} win {(pnl > 0).mean():.0%} '
                       f'ex-top10% {ex.sum():+6.2f} | rank corr(sig, fwd) all {g[s].rank().corr(g[h].rank()):+.3f}')
print('\n'.join(out))
