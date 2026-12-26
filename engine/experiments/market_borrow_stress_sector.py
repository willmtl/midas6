"""Borrow stress per sector (user idea) vs the whole-universe count (market_borrow_stress.md). Same universe
(close >= $5, 20-session dollar volume >= $5M, previous session, IBorrowDesk fee known). Sector = SEC SIC code
(submissions, cached edgar/sic/<cik>; backend/bb/sic.json reused) bucketed by the EDGES map of backend/fcf_full.py.
Per sector: hard-to-borrow share (fee >= 5%) -> 252-day z -> dip + stress rule (stress > IS 80th pct, ETF past 20 sessions
< IS 33rd pct, hold 20, no overlap, 2 bp a side) on the sector SPDR, vs the same rule with the whole-universe z;
plus a sector-balanced market z (mean of sector z) on IWM / QQQ / SPY. Each sector also market-cap weighted inside
(user idea; SEC dei shares outstanding usable 10 days after its date x previous raw close, 50M-5T band, as _mcap). 300-draw circular-shift placebo.
Shortcut: tickers map to today's SEC CIK/SIC, so a reused ticker can land in the wrong sector.
  deck-stack exec backend -- timeout 4h python -W ignore -m engine.experiments.market_borrow_stress_sector"""
import bisect, json, numpy as np, pandas as pd
from pathlib import Path
import engine.data as D
from engine.experiments.short_squeeze_warn import sec_get, cik_of, shares_out

B = pd.read_parquet('engine/.cache/iborrowdesk/usa.parquet', columns=['ticker', 'date', 'fee'])
B['ticker'] = B.ticker.astype(str)
B = B.groupby(['ticker', 'date']).fee.max().reset_index()
G = sorted(p.stem for p in Path('engine/.cache/grouped').glob('*.parquet'))
g = pd.concat([pd.read_parquet(f'engine/.cache/grouped/{d}.parquet', columns=['ticker', 'open', 'close', 'volume']).assign(date=pd.Timestamp(d)) for d in G])
C = g.pivot_table(index='date', columns='ticker', values='close')
O = g.pivot_table(index='date', columns='ticker', values='open')
DV = (C * g.pivot_table(index='date', columns='ticker', values='volume')).rolling(20, 10).mean()
U = ((C >= 5) & (DV >= 5e6)).shift(1) == True
F = B.pivot_table(index='date', columns='ticker', values='fee').reindex(index=C.index, columns=C.columns).ffill(limit=3).where(U)
F = F.loc[:, F.notna().any()]
EDGES = [(100, "other"), (1000, "materials"), (1300, "energy"), (1400, "materials"), (1500, "industrials"), (2000, "staples"),
         (2800, "health"), (2900, "energy"), (3000, "materials"), (3570, "tech"), (3580, "industrials"), (3600, "tech"),
         (3700, "industrials"), (3800, "health"), (3900, "industrials"), (4000, "industrials"), (4800, "comm"), (4900, "utilities"),
         (5000, "discretionary"), (6000, "financials"), (6500, "realestate"), (6800, "financials"), (7000, "discretionary"),
         (7370, "tech"), (7380, "discretionary"), (8000, "health"), (8100, "industrials")]
KEYS = [e[0] for e in EDGES]
ETF = dict(tech='XLK', financials='XLF', energy='XLE', health='XLV', industrials='XLI', discretionary='XLY', staples='XLP',
           materials='XLB', utilities='XLU', realestate='XLRE', comm='XLC')
cmap = json.load(open('engine/.cache/sec_ticker_cik.json'))
sic0 = json.load(open('engine/.cache/backend/bb/sic.json'))
def sic_of(c):
    if str(int(c)) in sic0: return sic0[str(int(c))]
    build = lambda: pd.DataFrame({'sic': [json.loads(sec_get(f'https://data.sec.gov/submissions/CIK{int(c):010d}.json')).get('sic') or '']})
    try: return str(D._cached(f'edgar/sic/{int(c)}', build).sic.iloc[0])
    except Exception: return ''   # fetch failure: not cached, retried next run
SEC, SH = {}, {}
for n, t in enumerate(F.columns):
    if n % 500 == 0: print(n, flush=True)
    try: c = cik_of(t, cmap)
    except Exception: c = None
    s = sic_of(c) if c else ''
    if c:
        try:
            v = shares_out(c)
            if len(v): SH[t] = v.set_axis(v.index + pd.Timedelta(days=10))
        except Exception: pass
    SEC[t] = EDGES[max(bisect.bisect_right(KEYS, int(s)) - 1, 0)][1] if str(s).isdigit() else 'unknown'
