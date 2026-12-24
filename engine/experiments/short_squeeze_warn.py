"""Short-squeeze early warning (things_to_try: short-squeeze early warning).
Event: close >= 1.5 x the lowest close of the 10 sessions before it (an event <= 20 sessions after the previous event of the
name is the same run). Event date t = the session after that lowest close (first day of the run); at t-1: close >= $3 and
high short interest (published SI >= 15% of shares outstanding or days to cover >= 5). Splits (Polygon list, or a one-day close
ratio outside [0.25, 4]) inside the run void it.
Population (non-events): name-days with close >= $3 and high short interest, no split in [d-25, d+11], 2020+; y = an event starts
in [d+1, d+10]; name-days inside a run (event in [d-10, d]) are dropped. Signals known at the close of d (point in time):
  Polygon SI and days to cover, usable 8 sessions after settlement; SI / shares outstanding (EDGAR dei cover value, usable 10 days
  after its date; shares outstanding, not float: a lower bound on SI / float); SI change vs the previous report; FINRA daily short
  volume share (5-day mean, and its change vs 5 sessions earlier); SEC fails to deliver (max fails of the latest half-month file,
  usable 16 days after the half-month ends, x close / 20-day dollar volume); Nasdaq Reg SHO threshold list; 20-day close breakout,
  5-day return, relative volume (volume / median of the prior 20), price.
Score: L2 logistic on IS 2020-23 (winsorized, standardized on IS); alarm = score >= IS quantile; an alarm counts once per name per
10 sessions. Option signals (ThetaData EOD chain, one call per alarm, d-5..d+11) on top alarms: call/put volume ratio, IV of the
call nearest 1.1 x spot minus the put nearest 0.9 x spot (first expiration >= 20 days), ATM IV change over 5 sessions.
Uses: (a) call spread at the d+1 EOD quotes: long nearest spot at the ask, short nearest 1.3 x spot at the bid, first expiration
30-60 days out; sold d+11 (or the last session <= expiration) long at the bid, short at the ask; stock return same dates.
(b) Reg SHO short-stock lead (regsho_threshold_breakout_rows.csv treated, -r20) without flagged names.
Borrow fee / availability: no history, not used. Live: squeeze_score(date).
  deck-stack exec backend -- timeout 3h env THREADS=1 python -W ignore -m engine.experiments.short_squeeze_warn"""
import io, json, os, sys, urllib.request, zipfile, numpy as np, pandas as pd
from pathlib import Path
import engine.data as D
from engine.vol import implied_vol
SEC_UA = {'User-Agent': 'rotation-research william@webisoft.com'}   # SEC fair access: contact in UA
OUT = 'engine/reports/short_squeeze_warn'
IS_END, OPT_Q = '2024-01-01', .001
def say(*a): print(*a, flush=True)

def thr(d):   # as regsho_threshold_breakout.thr (that module runs its study on import)
    def build():
        try: txt = D._get(f'https://www.nasdaqtrader.com/dynamic/symdir/regsho/nasdaqth{d.replace("-", "")}.txt').decode()
        except Exception: return pd.DataFrame({'t': pd.Series(dtype=str)})
        rows = [l.split('|') for l in txt.splitlines()[1:] if l.count('|') >= 3]
        return pd.DataFrame({'t': [r[0] for r in rows if r[3] == 'Y']})
    return D._cached(f'regsho/{d}', build)
def sec_get(url):
    import time; time.sleep(0.12)
    for k in range(5):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers=SEC_UA), timeout=120).read()
        except Exception as e:
            if k == 4 or getattr(e, 'code', 500) < 500: raise
            time.sleep(3 ** k)
def shares_out(cik):   # as asr_initial_delivery.shares_out
    def build():
        try: j = json.loads(sec_get(f'https://data.sec.gov/api/xbrl/companyconcept/CIK{int(cik):010d}/dei/EntityCommonStockSharesOutstanding.json'))
        except Exception: return pd.DataFrame(columns=['end', 'val'])
        return pd.DataFrame([dict(end=u['end'], val=u['val']) for v in j['units'].values() for u in v], columns=['end', 'val'])
    s = D._cached(f'edgar/dei_shares/{int(cik)}', build)
    return s.assign(end=pd.to_datetime(s.end)).groupby('end').val.sum().sort_index()
