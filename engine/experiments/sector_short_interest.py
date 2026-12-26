"""Sector short interest (user idea). Per sector, market-cap-weighted % shorted = sum(short shares x price) / sum(market cap)
over the sector's liquid names (close >= $5, 20-session dollar volume >= $5M, previous session). Short interest = FINRA
consolidated short interest (twice a month since 2017-12, cached finra/short_interest/<settlement date>), usable 8 business
days after settlement. Shares outstanding = SEC dei (usable 10 days after its date) x previous raw close, 50M-5T band.
Sector = SEC SIC (edgar/sic/<cik>, backend/bb/sic.json reused) bucketed by the EDGES map of backend/fcf_full.py.
Buy-only tests:
 1. own-sector z (252-day) > IS 80th pct + sector SPDR dip (past 20 sessions < IS 33rd pct) -> buy the SPDR next open,
    hold 20, no overlap per ETF, 2 bp a side; vs dip alone and vs the same rule with the whole-market % shorted z.
    Also the low side (z < IS 20th pct). 300-draw circular-shift placebo.
 2. monthly rotation: at each month-end close rank sectors by the 1-month relative change of % shorted; hold the 3 that
    rose most (and separately the 3 that fell most = short covering) next open to next month's rebalance open, vs an
    equal-weight basket of all available sector SPDRs. Monthly excess return, 300-draw circular-shift placebo.
Shortcut: tickers map to today's SEC CIK/SIC, so a reused ticker can land in the wrong sector.
  deck-stack exec backend -- timeout 2h python -W ignore -m engine.experiments.sector_short_interest"""
import bisect, json, time, urllib.request, numpy as np, pandas as pd
from pathlib import Path
import engine.data as D
from engine.experiments.short_squeeze_warn import sec_get, shares_out, cik_of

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
print('finra loaded', flush=True)

G = sorted(p.stem for p in Path('engine/.cache/grouped').glob('*.parquet') if p.stem >= '2016-06-01')
g = pd.concat([pd.read_parquet(f'engine/.cache/grouped/{d}.parquet', columns=['ticker', 'open', 'close', 'volume']).assign(date=pd.Timestamp(d)) for d in G])
C = g.pivot_table(index='date', columns='ticker', values='close').astype(float)
O = g.pivot_table(index='date', columns='ticker', values='open').astype(float)
DV = (C * g.pivot_table(index='date', columns='ticker', values='volume')).rolling(20, 10).mean()
U = ((C >= 5) & (DV >= 5e6)).shift(1) == True
cols = sorted(set(C.columns) & set(SI.columns))
S_ = SI.reindex(columns=cols); S_ = S_.reindex(S_.index.union(C.index)).ffill(limit=12).reindex(C.index)
U = U[cols] & S_.notna()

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
SH, SEC = {}, {}
for n, t in enumerate(U.columns[U.any()]):
    if n % 1000 == 0: print('shares/sic', n, len(SH), flush=True)
    try: c = cik_of(t, cmap)
    except Exception: c = None
    s = sic_of(c) if c else ''
    SEC[t] = EDGES[max(bisect.bisect_right(KEYS, int(s)) - 1, 0)][1] if str(s).isdigit() else 'unknown'
    if not c: continue
    try: v = shares_out(c)
    except Exception: v = None
    if v is not None and len(v): SH[t] = v.set_axis(v.index + pd.Timedelta(days=10))
