"""Single-stock short interest as a BUY-ONLY filter (user does not short). FINRA consolidated short interest (twice a
month since 2017-12, cached finra/short_interest/<settlement date>), usable 8 business days after settlement: rank date r =
first session >= settlement + 8 BDay, entry at the open of r, exit at the close of r+19 / r+59, 2 bp a side.
Universe at r-1: close >= $5, 20-session dollar volume >= $5M, SEC dei shares outstanding (as market_short_interest),
market cap $50M..$5T, % shorted < 100%. Features: % of shares shorted, days to cover (short / 20-session avg volume),
change in short shares vs the previous report. Prices: Polygon grouped (unadjusted) + Polygon split list; windows with
a leftover daily move > 3x or < 1/3 are dropped (unlisted split).
 1. cross-section quintiles per report: name-level excess vs the date's universe median (median, ex-top-5%, IS <= 2023 /
    OOS 2024+), equal-weight quintile portfolio minus universe per date (median, % dates > 0), 200-draw within-date shuffle.
 2. filters: buyback authorization lead (buyback_authsize_rows.csv, sz >= 5%, mcap >= $1B, day-after open->close) split by
    % shorted / rising short interest; the wheel trades QQQ only, so its filter = QQQ's own short-interest change vs the
    next 20 sessions of the wheel stack equity (wheel_final_equity.csv).
  deck-stack exec backend -- timeout 2h python -W ignore -m engine.experiments.stock_short_interest"""
import json, time, urllib.request, numpy as np, pandas as pd
from pathlib import Path
import engine.data as D
from engine.experiments.short_squeeze_warn import shares_out, cik_of

COST = .0004
API = 'https://api.finra.org/data/group/otcMarket/name/consolidatedShortInterest'
def finra(d):   # copy of market_short_interest.finra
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
def say(*a): print(*a, flush=True)

P = json.load(urllib.request.urlopen(urllib.request.Request(API.replace('/data/', '/partitions/'), headers={'Accept': 'application/json'}), timeout=60))
dates = sorted(p['partitions'][0] for p in P['availablePartitions'])
say('settlement dates', len(dates), dates[0], dates[-1])
SI = pd.concat([finra(d).assign(date=pd.Timestamp(d)) for d in dates])
SI = SI.groupby(['date', 'symbolCode']).currentShortPositionQuantity.sum().unstack().astype(float)   # settlement-date index

G = sorted(p.stem for p in Path('engine/.cache/grouped').glob('*.parquet') if p.stem >= '2017-06-01')
g = pd.concat([pd.read_parquet(f'engine/.cache/grouped/{d}.parquet', columns=['ticker', 'open', 'close', 'volume']).assign(date=pd.Timestamp(d)) for d in G])
g = g[g.ticker.isin(set(SI.columns))]
C = g.pivot_table(index='date', columns='ticker', values='close').astype('float32')
O = g.pivot_table(index='date', columns='ticker', values='open').reindex_like(C).astype('float32')
VOL = g.pivot_table(index='date', columns='ticker', values='volume').reindex_like(C).astype('float32')
del g
DV = (C * VOL).rolling(20, 10).mean(); AV = VOL.rolling(20, 10).mean()
LIQ = (C >= 5) & (DV >= 5e6); del DV, VOL
cols = list(C.columns); idx = C.index
say('price panel', C.shape)

# split-adjusted price index (Polygon split list, cached per ticker)
SPL = []
for f in Path('engine/.cache/splits').glob('*.parquet'):
    t = f.stem.rsplit('_', 1)[0]
    if t in C.columns:
        s = pd.read_parquet(f)
        if len(s): SPL.append(s.assign(t=t))
SPL = pd.concat(SPL).drop_duplicates(['t', 'execution_date'])
SPL['d'] = pd.to_datetime(SPL.execution_date)
F = pd.DataFrame(np.float32(1.0), index=idx, columns=cols)
for r in SPL.itertuples():
    i = idx.searchsorted(r.d)
    if i < len(idx) and r.split_from and r.split_to: F.iat[i, F.columns.get_loc(r.t)] *= r.split_to / r.split_from