def cik_of(t, cmap):
    if t in cmap: return cmap[t]
    def build():   # delisted names (BBBY...) are not in the SEC's current map
        try: r = D._polygon('/v3/reference/tickers', ticker=t, active='false', limit=10)
        except Exception: r = []
        return pd.DataFrame({'cik': [x.get('cik') for x in r if x.get('cik')]}, dtype=str)
    c = D._cached(f'studies/squeeze_cik/{t}', build)
    return c.cik.iloc[-1] if len(c) else None
def ftd_half(ym, h):   # SEC fails-to-deliver half-month file; raises (nothing cached) while not published
    def build():
        z = zipfile.ZipFile(io.BytesIO(sec_get(f'https://www.sec.gov/files/data/fails-deliver-data/cnsfails{ym}{h}.zip')))
        f = pd.read_csv(z.open(z.namelist()[0]), sep='|', dtype=str, encoding='latin1', on_bad_lines='skip')
        f.columns = [c.strip().upper() for c in f.columns]
        return pd.DataFrame({'d': pd.to_datetime(f['SETTLEMENT DATE'], format='%Y%m%d', errors='coerce'), 't': f['SYMBOL'],
                             'q': pd.to_numeric(f['QUANTITY (FAILS)'], errors='coerce')}).dropna()
    return D._cached(f'sec_ftd/{ym}{h}', build)
def eod_chain(t, a, b):   # every contract DTE <= 75, closing quotes and volume, sessions a..b, one ThetaData call
    def build():
        df = D._theta_call(lambda c: D._chain_frame(c.option_history_eod(symbol=t.replace('.', ''), expiration='*', max_dte=75,
                           start_date=a.date(), end_date=b.date())), f'eod {t} {a.date()}')
        cols = ['date', 'expiration', 'strike', 'right', 'bid', 'ask', 'volume']
        if df is None: return pd.DataFrame(columns=cols)
        df['date'] = pd.to_datetime(df['created' if 'created' in df else 'timestamp']).dt.tz_localize(None).dt.normalize()
        return df[cols]
    return D._cached(f'studies/squeeze_eod/{t}/{a:%Y%m%d}_{b:%Y%m%d}', build).astype(
        {'date': 'datetime64[ns]', 'expiration': 'datetime64[ns]', 'strike': float, 'bid': float, 'ask': float, 'volume': float})

def lagged(piv, idx, k):   # rows keyed by an event date -> usable k sessions later, ffilled <= 15 sessions
    p = idx.searchsorted(piv.index) + k; ok = p < len(idx)
    piv = piv[ok]; piv.index = idx[p[ok]]
    return piv[~piv.index.duplicated(keep='last')].reindex(idx).ffill(limit=15)
