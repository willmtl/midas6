"""Market-wide short-interest DYNAMICS as a buy-only timing signal for IWM / QQQ / SPY (user idea, follow-up to
market_short_interest, which tested the LEVEL of % shorted).
 1. Change in market-cap-weighted % shorted over 1 and 2 FINRA reports: dollar short interest on names present in both
    reports, same price and share count, so it moves only with short positions (rapid covering = big drop, rapid build =
    big rise). FINRA consolidated short interest, twice a month since 2017-12, usable 8 business days after settlement.
 2. Short covering after a dip: ETF past 20 sessions below its IS 33rd pct AND the change below its IS 20th pct.
 3. FINRA daily short-sale volume ratio (off-exchange short volume / total volume, all symbols): CNMSshvol since
    2018-08, before that the sum of the facility files FNSQ + FNQC + FNYX + FNRA (back to 2009-08). 252-day z.
Trades: signal at close of day t, buy t+1 open, hold 20 sessions, no overlap, 2 bp a side. IS <= 2023, OOS 2024+.
300-draw circular-shift placebo, ex-top-5% median, dip-alone and every-day baselines, quintiles next 20 / 40.
  deck-stack exec backend -- timeout 2h python -W ignore -m engine.experiments.market_short_interest_dynamics"""
import json, os, time, urllib.request, urllib.error, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import engine.data as D
from engine.experiments.short_squeeze_warn import shares_out, cik_of

FIN = Path('engine/.cache/finra')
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

