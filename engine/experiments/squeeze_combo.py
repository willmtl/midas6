"""Combined detection: volume, option skew / IV and borrow on top of the squeeze alarm (log 187 tested option features on 101 alarms
only). Events: first day in the top-2% alarm (squeeze_entry3 'first', 2020+). Per event, ThetaData EOD chain (DTE <= 75) for
sessions d-5..d+11 (W.eod_chain, cached; closing quotes) -> W.opt_feats: call/put volume, skew (IV 10% OTM call - IV 10% OTM put,
first expiry >= 20 days), ATM IV and its 5-session change; plus option / stock share volume. Other inputs known on day d: alarm
score, short-interest days to cover, relative volume, FINRA short-volume share, 5-day return, breakout, IBorrowDesk fee and shares available; retail attention
from EODHD daily news sentiment (per ticker, 2020+, cached): articles d-4..d vs the 60 sessions before, and their mean sentiment;
EODHD open-market insider purchases (Form 4 code P, >= $25k, all filers to 2026-12-11; copied from backend/_alt/insider.parquet):
dollars bought and distinct buyers, reported in the 90 days to d. Float (squeeze_float: 10-K cover public float / price x shares,
from its filing date): float shares, SI / float, daily share turnover of the float. Borrow utilisation proxy (no utilisation data):
SI shares / (SI shares + IBorrowDesk shares available). Retail order flow (Boehmer-Jones-Zhang-Zhang): Polygon trades d-4..d,
off-exchange (exchange 4) prints with a sub-penny price above / below the half cent = retail buys / sells -> retail share of volume
and retail buy-sell imbalance. Reddit mentions: not tested (Arctic Shift API down 2026-12-25; dated WSB archives gated).
(a) one L2 logistic (W.fit) on IS 2020-23 events for the log 187 label (+50% in 10 sessions) -> AUC and top-third precision, IS / OOS,
    against the alarm score alone; per-feature hit / miss medians.
(b) squeeze_entry3's long entry (buy the next open) on events in the IS top third of the combined score vs all events.
  deck-stack exec backend -- timeout 6h env THREADS=1 python -u -W ignore -m engine.experiments.squeeze_combo"""
import json, os, sys, requests, concurrent.futures as cf, numpy as np, pandas as pd
import engine.experiments.short_squeeze_warn as W
import engine.experiments.squeeze_entry as E
import engine.experiments.squeeze_entry3 as E3
import engine.experiments.squeeze_fade as F
import engine.experiments.squeeze_float as SF
OUT = 'engine/reports/squeeze_combo'
COLS = ['score', 'ldtc', 'lrv', 'svs5', 'ret5', 'brk', 'lcpv', 'skew', 'atm', 'atm_ch', 'loptv', 'lfee', 'lav', 'lnews', 'newsch', 'sent', 'lins', 'nins',
        'lflt', 'lsif', 'lturn', 'util', 'rshare', 'rimb',
        'opt_na', 'svs5_na', 'fee_na']

def news(t):
    """EODHD daily news count and normalized sentiment (days with no article are absent)."""
    def build():
        j = requests.get('https://eodhd.com/api/sentiments', timeout=120, params={'s': f'{t}.US', 'from': '2019-09-01', 'to': '2026-12-31',
                         'api_token': os.environ['EODHD_API_KEY'], 'fmt': 'json'}).json()
        return pd.DataFrame(next(iter(j.values()), []) if isinstance(j, dict) else [], columns=['date', 'count', 'normalized'])
    n = W.D._cached(f'studies/squeeze_sent/{t}', build); return n.assign(date=pd.to_datetime(n.date)).set_index('date').sort_index()

def retail(t, day):
    """Polygon trades for one session -> total volume and BJZZ retail buy / sell volume (aggregated per page: meme days run to millions)."""
    def build():
        key = os.environ['POLYGON_API_KEY']; url = f'https://api.polygon.io/v3/trades/{t}?timestamp={day:%Y-%m-%d}&limit=50000&apiKey={key}'
        v = b = s = 0.
        while url:
            j = json.loads(W.D._get(url)); x = pd.DataFrame(j.get('results') or [], columns=['price', 'size', 'exchange'])
            z = np.round(x.price.values * 1e4) % 100; r = x.exchange.values == 4   # hundredths of a cent
            v += x['size'].sum(); b += x['size'].values[r & (z > 60)].sum(); s += x['size'].values[r & (z > 0) & (z < 40)].sum()
            url = j.get('next_url') and j['next_url'] + '&apiKey=' + key
        return pd.DataFrame([dict(vol=v, buy=b, sell=s)])
    return W.D._cached(f'studies/squeeze_retail/{t}/{day:%Y%m%d}', build).iloc[0]