def build():
    si = pd.read_json('engine/.cache/short_interest_polygon.jsonl', lines=True)
    si = si[(si.short_interest > 0) & (pd.to_datetime(si.settlement_date) >= '2019-06-01')]
    uni = set(si.ticker[si.ticker.str.fullmatch(r'[A-Z]{1,5}')])
    L = []
    for p in sorted(Path('engine/.cache/grouped').glob('*.parquet')):
        if p.stem < '2019-08-01': continue
        g = pd.read_parquet(p, columns=['ticker', 'close', 'volume'])
        if len(g) < 2000: continue
        L.append(g[g.ticker.isin(uni)].assign(d=pd.Timestamp(p.stem)))
    L = pd.concat(L, ignore_index=True)
    C = L.pivot_table(index='d', columns='ticker', values='close', aggfunc='last').sort_index()
    V = L.pivot_table(index='d', columns='ticker', values='volume', aggfunc='last').reindex_like(C); del L
    idx, cols = C.index, C.columns; say('panel', C.shape, idx[0].date(), idx[-1].date())
    # splits: Polygon list + unlisted big one-day ratios
    sp = pd.read_parquet('engine/.cache/grouped_splits.parquet'); sp = sp[sp.ticker.isin(cols)]
    S = pd.DataFrame(False, index=idx, columns=cols)
    for t, d in zip(sp.ticker, pd.to_datetime(sp.date)):
        i = idx.searchsorted(d)
        if i < len(idx): S.iat[i, cols.get_loc(t)] = True
    r1 = C / C.ffill().shift(1); S = (S | (r1 < .25) | (r1 > 4)).astype(float)
    # short interest (published 8 sessions after settlement), SI change vs previous report
    si['d'] = pd.to_datetime(si.settlement_date); si = si[si.ticker.isin(cols)]
    piv = si.pivot_table(index='d', columns='ticker', values='short_interest', aggfunc='last').sort_index()
    chg = np.log(piv / piv.ffill().shift(1)).where(piv.notna())
    SI = lagged(piv, idx, 8).reindex(columns=cols); SICH = lagged(chg, idx, 8).reindex(columns=cols)
    DTC = lagged(si[si.avg_daily_volume > 0].pivot_table(index='d', columns='ticker', values='days_to_cover', aggfunc='last').sort_index(),
                 idx, 8).reindex(columns=cols)
    # shares outstanding (EDGAR dei), names that ever had SI >= 300k shares at >= $3
    big = SI.columns[((SI >= 3e5) & (C >= 3)).any()]
    cmap = json.load(open('engine/.cache/sec_ticker_cik.json')); SH = {}
    for n, t in enumerate(big):
        c = cik_of(t, cmap)
        if c is None: continue
        s = shares_out(c)
        if not len(s): continue
        s.index = s.index + pd.Timedelta(days=10); s = s[~s.index.duplicated(keep='last')]
        SH[t] = s.reindex(idx, method='ffill').where(lambda x: x > 0)
        if n % 500 == 0: say('shares', n, len(big))
    SIP = (SI / pd.DataFrame(SH, index=idx).reindex(columns=cols)).clip(upper=3)
    # FINRA daily short volume share
    def svs_build():
        out = []
        for p in sorted(Path('engine/.cache/finra').glob('CNMSshvol*.txt')):
            if p.stem[9:] < '20190801': continue
            f = pd.read_csv(p, sep='|', usecols=['Symbol', 'ShortVolume', 'TotalVolume'], dtype={'Symbol': str})
            f = f[f.Symbol.isin(uni)]; tv = pd.to_numeric(f.TotalVolume, errors='coerce')
            out.append(pd.DataFrame({'d': pd.Timestamp(p.stem[9:]), 't': f.Symbol, 'svs': (pd.to_numeric(f.ShortVolume, errors='coerce') / tv).astype('float32')})[tv > 0])
        return pd.concat(out, ignore_index=True)
    sv = D._cached('studies/squeeze_svs', svs_build)
    SV = sv.pivot_table(index='d', columns='t', values='svs', aggfunc='last').reindex(index=idx, columns=cols)
    SV5 = SV.rolling(5, 3).mean(); SVCH = SV5 - SV5.shift(5)
    # SEC fails to deliver
    F = []
    for m in pd.period_range('2019-08', idx[-1].strftime('%Y-%m'), freq='M'):
        for h, end in (('a', m.start_time + pd.Timedelta(days=14)), ('b', m.end_time.normalize())):
            try: f = ftd_half(m.strftime('%Y%m'), h)
            except Exception as e: say('ftd missing', m, h, str(e)[:60]); continue
            F.append(f[f.t.isin(cols)].groupby('t').q.max().rename(end + pd.Timedelta(days=16)))
    FT = lagged(pd.DataFrame(F).sort_index(), idx, 0).reindex(columns=cols)
    DV20 = (C * V).rolling(20, 10).mean()
    FTD = FT.fillna(0).where(FT.index.to_series().ge(FT.first_valid_index()), np.nan, axis=0) * C / DV20
    # Reg SHO threshold list (Nasdaq)
    RG = pd.DataFrame({d: pd.Series(True, index=thr(str(d.date())).t.unique()) for d in idx if d >= pd.Timestamp('2019-09-03')}).T
    RG = RG.reindex(index=idx, columns=cols).fillna(False).astype(float)
    # price / volume
    BRK = C / C.shift(1).rolling(20, 15).max() - 1
    RET5 = np.log(C / C.shift(5)); RV = np.log(V / V.shift(1).rolling(20, 10).median())
    feats = dict(lsip=np.log(SIP.clip(lower=1e-3)), sich=SICH, ldtc=np.log1p(DTC), svs5=SV5, svsch=SVCH, lftd=np.log1p(100 * FTD),
                 reg=RG, brk=BRK, ret5=RET5, lrv=RV, lpx=np.log(C))
    feats = {k: v.astype('float32') for k, v in feats.items()}
    for k in ('lsip', 'svs5', 'lftd'): feats[k + '_na'] = v = feats[k].isna().astype('float32')
    hi = (SIP >= .15) | (DTC >= 5)
    back = S.rolling(26, 1).max().astype(bool)
    near = back | S[::-1].rolling(12, 1).max()[::-1].shift(-1).fillna(0).astype(bool)
    pop = rowmask((C >= 3) & hi & ~near, idx >= pd.Timestamp('2019-12-15'))
    # events
    Cv, Sv, Pv = C.values, S.values, ((C >= 3) & hi).values
    cross = (C / C.shift(1).rolling(10, 1).min() >= 1.5).values
    EV = np.zeros(C.shape, bool); runs = []
    for j in range(C.shape[1]):
        last = -99
        for k in np.nonzero(cross[:, j])[0]:
            if k < 10 or np.isnan(Cv[k - 10:k, j]).all(): continue
            b = k - 10 + int(np.nanargmin(Cv[k - 10:k, j]))
            if b + 1 - last <= 20 or not Pv[b, j] or Sv[b:k + 2, j].any(): continue
            EV[b + 1, j] = True; last = b + 1; runs.append(dict(t=cols[j], d=idx[b + 1], cross=idx[k], base=Cv[b, j], peak=np.nanmax(Cv[b:k + 11, j]),
                                                  sip=SIP.iat[b, j], dtc=DTC.iat[b, j]))
    EVd = pd.DataFrame(EV, index=idx, columns=cols)
    late = EVd.astype(float).rolling(11, 1).max().astype(bool)
    Y = EVd.astype(float)[::-1].rolling(10, 1).max()[::-1].shift(-1)   # event in [d+1, d+10]
    lab_end = idx[-12]
    pop = rowmask(pop & ~late, idx <= lab_end)
    return dict(C=C, idx=idx, cols=cols, feats=feats, pop=pop, Y=Y, EV=EVd, runs=pd.DataFrame(runs), hi=hi, back=back, lab_end=lab_end)
