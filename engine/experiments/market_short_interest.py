"""Share of the US market sold short, market-cap weighted (user idea): sum(short shares x price) / sum(market cap)
over the liquid universe (close >= $5, 20-session dollar volume >= $5M, previous session). Short interest = FINRA
consolidated short interest (free API, twice a month since 2017-12, cached finra/short_interest/<settlement date>),
usable 8 business days after settlement (FINRA publishes ~7 later). Shares outstanding = SEC dei (as _mcap).
Also the equal-weight median short % of shares. Each -> 252-day z -> dip + stress rule as market_borrow_stress
(z > IS 80th pct, ETF past 20 sessions < IS 33rd pct, hold 20, no overlap, 2 bp a side) on IWM / QQQ / SPY,
300-draw circular-shift placebo, z quintiles vs next 20 sessions, and corr with the IBorrowDesk stress z.
  deck-stack exec backend -- timeout 4h python -W ignore -m engine.experiments.market_short_interest"""
import json, time, urllib.request, numpy as np, pandas as pd
from pathlib import Path
import engine.data as D
from engine.experiments.short_squeeze_warn import shares_out, cik_of

API = 'https://api.finra.org/data/group/otcMarket/name/consolidatedShortInterest'
def finra(d):
    def build():
        rows, off = [], 0
        while True:
            q = json.dumps({'limit': 5000, 'offset': off, 'fields': ['symbolCode', 'currentShortPositionQuantity'],
                            'compareFilters': [{'compareType': 'EQUAL', 'fieldName': 'settlementDate', 'fieldValue': d}]}).encode()
            for k in range(5):
                try:
                    r = json.load(urllib.request.urlopen(urllib.request.Request(API, q, {'Content-Type': 'application/json', 'Accept': 'application/json'}), timeout=120)); break
                except Exception:
                    if k == 4: raise
                    time.sleep(3 ** k)
            rows += r; off += 5000
            if len(r) < 5000: break
        return pd.DataFrame(rows, columns=['symbolCode', 'currentShortPositionQuantity'])
    return D._cached(f'finra/short_interest/{d}', build)
P = json.load(urllib.request.urlopen(urllib.request.Request(API.replace('/data/', '/partitions/'), headers={'Accept': 'application/json'}), timeout=60))
dates = sorted(p['partitions'][0] for p in P['availablePartitions'])
print('settlement dates', len(dates), dates[0], dates[-1], flush=True)
SI = pd.concat([finra(d).assign(date=pd.Timestamp(d)) for d in dates])
SI = SI.groupby(['date', 'symbolCode']).currentShortPositionQuantity.sum().unstack().astype(float)
SI.index = SI.index + pd.offsets.BDay(8)

G = sorted(p.stem for p in Path('engine/.cache/grouped').glob('*.parquet'))
g = pd.concat([pd.read_parquet(f'engine/.cache/grouped/{d}.parquet', columns=['ticker', 'open', 'close', 'volume']).assign(date=pd.Timestamp(d)) for d in G])
C = g.pivot_table(index='date', columns='ticker', values='close').astype(float)
O = g.pivot_table(index='date', columns='ticker', values='open').astype(float)
DV = (C * g.pivot_table(index='date', columns='ticker', values='volume')).rolling(20, 10).mean()
U = ((C >= 5) & (DV >= 5e6)).shift(1) == True
cols = sorted(set(C.columns) & set(SI.columns))
S_ = SI.reindex(columns=cols); S_ = S_.reindex(S_.index.union(C.index)).ffill(limit=12).reindex(C.index)
U = U[cols] & S_.notna()
cmap = json.load(open('engine/.cache/sec_ticker_cik.json'))
SH = {}
for n, t in enumerate(U.columns[U.any()]):
    if n % 1000 == 0: print('shares', n, len(SH), flush=True)
    try:
        c = cik_of(t, cmap)
        v = shares_out(c) if c else None
    except Exception: v = None
    if v is not None and len(v): SH[t] = v.set_axis(v.index + pd.Timedelta(days=10))
