"""Buy-only short-squeeze setup on liquid names: FINRA short interest x IBorrowDesk borrow squeeze x price breakout.
Prior squeeze work (logs 187-201: short_squeeze_warn, squeeze_entry*, squeeze_borrow, squeeze_classic, squeeze_cover) used
cheap names ($1-3 floor, $1M dollar volume), a fitted alarm and run-based entries; all long entries refuted. Here: liquid only
(close >= $5, 20-session dollar volume >= $5M on the signal day), fixed a-priori rules, each leg alone vs combined.
Legs on signal day t (all known by the close of t; buy the open of t+1, sell the close of session t+h, h = 5 / 10 / 20):
  short interest: FINRA consolidated short interest (cached finra/short_interest/<settlement date>), usable 8 business days
    after settlement; % shorted = short shares / SEC dei shares outstanding (+10 days lag) >= 20%, or days to cover
    = short shares / 20-session mean volume >= 8.
  borrow squeeze (IBorrowDesk, row dated t, latest IB symbol): fee spike = fee >= 10% and >= 2x the fee 10 sessions earlier;
    availability collapse = available <= 10k shares after >= 100k at some point in the previous 20 sessions.
  price: close above the previous 20-session closing high.
First trigger per name per 20 sessions per rule; trades with a split in [t, t+h] dropped; delisted -> last close.
Costs: 2 bp a side, plus 10 bp a side when 20-session dollar volume < $20M. Market-relative = minus IWM over the same window.
Placebo: 300 draws of a random eligible name (liquid + short interest known) on each event date.
Reverse: covering finished (short interest down >= 40% report on report from >= 10% shorted, fee <= half its 20-session max
of >= 10%) after a rally (close >= 1.2x 20 sessions ago): does it fade vs the rally alone?
  deck-stack exec backend -- timeout 2h python -W ignore -m engine.experiments.squeeze_short_interest"""
import json, time, urllib.request, numpy as np, pandas as pd
from pathlib import Path
import engine.data as D
from engine.experiments.short_squeeze_warn import shares_out, cik_of

OUT = 'engine/reports/squeeze_short_interest'
API = 'https://api.finra.org/data/group/otcMarket/name/consolidatedShortInterest'
def finra(d):   # copied from market_short_interest (that module runs on import)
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
SIchg = SI / SI.shift(1)                     # report-on-report change
SI.index = SI.index + pd.offsets.BDay(8); SIchg.index = SI.index

G = sorted(p.stem for p in Path('engine/.cache/grouped').glob('*.parquet'))
g = pd.concat([pd.read_parquet(f'engine/.cache/grouped/{d}.parquet', columns=['ticker', 'open', 'close', 'volume']).assign(date=pd.Timestamp(d)) for d in G])
C = g.pivot_table(index='date', columns='ticker', values='close').astype('float32')
O = g.pivot_table(index='date', columns='ticker', values='open').astype('float32')
V = g.pivot_table(index='date', columns='ticker', values='volume').astype('float32')
del g
DV = (C * V).rolling(20, 10).mean()
LIQ = (C >= 5) & (DV >= 5e6)
iwm = C['IWM'].copy(); iwmO = O['IWM'].copy()
cols = sorted(set(C.columns[LIQ.any()]) & set(SI.columns))
C, O, V, DV, LIQ = (x[cols] for x in (C, O, V, DV, LIQ))
idx = C.index
def daily(X): return X.reindex(columns=cols).reindex(X.index.union(idx)).ffill(limit=12).reindex(idx)
S_ = daily(SI); SC = daily(SIchg)
print('panel', C.shape, flush=True)

cmap = json.load(open('engine/.cache/sec_ticker_cik.json'))
SH = {}
for n, t in enumerate(cols):
    if n % 1000 == 0: print('shares', n, len(SH), flush=True)
    try:
        c = cik_of(t, cmap)
        v = shares_out(c) if c else None
    except Exception: v = None
    if v is not None and len(v): SH[t] = v.set_axis(v.index + pd.Timedelta(days=10))
SO = pd.DataFrame({t: v[~v.index.duplicated()].reindex(v.index.union(idx)).ffill().reindex(idx) for t, v in SH.items()}).reindex(columns=cols).astype(float)
PCT = (S_ / SO).where(lambda x: x < 1)
DTC = S_ / V.rolling(20, 10).mean()

# IBorrowDesk (as squeeze_fade.borrow, but the row dated t: fully known before the t+1 open)
B = pd.read_parquet(D.ROOT / 'iborrowdesk' / 'usa.parquet', columns=['date', 'ticker', 'conid', 'fee', 'available'],
                    filters=[('date', '>=', pd.Timestamp('2017-06-01'))])