def rowmask(df, m): return df.mul(pd.Series(m, index=df.index), axis=0).astype(bool)

def long_frame(P):
    m = P['pop'].values; ii, jj = np.nonzero(m)
    X = pd.DataFrame({k: v.values[ii, jj] for k, v in P['feats'].items()})
    X['d'] = P['idx'][ii]; X['t'] = P['cols'][jj]; X['y'] = P['Y'].values[ii, jj]; X['i'] = ii; X['j'] = jj
    return X
FEATS = ['lsip', 'sich', 'ldtc', 'svs5', 'svsch', 'lftd', 'reg', 'brk', 'ret5', 'lrv', 'lpx', 'lsip_na', 'svs5_na', 'lftd_na']
def fit(X, mask, l2=10.0):
    A = X.loc[mask, FEATS]; tr = {}
    for k in FEATS:
        q = (0, 1) if k == 'reg' or k.endswith('_na') else (.01, .99)   # rare flags must not be winsorized away
        lo, hi = A[k].quantile(q[0]), A[k].quantile(q[1]); c = A[k].clip(lo, hi); tr[k] = (lo, hi, c.mean(), c.std() or 1.0)
    Z = np.c_[np.ones(mask.sum()), np.column_stack([zf(A[k], tr[k]) for k in FEATS])]; y = X.loc[mask, 'y'].values
    w = np.zeros(Z.shape[1]); R = l2 * np.diag(np.r_[0, np.ones(len(FEATS))])
    for _ in range(25):
        p = 1 / (1 + np.exp(-Z @ w)); w -= np.linalg.solve((Z * (p * (1 - p))[:, None]).T @ Z + R, Z.T @ (p - y) + R @ w)
    return dict(w=w, tr=tr)