sec = pd.Series(SEC)
H = (F >= 5).astype(float).where(F.notna())
S = pd.DataFrame({k: H.loc[:, sec.index[sec == k]].mean(1) for k in sorted(set(sec))})
N = pd.DataFrame({k: H.loc[:, sec.index[sec == k]].notna().sum(1) for k in S})
S['whole universe'] = H.mean(1)
SO = pd.DataFrame({t: v[~v.index.duplicated()].reindex(v.index.union(F.index)).ffill().reindex(F.index) for t, v in SH.items()}).reindex(columns=F.columns).astype(float)
MC = (SO * C.shift(1).reindex(index=F.index, columns=F.columns)).astype(float).where(lambda x: (x >= 5e7) & (x <= 5e12)).where(F.notna())
for k in sorted(set(sec)):
    m = MC.loc[:, sec.index[sec == k]]; S[k + ' mcap'] = (m * H[m.columns]).sum(1) / m.sum(1).replace(0, np.nan)
S['whole universe mcap'] = (MC * H).sum(1) / MC.sum(1).replace(0, np.nan)
S = S[F.notna().sum(1) >= 300]; N = N.reindex(S.index)
S.to_csv('engine/reports/market_borrow_stress_sector_rows.csv')
S = S.astype(float)
Z = (S - S.rolling(252, 120).mean().shift(1)) / S.rolling(252, 120).std().shift(1)
secs = [k for k in ETF if N[k].median() >= 30]
Z['sector-balanced'] = Z[secs].mean(1); Z['sector-balanced mcap'] = Z[[k + ' mcap' for k in secs]].mean(1)
Z = Z.dropna(subset=['whole universe'])
idx = Z.index; IS = idx < '2024-01-01'; n = len(idx)
def trades(sig, Ox, Cx, h=20):
    out, i = [], 0
    while i < n - h - 1:
        if sig[i]: out.append((i, Cx[i + h] / Ox[i + 1] - 1 - .0004)); i += h + 1
        else: i += 1
    return pd.Series([r for _, r in out], index=idx[[j for j, _ in out]], dtype=float)
rng = np.random.default_rng(0)
def test(z, etf):
    Cx = C[etf].reindex(idx); Ox = O[etf].reindex(idx); d20 = Cx / Cx.shift(20) - 1
    dip = (d20 < d20[IS].quantile(.33)).values
    zz = z.fillna(-9).values; cut = np.nanquantile(z[IS], .8)
    r = trades(dip & (zz > cut), Ox.values, Cx.values)
    pl = [trades(dip & (np.roll(zz, rng.integers(252, n - 252)) > cut), Ox.values, Cx.values).median() for _ in range(300)]
    o = r.index >= '2024'
    base = trades(dip, Ox.values, Cx.values)
    return r, (f'dip alone n {len(base):3d} med {base.median() * 100:+5.2f} | dip+stress n {len(r):2d} med {r.median() * 100:+5.2f} '
               f'IS {r[~o].median() * 100:+5.2f} OOS n {o.sum()} {r[o].median() * 100:+5.2f} | placebo >= real {(np.array(pl) >= r.median()).mean():5.1%}')
out = ['names per sector (median/day): ' + ', '.join(f'{k} {N[k].median():.0f}' for k in N),
       'htb share medians: ' + ', '.join(f'{k} {S[k].median():.1%}' for k in S),
       'corr of sector z with whole-universe z: ' + ', '.join(f'{k} {Z[k].corr(Z["whole universe"]):.2f}' for k in secs + ['sector-balanced']),
       'mcap coverage of universe names (median): ' + f'{(MC.notna().sum(1) / F.notna().sum(1)).median():.0%}', '']
own, ownm, mkt = [], [], []
for k in secs:
    if ETF[k] not in C or C[ETF[k]].reindex(idx).notna().mean() < .8: out.append(f'{k}: {ETF[k]} missing'); continue
    r1, a = test(Z[k], ETF[k]); r2, b = test(Z['whole universe'], ETF[k]); own.append(r1); mkt.append(r2)
    r3, m = test(Z[k + ' mcap'], ETF[k]); ownm.append(r3)
    out += [f'{k} ({ETF[k]})', f'  own-sector z      {a}', f'  own-sector mcap z {m}', f'  whole-universe z  {b}']
own, ownm, mkt = pd.concat(own), pd.concat(ownm), pd.concat(mkt)
out += ['', f'pooled sector ETFs: own-sector z n {len(own)} med {own.median() * 100:+5.2f} ex-top5% {own[own < own.quantile(.95)].median() * 100:+5.2f} '
        f'distinct entry dates {own.index.nunique()} | whole-universe z n {len(mkt)} med {mkt.median() * 100:+5.2f} ex-top5% {mkt[mkt < mkt.quantile(.95)].median() * 100:+5.2f} distinct dates {mkt.index.nunique()}',
        f'pooled own-sector mcap z n {len(ownm)} med {ownm.median() * 100:+5.2f} ex-top5% {ownm[ownm < ownm.quantile(.95)].median() * 100:+5.2f} distinct dates {ownm.index.nunique()}', '']
for etf in ('IWM', 'QQQ', 'SPY'):
    for k in ('whole universe', 'whole universe mcap', 'sector-balanced', 'sector-balanced mcap'):
        out.append(f'{etf} {k:20s} {test(Z[k], etf)[1]}')
print('\n'.join(out)); open('engine/reports/market_borrow_stress_sector.txt', 'w').write('\n'.join(out) + '\n')