sec = pd.Series(SEC).reindex(cols).fillna('unknown')
SO = pd.DataFrame({t: v[~v.index.duplicated()].reindex(v.index.union(C.index)).ffill().reindex(C.index) for t, v in SH.items()}).reindex(columns=cols).astype(float)
px = C.shift(1)[cols]
MC = (SO * px).astype(float).where(lambda x: (x >= 5e7) & (x <= 5e12)).where(U)
pct = (S_ / SO).where(MC.notna() & (S_ / SO < 1))   # >100% short = stale share count or reused ticker
MC = MC.where(pct.notna()); SP = (S_ * px).where(pct.notna())
X = pd.DataFrame({k: SP.loc[:, sec.index[sec == k]].sum(1) / MC.loc[:, sec.index[sec == k]].sum(1).replace(0, np.nan) for k in ETF})
N = pd.DataFrame({k: pct.loc[:, sec.index[sec == k]].notna().sum(1) for k in ETF})
X['whole market'] = SP.sum(1) / MC.sum(1).replace(0, np.nan)
keep = pct.notna().sum(1) >= 300
X, N = X[keep], N[keep]
pd.concat([X, N.add_suffix(' names')], axis=1).to_csv('engine/reports/sector_short_interest_rows.csv')
Z = ((X - X.rolling(252, 120).mean().shift(1)) / X.rolling(252, 120).std().shift(1)).dropna(subset=['whole market'])
idx = Z.index; IS = idx < '2024-01-01'; n = len(idx)
secs = [k for k in ETF if N[k].median() >= 20 and ETF[k] in C.columns]

def trades(sig, Ox, Cx, h=20):
    out, i = [], 0
    while i < n - h - 1:
        if sig[i] and not (np.isnan(Ox[i + 1]) or np.isnan(Cx[i + h])): out.append((i, Cx[i + h] / Ox[i + 1] - 1 - .0004)); i += h + 1
        else: i += 1
    return pd.Series([r for _, r in out], index=idx[[j for j, _ in out]], dtype=float)
rng = np.random.default_rng(0)
f = lambda s: f'{s.median() * 100:+5.2f}' if len(s) else '  nan'
ex5 = lambda s: s[s < s.quantile(.95)] if len(s) else s
def test(z, etf, side):
    Cx = C[etf].reindex(idx); Ox = O[etf].reindex(idx); d20 = Cx / Cx.shift(20) - 1
    dip = (d20 < d20[IS].quantile(.33)).values
    zz = (z if side == 'high' else -z).fillna(-9).values; cut = np.nanquantile(zz[IS & (zz > -9)], .8)
    r = trades(dip & (zz > cut), Ox.values, Cx.values)
    pl = [trades(dip & (np.roll(zz, rng.integers(252, n - 252)) > cut), Ox.values, Cx.values).median() for _ in range(300)]
    o = r.index >= '2024'; base = trades(dip, Ox.values, Cx.values); ob = base.index >= '2024'
    return r, base, (f'n {len(r):2d} med {f(r)} ex-top5% {f(ex5(r))} IS {f(r[~o])} OOS n {o.sum()} {f(r[o])} | placebo >= real {(np.array(pl) >= r.median()).mean():5.1%}'), \
        f'dip alone n {len(base):3d} med {f(base)} ex-top5% {f(ex5(base))} IS {f(base[~ob])} OOS {f(base[ob])}'

out = [f'{idx[0].date()} .. {idx[-1].date()} (z valid); names per sector (median/day): ' + ', '.join(f'{k} {N[k].median():.0f}' for k in ETF),
       '% shorted medians: ' + ', '.join(f'{k} {X[k].median():.2%}' for k in X),
       'latest: ' + ', '.join(f'{k} {X[k].iloc[-1]:.2%} (z {Z[k].iloc[-1]:+.2f})' for k in X),
       'corr of sector z with whole-market z: ' + ', '.join(f'{k} {Z[k].corr(Z["whole market"]):.2f}' for k in secs),
       f'sectors tested (>= 20 names): {", ".join(secs)}', '', '== 1. own-sector z + sector ETF dip, hold 20 ==']