have, cs = set(B.ticker.cat.categories), set(cols)
m = {t: t for t in cols if t in have}
m.update({t + 'Q': t for t in cols if t not in have and t + 'Q' in have and t + 'Q' not in cs})
B = B[B.ticker.isin(list(m))]; B = B.assign(t=B.ticker.astype(str).map(m)).sort_values(['date', 't', 'conid']).drop_duplicates(['date', 't'], keep='last')
def piv(c):
    x = B.pivot(index='date', columns='t', values=c).astype(float)
    return x.reindex(x.index.union(idx)).ffill(limit=5).reindex(index=idx, columns=cols)
FEE, AV = piv('fee'), piv('available'); del B

# splits
sp = pd.read_parquet('engine/.cache/grouped_splits.parquet'); sp = sp[sp.ticker.isin(cols)]
S = np.zeros(C.shape, bool)
for t, d in zip(sp.ticker, pd.to_datetime(sp.date)):
    i = idx.searchsorted(d)
    if i < len(idx): S[i, C.columns.get_loc(t)] = True
r1 = (C / C.ffill().shift(1)).values
S = S | (r1 < .25) | (r1 > 4)

Cf = C.ffill(limit=25).values; Ov = O.values; nT, nC = C.shape
HS = (5, 10, 20)
R, X = {}, {}
for h in HS:
    ent = np.full((nT, nC), np.nan, np.float32); ex = np.full((nT, nC), np.nan, np.float32)
    ent[:-1] = Ov[1:]; ex[:nT - h] = Cf[h:]
    spl = pd.DataFrame(S).rolling(h + 1, 1).max().shift(-h).fillna(1).values.astype(bool)   # split in [t, t+h]
    r = ex / ent - 1; r[spl] = np.nan
    cost = np.where(DV.values < 2e7, .0024, .0004)
    R[h] = r - cost
    bi = np.full(nT, np.nan); bi[:nT - h] = iwm.ffill().values[h:] / np.r_[iwmO.values[1:], np.nan][:nT - h] - 1
    X[h] = R[h] - bi[:, None]

ELIG = (LIQ & S_.notna()).values
hi20 = (C > C.rolling(20, 15).max().shift(1)).values
leg = {
    'short % >= 20': (PCT >= .2).values,
    'days to cover >= 8': (DTC >= 8).values,
    'fee spike': ((FEE >= 10) & (FEE >= 2 * FEE.shift(10))).values,
    'availability collapse': ((AV <= 1e4) & (AV.rolling(20, 5).max().shift(1) >= 1e5)).values,
    'price 20-day high': hi20,
}
leg['high short interest'] = leg['short % >= 20'] | leg['days to cover >= 8']
leg['borrow squeeze'] = leg['fee spike'] | leg['availability collapse']
SIg, BRg, PRg = leg['high short interest'], leg['borrow squeeze'], leg['price 20-day high']
rules = {
    'universe (all eligible days, no cooldown)': None,
    'high short interest': SIg, 'short % >= 20': leg['short % >= 20'], 'days to cover >= 8': leg['days to cover >= 8'],
    'borrow squeeze': BRg, 'fee spike': leg['fee spike'], 'availability collapse': leg['availability collapse'],
    'price 20-day high': PRg,
    'short interest + price': SIg & PRg, 'borrow + price': BRg & PRg, 'short interest + borrow': SIg & BRg,
    'short interest + borrow + price': SIg & BRg & PRg,
    'short % >= 20 + fee spike + price': leg['short % >= 20'] & leg['fee spike'] & PRg,
    'short % >= 20 + availability collapse + price': leg['short % >= 20'] & leg['availability collapse'] & PRg,
    'short % >= 30 + borrow + price': (PCT >= .3).values & BRg & PRg,
}
rally = (C >= 1.2 * C.shift(20)).values
covered = ((SC <= .6) & (S_ / SC / SO >= .1)).values
feecol = ((FEE <= .5 * FEE.rolling(20, 5).max().shift(1)) & (FEE.rolling(20, 5).max().shift(1) >= 10)).values
rev = {'rally alone (close >= 1.2x 20 sessions ago)': rally, 'rally + short interest down >= 40%': rally & covered,
       'rally + fee collapse': rally & feecol, 'rally + covering finished (both)': rally & covered & feecol,
       'covering finished, no rally condition': covered & feecol}

def events(mask, cool=20):
    mask = mask & ELIG
    ev = []
    for j in np.flatnonzero(mask.any(0)):
        last = -10 ** 9
        for i in np.flatnonzero(mask[:, j]):
            if i - last >= cool: ev.append((i, j)); last = i
    return np.array(ev, int).reshape(-1, 2)