if __name__ == '__main__':
    Q = E.panels(); Q['DV20'] = E.dv20(Q); P = Q['P']; idx, cols, C = Q['idx'], Q['cols'], Q['C']
    FE, AV = F.borrow(idx, cols); SPL = E.splits(C); n = len(idx)
    T = E3.events(Q, FE); T = T[(T.univ == 'q2%') & (T.trig == 'first') & (T.i >= 5) & (T.i + 12 < n)].reset_index(drop=True)
    F.say('events', len(T))
    IB = pd.read_parquet(W.D.ROOT / 'studies' / 'squeeze_insider.parquet').assign(rd=lambda x: np.maximum(pd.to_datetime(x.date), pd.to_datetime(x.reportDate)),  # later of the two: no look-ahead
                                                                       usd=lambda x: x.transactionAmount * x.transactionPrice)
    IB = dict(tuple(IB[IB.usd >= 25000].groupby('code')))
    SIP = np.exp(P['feats']['lsip']).where(P['feats']['lsip_na'] == 0); FR = SF.float_frac(Q, SIP); cmap = json.load(open('engine/.cache/sec_ticker_cik.json'))
    days = sorted({(cols[x.j], idx[i]) for x in T.itertuples() for i in range(x.i - 4, x.i + 1)})
    def safe_retail(td):
        try: return td, retail(*td)
        except Exception as e: print('skip retail', td[0], td[1].date(), str(e)[:80], file=sys.stderr, flush=True)
    with cf.ThreadPoolExecutor(8) as ex: RT = dict(z for z in ex.map(safe_retail, days) if z)
    F.say('retail days', len(RT), 'of', len(days))
    rows = []
    for k, x in enumerate(T.itertuples()):
        i, j, t = x.i, x.j, cols[x.j]; d = idx[i]
        r = dict(i=i, j=j, t=t, d=d, y=P['Y'].iat[i, j], score=float(Q['SP'].iat[i, j]), fee=FE[i, j], av=AV[i, j],
                 **{f: float(P['feats'][f].iat[i, j]) for f in ('ldtc', 'lrv', 'svs5', 'ret5', 'brk')})
        try:
            q = W.eod_chain(t, idx[i - 5], idx[i + 11])
            if len(q):
                r.update(W.opt_feats(t, d, idx[i - 5], C.iat[i, j], C.iat[i - 5, j], q))
                r['optv'] = q.loc[q.date == d, 'volume'].sum()
        except Exception as e: print('skip', t, d.date(), str(e)[:80], file=sys.stderr, flush=True)
        try:
            nw = news(t); a, b = nw.loc[idx[i - 4]:d], nw.loc[idx[i - 64]:idx[i - 5]] if i >= 64 else nw.iloc[:0]
            r.update(lnews=np.log1p(a['count'].sum()), newsch=np.log1p(a['count'].sum()) - np.log1p(b['count'].sum() / 12),
                     sent=np.average(a.normalized, weights=a['count']) if len(a) else 0.)
        except Exception as e: print('skip', t, d.date(), str(e)[:80], file=sys.stderr, flush=True)
        a = IB.get(t, pd.DataFrame(columns=['rd', 'usd', 'ownerCik'])); a = a[a.rd.between(d - pd.Timedelta(days=90), d)]
        r.update(lins=np.log1p(a.usd.sum()), nins=float(a.ownerCik.nunique()))
        cik = W.cik_of(t, cmap); sh = W.shares_out(cik).loc[:d] if cik else pd.Series(dtype=float)
        if len(sh) and np.isfinite(FR.iat[i, j] * SIP.iat[i, j]):
            si, fl = SIP.iat[i, j] * sh.iat[-1], FR.iat[i, j] * sh.iat[-1]
            r.update(lflt=np.log(fl), lsif=np.log(si / fl), lturn=np.log(Q['DV20'].iat[i, j] / C.iat[i, j] / fl),
                     util=si / (si + AV[i, j]) if np.isfinite(AV[i, j]) else np.nan)
        rt = [RT[(t, idx[h])] for h in range(i - 4, i + 1) if (t, idx[h]) in RT]
        if rt:
            v, b, s_ = (sum(z[c] for z in rt) for c in ('vol', 'buy', 'sell'))
            r.update(rshare=(b + s_) / v if v else np.nan, rimb=(b - s_) / (b + s_) if b + s_ else 0.)
        rows.append(r)
        if k % 100 == 0: F.say(k, t, d.date())
    R = pd.DataFrame(rows); R['oos'] = R.d >= F.IS_END
    dv = Q['DV20'].values[R.i, R.j] / C.values[R.i, R.j]   # 20-session average share volume
    R['lcpv'] = np.log(R.get('cpv', np.nan)); R['loptv'] = np.log1p(100 * R.get('optv', np.nan) / dv)
    R['lfee'] = np.log1p(R.fee); R['lav'] = np.log1p(R.av)
    R['opt_na'] = R.lcpv.isna().astype(float); R['svs5_na'] = R.svs5.isna().astype(float); R['fee_na'] = R.lfee.isna().astype(float)
    for c in COLS:
        if c not in R: R[c] = np.nan
    W.FEATS = COLS; isr = ~R.oos.values & R.y.notna().values
    M = W.fit(R, isr); R['combo'] = W.score_long(R, M)
    out = [f'events {len(R)} (IS {(~R.oos).sum()}, OOS {R.oos.sum()}), with options {R.lcpv.notna().mean():.0%}, base rate IS '
           f'{R.y[~R.oos].mean():.1%} OOS {R.y[R.oos].mean():.1%}', '\n(a) detection, IS | OOS']
    cut = {k: R.loc[isr, k].quantile(2 / 3) for k in ('score', 'combo')}
    for k in ('score', 'combo'):
        a = [f'AUC {W.auc(g[k].values, g.y.values):.3f} top-third precision {g.y[g[k] >= cut[k]].mean():5.1%} (n {(g[k] >= cut[k]).sum()})'
             for g in (R[~R.oos & R.y.notna()], R[R.oos & R.y.notna()])]
        out.append(f'  {k:6s} {a[0]} | {a[1]}')
    out.append('  weights: ' + ', '.join(f'{c} {w:+.2f}' for c, w in zip(COLS, M['w'][1:])))
    out.append('  hit / miss medians (IS | OOS): ' + '; '.join(
        f'{c} ' + ' | '.join(f'{g.loc[g.y == 1, c].median():+.2f}/{g.loc[g.y == 0, c].median():+.2f}' for g in (R[~R.oos], R[R.oos]))
        for c in ('ldtc', 'lrv', 'svs5', 'lcpv', 'skew', 'atm', 'atm_ch', 'loptv', 'lfee', 'lav', 'lnews', 'newsch', 'sent', 'lins', 'nins', 'lflt', 'lsif', 'lturn', 'util', 'rshare', 'rimb')))
    top = R.combo >= cut['combo']
    Te = pd.concat([T.loc[R.index].assign(univ='all'), T.loc[R.index[top]].assign(univ='combo top third')])
    S = E3.simulate(Te, Q, FE, SPL); S['oos'] = S.d >= F.IS_END
    out.append('\n(b) buy the next open, per config: median IS | OOS (n)')
    for key, g in S.groupby(['time', 'stop', 'target']):
        out.append(f'  time {key[0]:2d} stop -{key[1]:.0%} target {f"+{key[2]:.0%}" if key[2] else "none":5s} ' + '  '.join(
            f'{u}: {h.r[~h.oos].median():+6.1%} | {h.r[h.oos].median():+6.1%} (n {(~h.oos).sum()}/{h.oos.sum()})' for u, h in g.groupby('univ')))
    for u, h in S[(S.time == 10) & (S.stop == .25) & (S.target == .3)].groupby('univ'):
        for nm, z in (('IS', h[~h.oos]), ('OOS', h[h.oos])): out.append(f'  {u} time 10 stop -25% target +30% ' + F.line(nm, F.stats(z)))
    R.to_csv(f'{OUT}_rows.csv', index=False)
    txt = '\n'.join(out); open(f'{OUT}.txt', 'w').write(txt + '\n'); print(txt)