def zf(x, t):
    lo, hi, mu, sd = t
    return np.nan_to_num((np.clip(np.asarray(x, float), lo, hi) - mu) / sd)
def score_long(X, M): return M['w'][0] + sum(M['w'][n + 1] * zf(X[k], M['tr'][k]) for n, k in enumerate(FEATS))
def score_panel(P, M):
    s = M['w'][0] + sum(M['w'][n + 1] * zf(P['feats'][k].values, M['tr'][k]) for n, k in enumerate(FEATS))
    return pd.DataFrame(s, index=P['idx'], columns=P['cols'])
def auc(s, y):
    r = pd.Series(s).rank().values; n1 = y.sum(); n0 = len(y) - n1
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0) if n1 and n0 else np.nan

def evaluate(P, A, lo, hi):
    """A: alarm panel (bool, already & pop). Metrics for alarm dates / event dates in [lo, hi)."""
    idx = P['idx']; rows = (idx >= pd.Timestamp(lo)) & (idx < pd.Timestamp(hi)) & (idx <= P['lab_end'])
    Av = A.values; prev = pd.DataFrame(Av.astype(float)).shift(1).rolling(10, 1).max().fillna(0).values.astype(bool)
    new = Av & ~prev & rows[:, None]
    yv = P['Y'].values[new]; months = len(pd.PeriodIndex(idx[rows], freq='M').unique())
    ei, ej = np.nonzero(P['EV'].values & rows[:, None]); leads = []
    for i, j in zip(ei, ej):
        w = np.nonzero(Av[max(i - 10, 0):i, j])[0]
        leads.append(10 - w[0] if len(w) else np.nan)   # i - first alarm in [i-10, i-1]
    leads = np.array(leads, float)
    return dict(alarms=int(new.sum()), per_month=new.sum() / months, precision=yv.mean() if len(yv) else np.nan,
                fa_month=(yv == 0).sum() / months, events=len(leads), recall=np.isfinite(leads).mean() if len(leads) else np.nan,
                lead_med=np.nanmedian(leads) if np.isfinite(leads).any() else np.nan, new=new)
def fmt(name, r):
    return (f'{name:28s} alarms {r["alarms"]:5d} ({r["per_month"]:5.1f}/mo) precision {r["precision"]:6.1%} false alarms/mo {r["fa_month"]:5.1f} '
            f'| events {r["events"]:4d} recall {r["recall"]:6.1%} lead median {r["lead_med"]:.0f} sessions')

def opt_feats(t, d, d5, S, S5, q):
    def iv_at(day, spot):
        a = q[q.date == day]; a = a[(a.bid > 0) & (a.ask > 0)]
        e = a.expiration[(a.expiration - day).dt.days >= 20]
        if not len(e): return np.nan, np.nan
        a = a[a.expiration == e.min()]; T = (e.min() - day).days / 365; a = a.assign(m=(a.bid + a.ask) / 2)
        def iv(right, k):
            b = a[a.right == right]
            if not len(b): return np.nan
            r = b.iloc[np.abs(b.strike.values - k).argmin()]
            return float(implied_vol(r.m, spot, r.strike, T, right))
        return np.nanmean([iv('C', spot), iv('P', spot)]), iv('C', 1.1 * spot) - iv('P', .9 * spot)
    v = q[q.date == d].groupby('right').volume.sum()
    atm, skew = iv_at(d, S); atm5, _ = iv_at(d5, S5)
    return dict(cpv=(v.get('C', 0) + 1) / (v.get('P', 0) + 1), skew=skew, atm=atm, atm_ch=atm - atm5)
def call_spread(q, d0, d1, S0):
    a = q[(q.date == d0) & (q.right == 'C')]
    ex = a.expiration[((a.expiration - d0).dt.days >= 30) & ((a.expiration - d0).dt.days <= 60)]
    if not len(ex): return 'no 30-60d expiration'
    e = ex.min(); a = a[a.expiration == e].set_index('strike'); al = a[a.ask > 0]
    if not len(al): return 'no entry quote'
    kl = al.index[np.abs(al.index - S0).argmin()]; sh = a[(a.index > kl) & (a.bid > 0)]
    if not len(sh): return 'no short leg'
    ks = sh.index[np.abs(sh.index - 1.3 * S0).argmin()]; debit = al.ask[kl] - sh.bid[ks]
    if not debit > 0: return 'bad debit'
    d1 = min(d1, e); b = q[(q.date <= d1) & (q.right == 'C') & (q.expiration == e)]
    b = b[b.date == b.date.max()].set_index('strike')
    if b.date.max() <= d0 or kl not in b.index or ks not in b.index: return 'no exit quote'
    return dict(debit=debit / S0, opt=(b.bid[kl] - b.ask[ks]) / debit - 1, d_exit=b.date.max(), dte=(e - d0).days)