rng = np.random.default_rng(0)
EI, EJ = np.nonzero(ELIG); ecnt = ELIG.sum(1); eoff = np.r_[0, np.cumsum(ecnt)[:-1]]
ISmask = idx < '2024-01-01'
def stats(ev, h, placebo=True):
    r = R[h][ev[:, 0], ev[:, 1]]; x = X[h][ev[:, 0], ev[:, 1]]; ok = ~np.isnan(r)
    e, r, x = ev[ok], r[ok], x[ok]
    if len(r) < 10: return None
    s = np.sort(r); k = int(np.ceil(.05 * len(s)))
    isr = ISmask[e[:, 0]]
    d = dict(n=len(r), names=len(np.unique(e[:, 1])), med=np.median(r), med_x5=np.median(s[:-k]), win=(r > 0).mean(),
             mean=r.mean(), mean_x5w=s[:-5].mean(), mkt=np.median(x),
             IS=np.median(r[isr]) if isr.sum() >= 5 else np.nan, nIS=isr.sum(),
             OOS=np.median(r[~isr]) if (~isr).sum() >= 5 else np.nan, nOOS=(~isr).sum(),
             IS_x5=np.median(np.sort(r[isr])[:-max(1, int(np.ceil(.05 * isr.sum())))]) if isr.sum() >= 20 else np.nan,
             OOS_x5=np.median(np.sort(r[~isr])[:-max(1, int(np.ceil(.05 * (~isr).sum())))]) if (~isr).sum() >= 20 else np.nan)
    if placebo:
        pm = []
        for _ in range(300):
            pj = EJ[eoff[e[:, 0]] + (rng.random(len(e)) * ecnt[e[:, 0]]).astype(int)]
            pr = R[h][e[:, 0], pj]; pm.append(np.nanmedian(pr))
        pm = np.array(pm); d['plac'] = np.median(pm); d['p'] = (pm >= d['med']).mean()
    return d

def table(rs, title):
    out = [f'## {title}', '', '| rule | hold | n | names | median | ex-top-5% median | win | mean | mean ex-top-5 trades | median minus IWM | IS median (n) | OOS median (n) | IS / OOS ex-top-5% | placebo median | placebo p |',
           '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for name, mk in rs.items():
        for h in HS:
            if mk is None:
                ii, jj = np.nonzero(ELIG); sel = rng.choice(len(ii), min(len(ii), 400000), replace=False)
                ev = np.c_[ii[sel], jj[sel]]; d = stats(ev, h, placebo=False)
            else:
                ev = events(mk); d = stats(ev, h)
            if d is None: out.append(f'| {name} | {h} | <10 | | | | | | | | | | | | |'); continue
            f = lambda v: '' if v != v else f'{v:+.2%}'
            out.append(f"| {name} | {h} | {d['n']} | {d['names']} | {f(d['med'])} | {f(d['med_x5'])} | {d['win']:.0%} | {f(d['mean'])} | {f(d['mean_x5w'])} | "
                       f"{f(d['mkt'])} | {f(d['IS'])} ({d['nIS']}) | {f(d['OOS'])} ({d['nOOS']}) | {f(d['IS_x5'])} / {f(d['OOS_x5'])} | "
                       f"{f(d.get('plac', np.nan))} | {'' if 'p' not in d else format(d['p'], '.2f')} |")
        print(out[-1], flush=True)
    return out

out = [f'{idx[0].date()} .. {idx[-1].date()}; tickers {nC}; eligible name-days {ELIG.sum():,}; with shares outstanding {np.isfinite(PCT.values[ELIG]).mean():.0%}; '
       f'with IBorrowDesk fee {np.isfinite(FEE.values[ELIG]).mean():.0%}',
       'Returns per trade after costs (2 bp a side, +10 bp a side if 20-session dollar volume < $20M); entry next open, exit close of session h.',
       'placebo p = share of 300 random same-date eligible-name medians >= the rule median.', '']
out += table(rules, 'Squeeze setup: legs alone and combined') + ['']
out += table(rev, 'Reverse: covering finished after a rally (lower = fades)') + ['']
# top winners of the full combo
ev = events(rules['short interest + borrow + price']); r = R[20][ev[:, 0], ev[:, 1]]; ok = ~np.isnan(r)
top = sorted(zip(r[ok], ev[ok, 0], ev[ok, 1]), reverse=True)[:8]
out.append('Top 20-session winners, short interest + borrow + price: ' + ', '.join(f'{cols[j]} {idx[i].date()} {v:+.0%}' for v, i, j in top))
yrs = pd.Series(r[ok], index=idx[ev[ok, 0]].year)
out.append('By year (20 sessions) median / n: ' + ', '.join(f'{y} {g.median():+.1%}/{len(g)}' for y, g in yrs.groupby(level=0)))
print('\n'.join(out)); open(OUT + '.txt', 'w').write('\n'.join(out) + '\n')