say('splits applied', len(SPL))
Cf = C.ffill(limit=60)
RR = (Cf / Cf.shift(1) * F)
BAD = (RR > 3) | (RR < 1 / 3)
I = RR.fillna(1.0).cumprod().where(Cf.notna())
GAP = O / C.shift(1) * F; del F, RR, O   # split-adjusted open vs previous close

# shares outstanding (as market_short_interest)
cmap = json.load(open('engine/.cache/sec_ticker_cik.json'))
need = [t for t in cols if LIQ[t].any()]
SH = {}
for n, t in enumerate(need):
    if n % 1000 == 0: say('shares', n, len(SH))
    try:
        c = cik_of(t, cmap)
        v = shares_out(c) if c else None
    except Exception: v = None
    if v is not None and len(v): SH[t] = v.set_axis(v.index + pd.Timedelta(days=10))
SO = pd.DataFrame({t: v[~v.index.duplicated()].reindex(v.index.union(idx)).ffill().reindex(idx) for t, v in SH.items()}).reindex(columns=cols).astype(float)

# one row per (report, name)
rows = []
prev = None
for d in SI.index:
    r = idx.searchsorted(d + pd.offsets.BDay(8))
    if r < 1 or r >= len(idx): prev = d; continue
    s = SI.loc[d].reindex(cols); p0 = SI.loc[prev].reindex(cols) if prev is not None else s * np.nan
    px = C.iloc[r - 1]; so = SO.iloc[r - 1]; mc = so * px
    def fwd(h):
        if r + h - 1 >= len(idx): return pd.Series(np.nan, index=cols)
        bad = BAD.iloc[r:r + h].any()
        return (I.iloc[r + h - 1] / I.iloc[r - 1] / GAP.iloc[r] - 1 - 2 * COST).where(~bad & (GAP.iloc[r] > 0))
    df = pd.DataFrame({'d': idx[r], 'settle': d, 't': cols, 'pct': (s / so).values, 'dtc': (s / AV.iloc[r - 1]).values,
                       'chg': (s / p0 - 1).where(p0 > 0).values, 'liq': LIQ.iloc[r - 1].values, 'mc': mc.values,
                       'f20': fwd(20).values, 'f60': fwd(60).values, 'si': s.values})
    rows.append(df); prev = d
A = pd.concat(rows, ignore_index=True)
ALL = A[A.si.notna() & A.mc.notna()].copy()   # for the buyback lookup (no liquidity filter)
A = A[A.liq & A.si.notna() & A.mc.between(5e7, 5e12) & (A.pct < 1) & A.f20.notna()].copy()
A['oos'] = A.d >= '2024-01-01'
A = A.sort_values(['d', 't']).reset_index(drop=True)
for h in ('f20', 'f60'): A['x' + h[1:]] = A[h] - A.groupby('d')[h].transform('median')
A.to_parquet('engine/.cache/stock_short_interest_rows.parquet')
say('rows', len(A), 'reports', A.d.nunique(), A.d.min().date(), A.d.max().date())

def exmed(x):   # median after dropping the top 5% of outcomes
    x = x.dropna().sort_values(); return x.iloc[:max(1, int(len(x) * .95))].median() * 100
def st(x):
    x = x.dropna(); return f'n {len(x):6d} med {x.median() * 100:+6.2f} ex-top5% {exmed(x):+6.2f} win {(x > 0).mean():4.0%}'
dc = A.d.astype('category').cat.codes.values
rng = np.random.default_rng(0)
out = [f'reports {A.d.nunique()} ({A.d.min().date()} .. {A.d.max().date()}), name-reports {len(A)}, names/report median {A.groupby("d").size().median():.0f}',
       f'% shorted quantiles 20/50/80/95: {(A.pct.quantile([.2, .5, .8, .95]) * 100).round(2).tolist()}; days to cover 50/95: {A.dtc.quantile([.5, .95]).round(1).tolist()}',
       'Excess = name return minus the report-date universe median (entry next open after publication, 2 bp a side). Portfolio = EW quintile minus EW universe per report.', '']