pool = {('own', 'high'): [], ('own', 'low'): [], ('market', 'high'): [], ('market', 'low'): [], ('dip', ''): []}
for k in secs:
    e = ETF[k]
    if C[e].reindex(idx).notna().mean() < .5: out.append(f'{k}: {e} missing'); continue
    out.append(f'{k} ({e})')
    for side in ('high', 'low'):
        r1, base, a, b = test(Z[k], e, side); r2, _, m, _ = test(Z['whole market'], e, side)
        pool[('own', side)].append(r1); pool[('market', side)].append(r2)
        if side == 'high': out.append(f'  {b}'); pool[('dip', '')].append(base)
        out += [f'  own-sector z {side:4s}   {a}', f'  whole-market z {side:4s} {m}']
out.append('')
for (w, side), L in pool.items():
    s = pd.concat(L); o = s.index >= '2024'
    out.append(f'pooled {w:6s} {side:4s}: n {len(s):3d} distinct dates {s.index.nunique():3d} med {f(s)} ex-top5% {f(ex5(s))} IS n {(~o).sum()} {f(s[~o])} OOS n {o.sum()} {f(s[o])} hit {(s > 0).mean():.0%}')

# == 2. monthly rotation ==
E = [ETF[k] for k in secs]
Om = O[E].reindex(idx)
me = idx[(pd.Series(idx.month, index=idx) != pd.Series(idx.month, index=idx).shift(-1)).values][:-1]   # month-end sessions
pos = np.searchsorted(idx, me)
Xr = X[secs].reindex(idx)
chg = (Xr / Xr.shift(21) - 1).iloc[pos]; chg.columns = E   # 1-month relative change of % shorted at month end
R = pd.DataFrame([(Om.iloc[pos[j + 1] + 1] / Om.iloc[pos[j] + 1] - 1).values for j in range(len(pos) - 1) if pos[j + 1] + 1 < n],
                 columns=E)
R.index = me[:len(R)]; chg = chg.iloc[:len(R)]
ok = chg.notna() & R.notna()
ew = R.where(ok).mean(1)
def rot(ch, top):
    rk = ch.where(ok).rank(1, ascending=not top, method='first')
    sel = (rk <= 3)
    ret = R.where(sel).sum(1) / 3
    prev = sel.shift(1, fill_value=False); turn = (sel & ~prev).sum(1) / 3
    return ret - .0004 * turn, sel
out += ['', '== 2. monthly rotation: hold 3 sector SPDRs by 1-month change in % shorted, vs equal-weight all sectors ==',
        f'months {ok.any(axis=1).sum()}, sectors per month median {ok.sum(1).median():.0f}; equal-weight basket monthly median {f(ew)} IS {f(ew[ew.index < "2024"])} OOS {f(ew[ew.index >= "2024"])}']
valid = ok.sum(1) >= 6
for top, lab in ((True, 'rose most (short build-up)'), (False, 'fell most (short covering)')):
    r, sel = rot(chg, top); x = (r - ew)[valid]; o = x.index >= '2024'
    pl = []
    for _ in range(300):
        sh = rng.integers(12, len(chg) - 12)
        cs = pd.DataFrame(np.roll(chg.values, sh, axis=0), index=chg.index, columns=E)
        rp, _ = rot(cs, top); pl.append((rp - ew)[valid].median())
    cum = (1 + r[valid]).prod() - 1; cume = (1 + ew[valid]).prod() - 1
    out.append(f'{lab:28s}: months {len(x)} excess med {f(x)} ex-top5% {f(ex5(x))} IS n {(~o).sum()} {f(x[~o])} OOS n {o.sum()} {f(x[o])} '
               f'beat {(x > 0).mean():.0%} | cum {cum:+.0%} vs EW {cume:+.0%} | placebo >= real {(np.array(pl) >= x.median()).mean():5.1%}')
    out.append('   most-picked: ' + ', '.join(f'{e} {v:.0%}' for e, v in sel[valid].mean().sort_values(ascending=False).items()))
print('\n'.join(out)); open('engine/reports/sector_short_interest.txt', 'w').write('\n'.join(out) + '\n')