_P = None
def squeeze_score(date):
    """Ranked high-short-interest tickers for `date` (last session <= date): score from the IS 2020-23 fit, features known at
    that close; alarm = score >= the IS top-0.5% cut. For dates before 2024 the model itself saw those labels (in-sample)."""
    global _P
    if _P is None:
        P = build(); X = long_frame(P); M = fit(X, (X.d < IS_END).values)
        _P = (P, M, np.quantile(score_long(X[X.d < IS_END], M), .995))
    P, M, cut = _P
    i = P['idx'].searchsorted(pd.Timestamp(date), side='right') - 1
    m = ((P['C'].iloc[i] >= 3) & P['hi'].iloc[i] & ~P['back'].iloc[i]).values   # pop without the look-ahead filters (later splits, labels)
    f = pd.DataFrame({k: v.iloc[i].values[m] for k, v in P['feats'].items()}, index=P['cols'][m])
    f['score'] = score_long(f, M); f['alarm'] = f.score >= cut
    return f.sort_values('score', ascending=False).assign(date=P['idx'][i])

if __name__ == '__main__':
    P = build(); idx = P['idx']; out = []
    ru = P['runs']; ru['oos'] = ru.d >= IS_END
    out.append(f'universe {P["C"].shape[1]} tickers, {idx[0].date()}..{idx[-1].date()}; labels to {P["lab_end"].date()}')
    out.append(f'events {len(ru)} (IS {(~ru.oos).sum()}, OOS {ru.oos.sum()}); by year {ru.d.dt.year.value_counts().sort_index().to_dict()}')
    for t, a, b in (('GME', '2021-01-01', '2021-02-15'), ('AMC', '2021-05-01', '2021-06-30'), ('BBBY', '2022-07-15', '2022-08-31')):
        r = ru[(ru.t == t) & (ru.d >= a) & (ru.d <= b)]
        out.append(f'sanity {t} {a[:7]}: ' + ('; '.join(f'event {x.d.date()} base {x.base:.2f} peak {x.peak:.2f} SI/shares {x.sip:.0%} DTC {x.dtc:.1f}'
                                                       for x in r.itertuples()) or 'NOT LABELLED'))
    X = long_frame(P); X = X[X.d >= '2020-01-01']; isr = (X.d < IS_END).values
    out.append(f'population name-days IS {isr.sum()} (base rate {X.y[isr].mean():.2%}), OOS {(~isr).sum()} (base rate {X.y[~isr].mean():.2%})')
    out.append('\nIS medians, y=1 vs y=0: ' + ', '.join(f'{k} {X.loc[isr & (X.y == 1), k].median():+.3f}/{X.loc[isr & (X.y == 0), k].median():+.3f}' for k in FEATS[:11]))
    models = {'all IS 2020-23': isr, 'IS ex-2021': isr & (X.d.dt.year != 2021).values}
    res = {}
    for name, mask in models.items():
        M = fit(X, mask); s = score_long(X, M); SP = score_panel(P, M)
        out.append(f'\n== model fit on {name} (n {mask.sum()}, events-ahead {X.y[mask].sum():.0f})')
        out.append('  coef (per IS sd): ' + ', '.join(f'{k} {w:+.2f}' for k, w in zip(FEATS, M['w'][1:])))
        out.append(f'  AUC IS {auc(s[isr], X.y.values[isr]):.3f} | IS ex-2021 {auc(s[mask], X.y.values[mask]):.3f} | OOS {auc(s[~isr], X.y.values[~isr]):.3f}')
        for q in (.001, .005, .02):
            cut = np.quantile(s[mask], 1 - q); A = (SP >= cut) & P['pop']
            for lab, lo, hi in (('IS', '2020-01-01', IS_END), ('IS ex-2021', '2020-01-01', IS_END), ('OOS', IS_END, '2099')):
                if lab == 'IS ex-2021':
                    A2 = rowmask(A, idx.year != 2021); P2 = dict(P, EV=rowmask(P['EV'], idx.year != 2021)); r = evaluate(P2, A2, lo, hi)
                    m2 = len(pd.PeriodIndex(idx[(idx >= lo) & (idx < hi) & (idx.year != 2021)], freq='M').unique())
                    r['per_month'] = r['alarms'] / m2; r['fa_month'] = r['fa_month'] * 48 / m2
                else: r = evaluate(P, A, lo, hi)
                out.append(fmt(f'  top {q:.1%} {lab}', r)); res[(name, q, lab)] = r
            res[(name, q, 'panel')] = A
        res[(name, 'M')] = M; res[(name, 'SP')] = SP
    # simple rule
    rule = P['pop'] & (P['feats']['lrv'] >= np.log(3)) & (P['feats']['brk'] >= 0)
    out.append('\n== simple rule: high SI & relative volume >= 3x & 20-day closing high')
    for lab, lo, hi in (('IS', '2020-01-01', IS_END), ('OOS', IS_END, '2099')): out.append(fmt(f'  rule {lab}', evaluate(P, rule, lo, hi)))
    yr = []
    for y in range(2020, idx[-1].year + 1):
        r = evaluate(P, res[('all IS 2020-23', .005, 'panel')], f'{y}-01-01', f'{y + 1}-01-01')
        yr.append(f'{y}: alarms {r["alarms"]} prec {r["precision"]:.0%} events {r["events"]} recall {r["recall"]:.0%}')
    out.append('\nby year, top 0.5% (all-IS fit): ' + ' | '.join(yr))
    # (a) option signals + call spread on top alarms
    M = res[('all IS 2020-23', 'M')]; A = res[('all IS 2020-23', OPT_Q, 'panel')]
    new = evaluate(P, A, '2020-01-01', '2099')['new']; ii, jj = np.nonzero(new); C = P['C']; rows, miss = [], []
    say('option legs', len(ii))
    for n, (i, j) in enumerate(sorted(zip(ii, jj))):
        t = P['cols'][j]
        if i < 5 or i + 11 >= len(idx): continue
        d, d5, d0, d1 = idx[i], idx[i - 5], idx[i + 1], idx[i + 11]
        r = dict(kind='alarm', t=t, d=d, y=P['Y'].iat[i, j], score=float(res[('all IS 2020-23', 'SP')].iat[i, j]),
                 stk=C.iat[i + 11, j] / C.iat[i + 1, j] - 1, **{k: float(v.iat[i, j]) for k, v in P['feats'].items() if not k.endswith('_na')})
        try:
            q = eod_chain(t, d5, d1)
            if not len(q): miss.append('no options'); rows.append(r); continue
            r.update(opt_feats(t, d, d5, C.iat[i, j], C.iat[i - 5, j], q))
            cs = call_spread(q, d0, d1, C.iat[i + 1, j])
            if isinstance(cs, str): miss.append(cs)
            else:
                r.update(cs); dx = cs['d_exit']
                r['stk'] = C.at[dx, t] / C.iat[i + 1, j] - 1 if dx in C.index else r['stk']
        except Exception as e: miss.append('error'); print('skip', t, d.date(), str(e)[:80], file=sys.stderr, flush=True)
        rows.append(r)
        if n % 50 == 0: say(n, t, d.date(), len(rows))
    R = pd.DataFrame(rows); R['oos'] = R.d >= IS_END
    out.append(f'\n== (a) top {OPT_Q:.1%} alarms (all-IS fit): {len(R)}; skipped legs {pd.Series(miss).value_counts().to_dict()}')
    def st(v):
        v = v.dropna() * 100
        if not len(v): return 'n 0'
        top = v.nlargest(max(1, len(v) // 20))
        return (f'n {len(v):4d} median {v.median():+7.1f}% win {(v > 0).mean():4.0%} sum {v.sum():+8.0f} sum ex-top5% {v.sum() - top.sum():+8.0f} '
                f'worst {v.min():+6.0f} best {v.max():+6.0f}')
    for lab, g in (('IS', R[~R.oos]), ('OOS', R[R.oos])):
        out.append(f'  {lab}: call spread (% of debit) {st(g.get("opt", pd.Series(dtype=float)))}')
        out.append(f'  {lab}: stock d+1..exit          {st(g.stk)}')
        if 'opt' in g: out.append(f'  {lab}: stock, same rows as spreads  {st(g.stk[g.opt.notna()])}')
    if 'skew' in R:
        o = R[R.atm.notna() & ~R.oos]
        out.append(f'  option signals at alarm, IS hit vs miss medians (n {o.y.sum():.0f}/{(o.y == 0).sum()}): ' + ', '.join(
            f'{k} {o.loc[o.y == 1, k].median():+.3f}/{o.loc[o.y == 0, k].median():+.3f}' for k in ('cpv', 'skew', 'atm', 'atm_ch')))
        for k in ('cpv', 'skew', 'atm_ch'):
            c = o[k].median(); f = R[R.atm.notna()]
            out.append(f'  stage-2 {k} >= IS median {c:+.3f}: IS precision {f.y[~f.oos & (f[k] >= c)].mean():.1%} vs {f.y[~f.oos].mean():.1%} (n {(~f.oos & (f[k] >= c)).sum()}) | '
                       f'OOS {f.y[f.oos & (f[k] >= c)].mean():.1%} vs {f.y[f.oos].mean():.1%} (n {(f.oos & (f[k] >= c)).sum()}) | spread median {f.opt[f[k] >= c].median() * 100:+.1f}% vs {f.opt.median() * 100:+.1f}%')
    # (b) Reg SHO short-stock lead without flagged names
    E = pd.read_csv('engine/reports/regsho_threshold_breakout_rows.csv', parse_dates=['d'])
    E = E[(E.kind == 'treated') & (E.d >= '2020-01-01')].dropna(subset=['r20']).copy(); E['short'] = -E.r20; E['oos'] = E.d >= IS_END
    A5 = res[('all IS 2020-23', .005, 'panel')]; A5r = A5.astype(float).rolling(6, 1).max().astype(bool); HI = P['hi'] & (P['C'] >= 3)
    look = lambda Pn, t, d: bool(Pn.at[d, t]) if t in Pn.columns and d in Pn.index else False
    E['flag_alarm'] = [look(A5r, t, d) for t, d in zip(E.t, E.d)]; E['flag_hisi'] = [look(HI, t, d) for t, d in zip(E.t, E.d)]
    out.append('\n== (b) Reg SHO threshold join after breakout, short stock 20 sessions (no borrow cost), 2020+')
    for px in (0, 10):
        e = E[E.px >= px]
        for name, m in (('all', np.ones(len(e), bool)), ('ex score alarm [d-5,d] (top 0.5%)', ~e.flag_alarm.values), ('ex high SI at d', ~e.flag_hisi.values)):
            g = e[m]
            out.append(f'  px>={px:2d} {name:36s} {st(g.short)} | IS median {g.short[~g.oos].median() * 100:+.1f}% OOS median {g.short[g.oos].median() * 100:+.1f}% (n {g.oos.sum()}) | losses <= -50%: {(g.short <= -.5).sum()}')
        w = e.nsmallest(5, 'short')
        out.append(f'  px>={px:2d} worst 5: ' + '; '.join(f'{x.t} {x.d.date()} {x.short:+.0%} alarm {x.flag_alarm} hiSI {x.flag_hisi}' for x in w.itertuples()))
    out.append('\nLimitations: borrow fee / availability (no history) missing; SI / shares outstanding, not float; FINRA short volume share is '
               'of off-exchange reported volume only; option quotes are closing EOD (not 15:50); Reg SHO list is Nasdaq only.')
    print('\n'.join(out)); open(OUT + '.txt', 'w').write('\n'.join(out) + '\n')
    ev = ru.assign(kind='event')
    pd.concat([ev, R], ignore_index=True).to_csv(OUT + '_rows.csv.tmp', index=False); os.replace(OUT + '_rows.csv.tmp', OUT + '_rows.csv')