SO = pd.DataFrame({t: v[~v.index.duplicated()].reindex(v.index.union(C.index)).ffill().reindex(C.index) for t, v in SH.items()}).reindex(columns=cols).astype(float)
px = C.shift(1)[cols]
MC = (SO * px).astype(float).where(lambda x: (x >= 5e7) & (x <= 5e12)).where(U)
SP = (S_ * px).where(MC.notna())
pct = (S_ / SO).where(MC.notna() & (S_ / SO < 1))   # >100% short = stale share count or reused ticker
X = pd.DataFrame({'cap-weighted % shorted': SP.where(pct.notna()).sum(1) / MC.where(pct.notna()).sum(1),
                  'median % shorted (equal weight)': pct.median(1), 'names': pct.notna().sum(1)})
X = X[X.names >= 300]
ibd = pd.read_csv('engine/reports/market_borrow_stress_rows.csv', index_col=0, parse_dates=True).htb
X['IBorrowDesk htb share'] = ibd.reindex(X.index)
X.to_csv('engine/reports/market_short_interest_rows.csv')
V = X.drop(columns='names')
Z = ((V - V.rolling(252, 120).mean().shift(1)) / V.rolling(252, 120).std().shift(1)).dropna(subset=['cap-weighted % shorted'])
idx = Z.index; IS = idx < '2024-01-01'; n = len(idx)
def trades(sig, Ox, Cx, h=20):
    out, i = [], 0
    while i < n - h - 1:
        if sig[i]: out.append((i, Cx[i + h] / Ox[i + 1] - 1 - .0004)); i += h + 1
        else: i += 1
    return pd.Series([r for _, r in out], index=idx[[j for j, _ in out]], dtype=float)
rng = np.random.default_rng(0)
out = [f'{idx[0].date()} .. {idx[-1].date()}, names/day median {X.names.median():.0f}; medians: ' + ', '.join(f'{k} {V[k].median():.2%}' for k in V),
       f'latest: ' + ', '.join(f'{k} {V[k].iloc[-1]:.2%} (z {Z[k].iloc[-1]:+.2f})' for k in V),
       'corr of z with IBorrowDesk z: ' + ', '.join(f'{k} {Z[k].corr(Z["IBorrowDesk htb share"]):.2f}' for k in V), '']
for etf in ('IWM', 'QQQ', 'SPY'):
    Cx = C[etf].reindex(idx); Ox = O[etf].reindex(idx); d20 = Cx / Cx.shift(20) - 1; f20 = Cx.shift(-20) / Cx - 1
    dip = (d20 < d20[IS].quantile(.33)).values
    base = trades(dip, Ox.values, Cx.values)
    out.append(f'{etf}: dip alone n {len(base)} med {base.median() * 100:+5.2f}; all-days next-20 median {f20.median() * 100:+5.2f}')
    for k in V:
        for side in ('high', 'low'):
            zz = Z[k].fillna(0 if side == 'high' else 0).values * (1 if side == 'high' else -1)
            cut = np.nanquantile(zz[IS], .8)
            r = trades(dip & (zz > cut), Ox.values, Cx.values)
            pl = [trades(dip & (np.roll(zz, rng.integers(120, n - 120)) > cut), Ox.values, Cx.values).median() for _ in range(300)]
            o = r.index >= '2024'
            q = pd.qcut(Z[k], 5, labels=False, duplicates='drop'); qq = f20[q == (q.max() if side == 'high' else 0)]
            out.append(f'  {k:32s} {side:4s} dip+z n {len(r):2d} med {r.median() * 100:+5.2f} IS {r[~o].median() * 100:+5.2f} OOS n {o.sum()} {r[o].median() * 100:+5.2f} '
                       f'| placebo >= real {(np.array(pl) >= r.median()).mean():5.1%} | {side} quintile next 20 IS {qq[qq.index < "2024"].median() * 100:+5.2f} OOS {qq[qq.index >= "2024"].median() * 100:+5.2f}')
print('\n'.join(out)); open('engine/reports/market_short_interest.txt', 'w').write('\n'.join(out) + '\n')