# ---------- daily short-sale volume files ----------
MISS = Path('engine/.cache/studies/shvol_missing.json')   # 403 = holiday / facility not yet live; not a shared dir
miss = set(json.load(open(MISS))) if MISS.exists() else set()
def fetch(name):
    fp = FIN / f'{name}.txt'
    if fp.exists() or name in miss: return name, fp.exists()
    for k in range(4):
        try:
            b = urllib.request.urlopen(urllib.request.Request(f'https://cdn.finra.org/equity/regsho/daily/{name}.txt', headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read()
            tmp = fp.with_suffix(f'.{os.urandom(6).hex()}.tmp'); tmp.write_bytes(b); tmp.replace(fp); return name, True
        except urllib.error.HTTPError as e:
            if e.code in (403, 404): return name, False
            time.sleep(2 ** k)
        except Exception:
            time.sleep(2 ** k)
    return name, None
FAC = ('FNSQ', 'FNQC', 'FNYX', 'FNRA')
days = pd.bdate_range('2009-08-03', '2026-12-24')
want = [f'{f}shvol{d:%Y%m%d}' for d in days[days < '2018-11-01'] for f in FAC] + [f'CNMSshvol{d:%Y%m%d}' for d in days[days >= '2018-08-01']]
with ThreadPoolExecutor(8) as ex: res = list(ex.map(fetch, want))
recent = f'{pd.Timestamp.today() - pd.Timedelta(days=7):%Y%m%d}'   # not yet published != missing
miss |= {n for n, ok in res if ok is False and n[-8:] < recent}
MISS.parent.mkdir(parents=True, exist_ok=True); json.dump(sorted(miss), open(MISS, 'w'))
print('shvol files', sum(1 for _, ok in res if ok), 'missing', sum(1 for _, ok in res if ok is False), 'errors', sum(1 for _, ok in res if ok is None), flush=True)
def agg(name):
    fp = FIN / f'{name}.txt'
    if not fp.exists(): return None
    try: t = pd.read_csv(fp, sep='|', usecols=['ShortVolume', 'TotalVolume'], dtype=str)
    except ValueError:   # a few old files have no header row (Date|Symbol|ShortVolume|TotalVolume|Market)
        t = pd.read_csv(fp, sep='|', header=None, usecols=[2, 3], names=['ShortVolume', 'TotalVolume'], dtype=str)
    t = t.apply(pd.to_numeric, errors='coerce').dropna()
    return t.ShortVolume.sum(), t.TotalVolume.sum()
with ThreadPoolExecutor(8) as ex: A = dict(zip(want, ex.map(agg, want)))
fac, cn = {}, {}
for d in days:
    parts = [A.get(f'{f}shvol{d:%Y%m%d}') for f in FAC]
    parts = [p for p in parts if p]
    if parts and d < pd.Timestamp('2018-11-01'): fac[d] = sum(p[0] for p in parts) / sum(p[1] for p in parts)
    c = A.get(f'CNMSshvol{d:%Y%m%d}')
    if c: cn[d] = c[0] / c[1]
fac, cn = pd.Series(fac), pd.Series(cn)
ov = pd.concat([fac, cn], axis=1, keys=['fac', 'cn']).dropna()
splice = f'facility-sum vs CNMS overlap 2018-08..10: n {len(ov)}, mean diff {(ov.fac - ov.cn).mean() * 100:+.3f} pp, corr {ov.fac.corr(ov.cn):.3f}'
print(splice, flush=True)
SV = pd.concat([fac[fac.index < '2018-08-01'], cn]).sort_index()
SV = SV[(SV > .1) & (SV < .9)]

# ---------- consolidated short interest, market-cap weighted, matched-name changes ----------
RCSV = Path('engine/reports/market_short_interest_dynamics_reports.csv')   # heavy step (~all-ticker pivot); REBUILD=1 redoes it
if RCSV.exists() and not os.environ.get('REBUILD'):
    R = pd.read_csv(RCSV, index_col=0, parse_dates=True)
else:
    P = json.load(urllib.request.urlopen(urllib.request.Request(API.replace('/data/', '/partitions/'), headers={'Accept': 'application/json'}), timeout=60))
    dates = sorted(p['partitions'][0] for p in P['availablePartitions'])
    print('settlement dates', len(dates), dates[0], dates[-1], flush=True)
    SI = pd.concat([finra(d).assign(date=pd.Timestamp(d)) for d in dates])
    SI = SI.groupby(['date', 'symbolCode']).currentShortPositionQuantity.sum().unstack().astype(float)
    SI.index = SI.index + pd.offsets.BDay(8)

    G = sorted(p.stem for p in Path('engine/.cache/grouped').glob('*.parquet'))
    g = pd.concat([pd.read_parquet(f'engine/.cache/grouped/{d}.parquet', columns=['ticker', 'open', 'close', 'volume']).assign(date=pd.Timestamp(d)) for d in G])
    C = g.pivot_table(index='date', columns='ticker', values='close').astype(float)
    DV = (C * g.pivot_table(index='date', columns='ticker', values='volume')).rolling(20, 10).mean()
    U = ((C >= 5) & (DV >= 5e6)).shift(1) == True
    cols = sorted(set(C.columns) & set(SI.columns))
    U = U[cols]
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
    # report effective dates = first trading day on/after settlement + 8 business days
    eff = [C.index[C.index.searchsorted(e)] for e in SI.index if e <= C.index[-1]]
    Sk = SI.reindex(columns=cols).iloc[:len(eff)].set_axis(eff); Sk = Sk[~Sk.index.duplicated(keep='last')]
    rows = []
    for k in range(len(Sk)):
        e = Sk.index[k]; p = px.loc[e]; so = SO.loc[e]; u = U.loc[e]
        mc = (so * p).where(lambda x: (x >= 5e7) & (x <= 5e12)).where(u)
        s0 = Sk.iloc[k]; ok = mc.notna() & (s0 / so < 1) & s0.notna()
        r = {'date': e, 'cap-weighted % shorted': (s0 * p)[ok].sum() / mc[ok].sum(), 'names': int(ok.sum())}
        for lag in (1, 2):
            if k >= lag:
                sp = Sk.iloc[k - lag]; m = ok & sp.notna() & (sp / so < 1)
                r[f'change over {lag} report{"s" if lag > 1 else ""}'] = ((s0 - sp) * p)[m].sum() / (sp * p)[m].sum()
        rows.append(r)
    R = pd.DataFrame(rows).set_index('date')
    R = R[R.names >= 300]
    R.to_csv('engine/reports/market_short_interest_dynamics_reports.csv')
print('reports', len(R), R.index[0].date(), R.index[-1].date(), flush=True)

# ---------- ETF prices (long history for the short-volume test) ----------
def etf_bars(tk):
    fs = [f for f in Path('engine/.cache/bars').glob(f'{tk}_*_*.parquet') if f.stem.split('_')[1] <= '2009-01-01' and f.stem.split('_')[2] >= '2026-12-01']
    b = pd.read_parquet(max(fs, key=lambda f: f.stem.split('_')[2]))
    return b[b.index >= '2009-01-01']
EB = {t: etf_bars(t) for t in ('IWM', 'QQQ', 'SPY')}
cal = EB['SPY'].index

def trades(sig, Ox, Cx, idx, h=20):
    out, i, n = [], 0, len(sig)
    while i < n - h - 1:
        if sig[i]: out.append((idx[i], Cx[i + h] / Ox[i + 1] - 1 - .0004)); i += h + 1
        else: i += 1
    return pd.Series([r for _, r in out], index=[d for d, _ in out], dtype=float)
def extop(r):
    k = int(np.ceil(len(r) * .05)); return r.sort_values().iloc[:len(r) - k].median() if len(r) > k else np.nan
rng = np.random.default_rng(0)
def line(label, r, sig, Ox, Cx, idx, placebo=True, base=None):
    """placebo: circular-shift the signal; with base (the dip) only the extra condition is shifted, the dip stays."""
    o = r.index >= pd.Timestamp('2024-01-01')
    pl = ''
    if placebo and len(r):
        n = len(sig)
        m = [trades(np.roll(sig, rng.integers(120, n - 120)) & (True if base is None else base), Ox, Cx, idx).median() for _ in range(300)]
        pl = f'{(np.array(m) >= r.median()).mean():5.1%}'
    f = lambda x: f'{x * 100:+6.2f}' if pd.notna(x) else '   nan'
    return (f'  {label:44s} n {len(r):3d} med {f(r.median())} ex-top5% {f(extop(r))} win {(r > 0).mean() if len(r) else np.nan:4.0%} '
            f'| IS n {(~o).sum():3d} {f(r[~o].median())} | OOS n {o.sum():2d} {f(r[o].median())} | placebo>=real {pl}')

sp = lambda a, b: pd.concat([a, b], axis=1).dropna().rank().corr().iloc[0, 1]   # spearman without scipy (not in the image)
out = [splice, f'short volume ratio {SV.index[0].date()} .. {SV.index[-1].date()} n {len(SV)}, median {SV.median():.1%}, latest {SV.iloc[-1]:.1%}',
       f'short-interest reports {len(R)} ({R.index[0].date()} .. {R.index[-1].date()}), names median {R.names.median():.0f}; '
       f'1-report change median {R["change over 1 report"].median():+.2%}, IS 20th / 80th pct '
       f'{R["change over 1 report"][R.index < "2024"].quantile(.2):+.2%} / {R["change over 1 report"][R.index < "2024"].quantile(.8):+.2%}; '
       f'latest % shorted {R["cap-weighted % shorted"].iloc[-1]:.2%}, latest 1-report change {R["change over 1 report"].iloc[-1]:+.2%}', '']

for etf in ('IWM', 'QQQ', 'SPY'):
    b = EB[etf]; Cx_all = b.close; Ox_all = b.open
    for part, start in (('SHORT INTEREST CHANGE', R.index[0]), ('SHORT VOLUME RATIO', SV.index[0] + pd.Timedelta(days=200))):
        idx = cal[cal >= start]; Cx = Cx_all.reindex(idx); Ox = Ox_all.reindex(idx); IS = idx < '2024-01-01'
        d20 = Cx / Cx.shift(20) - 1; f20 = Cx.shift(-20) / Cx - 1; f40 = Cx.shift(-40) / Cx - 1
        # dip cut from the IS part of the long history so both tests share it
        dl = Cx_all / Cx_all.shift(20) - 1; dcut = dl[(dl.index < '2024-01-01') & (dl.index >= '2009-09-01')].quantile(.33)
        dip = (d20 < dcut).values
        Cv, Ov = Cx.values, Ox.values
        out.append(f'{etf} / {part}  {idx[0].date()} .. {idx[-1].date()}; all-days next 20 median {f20.median() * 100:+.2f} (IS {f20[IS].median() * 100:+.2f} OOS {f20[~IS].median() * 100:+.2f}), next 40 {f40.median() * 100:+.2f}')
        out.append(line('every day (baseline)', trades(np.ones(len(idx), bool), Ov, Cv, idx), None, Ov, Cv, idx, False))
        out.append(line('dip alone (baseline)', trades(dip, Ov, Cv, idx), dip, Ov, Cv, idx))
        if part == 'SHORT INTEREST CHANGE':
            feats = {k: R[k].reindex(R.index.union(idx)).ffill(limit=15).reindex(idx) for k in ('change over 1 report', 'change over 2 reports')}
        else:
            z = (SV - SV.rolling(252, 120).mean().shift(1)) / SV.rolling(252, 120).std().shift(1)
            feats = {'short volume ratio z': z.reindex(idx), 'short volume ratio 5d avg z': z.rolling(5).mean().reindex(idx)}
        for k, s in feats.items():
            s_is = s[IS].dropna()
            lo, hi = s_is.quantile(.2), s_is.quantile(.8)
            q = pd.qcut(s.rank(method='first'), 5, labels=False)
            qs = ' '.join(f'Q{j + 1} {f20[(q == j) & IS].median() * 100:+.2f}/{f20[(q == j) & ~IS].median() * 100:+.2f}/{f40[q == j].median() * 100:+.2f}' for j in range(5))
            out.append(f'  {k}: quintiles low->high, next 20 IS/OOS, next 40 all: {qs}; rank corr next 20 IS {sp(s[IS], f20[IS]):+.3f} OOS {sp(s[~IS], f20[~IS]):+.3f}')
            for side, sig in (('falling fast (< IS 20th)', (s < lo).values), ('rising fast (> IS 80th)', (s > hi).values)):
                if 'volume' in k: side = side.replace('falling fast', 'low').replace('rising fast', 'high')
                out.append(line(f'{k} {side}', trades(sig, Ov, Cv, idx), sig, Ov, Cv, idx))
                sd = sig & dip
                out.append(line(f'  dip + {side}', trades(sd, Ov, Cv, idx), sig, Ov, Cv, idx, base=dip))
        out.append('')
print('\n'.join(out)); open('engine/reports/market_short_interest_dynamics.txt', 'w').write('\n'.join(out) + '\n')