for feat, lab in (('pct', '% of shares shorted'), ('dtc', 'days to cover'), ('chg', 'change in short shares vs previous report')):
    B = A[A[feat].notna()].copy()
    B['q'] = B.groupby('d')[feat].transform(lambda v: pd.qcut(v.rank(method='first'), 5, labels=False))
    out.append(f'== {lab} quintiles (0 = lowest) ==')
    for h in ('20', '60'):
        x = B['x' + h]; f = B['f' + h]
        uni = B.groupby('d')['f' + h].mean()
        for q in range(5):
            m = B.q == q
            port = (B[m].groupby('d')['f' + h].mean() - uni).dropna()
            po = port.index >= '2024-01-01'
            out.append(f' next {h:2s} Q{q} {st(x[m])} | IS med {x[m & ~B.oos].median() * 100:+6.2f} OOS {x[m & B.oos].median() * 100:+6.2f} '
                       f'| port-uni med {port.median() * 100:+5.2f} >0 {(port > 0).mean():4.0%} IS {port[~po].median() * 100:+5.2f} OOS {port[po].median() * 100:+5.2f}')
        # long-only rules: universe ex top quintile; bottom quintile only
        for name, m in (('universe ex top quintile', B.q < 4), ('least-shorted quintile only', B.q == 0)):
            port = (B[m].groupby('d')['f' + h].mean() - uni).dropna(); po = port.index >= '2024-01-01'
            out.append(f'   {name:28s} minus universe: med {port.median() * 100:+5.2f} mean {port.mean() * 100:+5.2f} >0 {(port > 0).mean():4.0%} IS {port[~po].median() * 100:+5.2f} OOS {port[po].median() * 100:+5.2f}')
        # within-date shuffle placebo for top and bottom quintile name-level median excess
        Bs = B.sort_values(['d', 't']); qv = Bs.q.values; xv = Bs['x' + h].values; dcs = Bs.d.astype('category').cat.codes.values
        real = {q: np.nanmedian(xv[qv == q]) for q in (0, 4)}
        pl = {0: [], 4: []}
        for _ in range(200):
            qp = qv[np.lexsort((rng.random(len(qv)), dcs))]
            for q in (0, 4): pl[q].append(np.nanmedian(xv[qp == q]))
        out.append(f'   shuffle (200): Q0 real {real[0] * 100:+.2f} placebo 5/50/95% {np.percentile(pl[0], [5, 50, 95]).round(4) * 100} | '
                   f'Q4 real {real[4] * 100:+.2f} placebo 5/50/95% {np.percentile(pl[4], [5, 50, 95]).round(4) * 100}')
    out.append('')
# absolute crowding buckets
out.append('== absolute % shorted buckets, next 20 excess ==')
for lo, hi in ((0, .02), (.02, .05), (.05, .10), (.10, .20), (.20, 1)):
    m = A.pct.between(lo, hi, inclusive='left')
    out.append(f' {lo:4.0%}-{hi:4.0%} all {st(A.x20[m])} | IS {A.x20[m & ~A.oos].median() * 100:+6.2f} OOS {A.x20[m & A.oos].median() * 100:+6.2f} | 60: {st(A.x60[m])}')
# crowded and rising: top-quintile pct AND top-quintile chg
A['qp'] = A.groupby('d').pct.transform(lambda v: pd.qcut(v.rank(method='first'), 5, labels=False))
A['qc'] = A.groupby('d').chg.transform(lambda v: pd.qcut(v.rank(method='first'), 5, labels=False) if v.notna().sum() > 10 else v * np.nan)
for name, m in (('crowded + rising (pct Q4 & chg Q4)', (A.qp == 4) & (A.qc == 4)), ('low + falling (pct Q0 & chg Q0)', (A.qp == 0) & (A.qc == 0))):
    out.append(f' {name:36s} 20: {st(A.x20[m])} IS {A.x20[m & ~A.oos].median() * 100:+6.2f} OOS {A.x20[m & A.oos].median() * 100:+6.2f} | 60: {st(A.x60[m])}')
out.append('')

# 2a. buyback authorization lead
E = pd.read_csv('engine/reports/buyback_authsize_rows.csv', parse_dates=['filed'])
E = E[(E.sz >= .05) & (E.mcap >= 1e9)].dropna(subset=['oc']).sort_values('filed')
L = ALL[['d', 't', 'pct', 'dtc', 'chg']].rename(columns={'t': 'ticker'}).sort_values('d')
L = L[L.pct < 1]
E = pd.merge_asof(E, L, left_on='filed', right_on='d', by='ticker', tolerance=pd.Timedelta(days=25))
E['r'] = E.oc - 2 * COST; E['oos'] = E.filed >= '2024-01-01'
out.append(f'== buyback authorization lead (size >= 5%, mcap >= $1B, day-after open->close, 2 bp a side): {len(E)} events, % shorted known {E.pct.notna().sum()} ==')
out.append(f' all {st(E.r)} | IS {E.r[~E.oos].median() * 100:+.2f} OOS {E.r[E.oos].median() * 100:+.2f}')
med = E.pct.median()
splits_ = [(f'% shorted < median ({med:.1%})', E.pct < med), (f'% shorted >= median', E.pct >= med),
           ('% shorted < 2%', E.pct < .02), ('% shorted 2-5%', E.pct.between(.02, .05)), ('% shorted >= 5%', E.pct >= .05),
           ('short interest falling', E.chg <= 0), ('short interest rising', E.chg > 0), ('rising > 10%', E.chg > .10),
           ('days to cover < 3', E.dtc < 3), ('days to cover >= 3', E.dtc >= 3), ('unknown', E.pct.isna())]
for name, m in splits_:
    out.append(f' {name:28s} {st(E.r[m])} | IS {E.r[m & ~E.oos].median() * 100:+6.2f} (n {(m & ~E.oos).sum()}) OOS {E.r[m & E.oos].median() * 100:+6.2f} (n {(m & E.oos).sum()})')
K = E.dropna(subset=['pct'])
for name, col in (('high-low % shorted', 'pct'), ('rising-falling', 'chg')):
    K2 = K.dropna(subset=[col]); hi = (K2[col] >= K2[col].median()).values if col == 'pct' else (K2[col] > 0).values
    real = np.median(K2.r[hi]) - np.median(K2.r[~hi])
    pl = [np.median(K2.r[p]) - np.median(K2.r[~p]) for p in (rng.permutation(hi) for _ in range(2000))]
    out.append(f' shuffle {name}: diff of medians {real * 100:+.2f}, two-sided p {(np.abs(pl) >= abs(real)).mean():.2f}')
out.append('')

# 2b. the wheel (QQQ only): QQQ's own short interest change -> next 20 sessions of the wheel stack equity and QQQ
W = pd.read_csv('engine/reports/wheel_final_equity.csv', index_col=0, parse_dates=True).iloc[:, 0]
q = SI['QQQ'].dropna()
R = []
for i in range(1, len(q)):
    d = q.index[i]; r = W.index.searchsorted(d + pd.offsets.BDay(8))
    if r < 1 or r + 19 >= len(W): continue
    rq = idx.searchsorted(W.index[r])
    R.append(dict(d=W.index[r], chg=q.iloc[i] / q.iloc[i - 1] - 1, w=W.iloc[r + 19] / W.iloc[r - 1] - 1,
                  qqq=I['QQQ'].iloc[rq + 19] / I['QQQ'].iloc[rq - 1] - 1 if rq + 19 < len(idx) else np.nan))
R = pd.DataFrame(R); R['oos'] = R.d >= '2024-01-01'
out.append(f'== wheel stack (QQQ) by QQQ short-interest change, next 20 sessions: {len(R)} reports {R.d.min().date()} .. {R.d.max().date()} ==')
for name, m in (('all', R.chg.notna()), ('QQQ short interest falling', R.chg <= 0), ('rising', R.chg > 0),
                ('rising > 10%', R.chg > .10), ('top tercile change', R.chg >= R.chg.quantile(2 / 3)), ('bottom tercile change', R.chg <= R.chg.quantile(1 / 3))):
    out.append(f' {name:28s} wheel {st(R.w[m])} IS {R.w[m & ~R.oos].median() * 100:+5.2f} OOS {R.w[m & R.oos].median() * 100:+5.2f} | QQQ med {R.qqq[m].median() * 100:+5.2f}')
hi = (R.chg > 0).values
real = R.w[hi].median() - R.w[~hi].median()
pl = [R.w[p].median() - R.w[~p].median() for p in (rng.permutation(hi) for _ in range(2000))]
out.append(f' shuffle rising-falling: diff {real * 100:+.2f}, two-sided p {(np.abs(pl) >= abs(real)).mean():.2f}')
print('\n'.join(out)); open('engine/reports/stock_short_interest.txt', 'w').write('\n'.join(out) + '\n')
