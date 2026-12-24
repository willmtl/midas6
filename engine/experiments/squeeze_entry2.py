"""Short-squeeze entry, round 2 (things_to_try: short-squeeze entry, round 2). Round 1: squeeze_entry (log 188, refuted).
Steps (run in order; each caches what the next needs in engine/.cache/studies/squeeze_entry2/):
  daily     (a) precision filters on the round-1 watchlist + trigger grid: shares outstanding (float proxy, SEC dei, +10 days),
            short interest rising between FINRA reports, Nasdaq Reg SHO threshold list, fails-to-deliver rising (latest half-month
            vs 15 sessions before), Reg SHO + rising FTD. Same grid / exits / costs as round 1; choice fit on IS 2020-23.
            Also writes the name-days for `intraday` and the daily confirmations for `options`.
  intraday  (b) Polygon 5m bars on watchlist name-days (top-10 score in the 10 sessions before, day high above the prior-day high:
            a necessary condition of both rules, so the prefilter adds no look-ahead). Rules: break of the prior-day high (PH);
            break of max(first-30-min high, prior-day high) from 10:00 (ORB). Stop-buy fill at max(level, bar open), entries before
            15:30; intraday relative volume = volume so far / (20-session median daily volume x share of the session elapsed), checked
            at the breakout bar only. Stops: breakout-bar low, day low so far, -8%, -12%; on the entry day the stop is checked before
            the target on the bars after the breakout bar; later days as round 1 (daily bars, gap fills). Time stop = close of
            session T after the entry day.
  options   (c) call structures only after a confirmation: round-1 daily trigger (top-10 watchlist, n 10, +5%, 3x volume, close in the
            top half) or the IS-chosen intraday trigger (before 15:50). Entry 15:50 on the trigger day: long call nearest spot at the
            ask, short call nearest spot x 1.2 / 1.3 at the bid (or none); first expiration >= 7 / >= 14 calendar days. Exits at 15:50
            (long at the bid, short at the ask): time 5 sessions, time 10 sessions, or the session after the end-of-day mark first
            reaches 2x the debit (else time 10); capped at the last session <= expiration (intrinsic from the 15:50 spot if no
            quote on that day). ThetaData serial (THREADS=1): end-of-day chain per trade, 5m chains on entry / exit days.
  report    writes engine/reports/squeeze_entry2.txt (the .md is written by hand from it).
  deck-stack exec backend -- timeout 3h env THREADS=1 python -W ignore -m engine.experiments.squeeze_entry2 <step>"""
import itertools, json, os, signal, sys, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import engine.data as D
import engine.experiments.short_squeeze_warn as W
import engine.experiments.squeeze_entry as SE
say, stats, line, IS_END = SE.say, SE.stats, SE.line, SE.IS_END
CD = Path('engine/.cache/studies/squeeze_entry2'); OUT = 'engine/reports/squeeze_entry2'
NY = 'America/New_York'

def put(name, df):
    CD.mkdir(parents=True, exist_ok=True); p = CD / f'{name}.parquet'
    df.to_parquet(f'{p}.tmp'); os.replace(f'{p}.tmp', p)
def get(name): return pd.read_parquet(CD / f'{name}.parquet')
def csv(df, name):
    df.to_csv(f'{OUT}_{name}.csv.tmp', index=False); os.replace(f'{OUT}_{name}.csv.tmp', f'{OUT}_{name}.csv')
def obj(r):   # round-1 objective: mean after dropping the top 5% of trades
    r = np.sort(r); k = max(1, len(r) // 20); return r[:-k].mean()

def volume(Q):
    L = []
    for p in sorted(Path('engine/.cache/grouped').glob('*.parquet')):
        d = pd.Timestamp(p.stem)
        if d < Q['idx'][0] or d > Q['idx'][-1]: continue
        g = pd.read_parquet(p, columns=['ticker', 'volume']); g = g[g.ticker.isin(Q['cols'])].drop_duplicates('ticker', keep='last')
        L.append(pd.Series(g.volume.values, index=g.ticker.values, name=d))
    return pd.DataFrame(L).reindex(index=Q['idx'], columns=Q['cols']).astype('float32')

def shares(tickers, idx):
    cmap = json.load(open('engine/.cache/sec_ticker_cik.json')); SH = {}
    for t in tickers:
        c = W.cik_of(t, cmap)
        if c is None: continue
        s = W.shares_out(c)
        if not len(s): continue
        s.index = s.index + pd.Timedelta(days=10); s = s[~s.index.duplicated(keep='last')].sort_index()
        SH[t] = s.reindex(idx, method='ffill').where(lambda x: x > 0)
    return pd.DataFrame(SH, index=idx)

FILTERS = {'none': lambda T: np.ones(len(T), bool), 'shares<10M': lambda T: T.sh < 1e7, 'shares<25M': lambda T: T.sh < 2.5e7,
           'shares<50M': lambda T: T.sh < 5e7, 'SI rising': lambda T: T.sich > 0, 'SI +25%': lambda T: T.sich > np.log(1.25),
           'Reg SHO': lambda T: T.reg > 0, 'FTD rising': lambda T: (T.lftd > 0) & (T.lftd > T.lftd15),
           'Reg SHO + FTD rising': lambda T: (T.reg > 0) & (T.lftd > 0) & (T.lftd > T.lftd15)}

def step_daily():
    Q = SE.panels(); Q['DV20'] = SE.dv20(Q); say('panels', Q['C'].shape)
    T, path = SE.build_trades(Q); T['oos'] = T.d >= IS_END
    F = Q['P']['feats']; ii, jj = T.i.values, T.j.values
    for k in ('sich', 'reg', 'lftd'): T[k] = F[k].values[ii, jj]
    T['lftd15'] = F['lftd'].values[np.maximum(ii - 15, 0), jj]
    SH = shares(sorted(set(T.t)), Q['idx']).reindex(columns=Q['cols']); T['sh'] = SH.values[ii, jj]
    say('candidate triggers', len(T), 'with shares', T.sh.notna().mean())
    exits = list(itertools.product(('open', 'close'), SE.STOPS, SE.TRAILS, SE.TARGETS, SE.TIMES))
    R = {ex: SE.simulate(T, path, *ex) for ex in exits}; say('simulated', len(exits))
    res = []
    for fn, f in FILTERS.items():
        fm = np.asarray(f(T), bool)
        for watch, n, x, v, q, g in itertools.product(SE.WATCH, SE.NS, SE.XS, SE.VS, SE.QS, SE.GAPS):
            m = (T.ret >= x) & (T.rv >= v) & (T.rng >= q) & ((T.gap == 1) | (g == 0)) & fm
            m &= (T[f'rk{n}'] <= int(watch[3:])) if watch.startswith('top') else (T[f'sc{n}'] >= Q['cuts'][watch])
            sel = SE.cooldown(T, m.values); o = T.oos.values[sel]
            if (~o).sum() < 20: continue
            for ex in exits:
                r = R[ex][sel]; ok = np.isfinite(r); ri, ro = r[ok & ~o], r[ok & o]
                if len(ri) < 20: continue
                res.append(dict(filt=fn, watch=watch, n=n, x=x, v=v, q=q, gap=g, entry=ex[0], stop=ex[1], trail=ex[2], target=ex[3],
                                time=ex[4], n_is=len(ri), obj_is=obj(ri), med_is=np.median(ri), n_oos=len(ro),
                                obj_oos=obj(ro) if len(ro) >= 10 else np.nan, med_oos=np.median(ro) if len(ro) else np.nan))
    G = pd.DataFrame(res); csv(G, 'filter_grid'); say('configs', len(G))
    out = [f'== (a) precision filters on the watchlist + round-1 trigger grid ({len(T)} candidate triggers, {T.sh.notna().mean():.0%} with '
           f'shares outstanding; configs need >= 20 IS trades; pick = best IS ex-top-5% mean)']
    rows = []
    def block(fn, c, lab):
        fm = np.asarray(FILTERS[fn](T), bool)
        m = (T.ret >= c['x']) & (T.rv >= c['v']) & (T.rng >= c['q']) & ((T.gap == 1) | (c['gap'] == 0)) & fm
        w, n = c['watch'], c['n']
        m &= (T[f'rk{n}'] <= int(w[3:])) if w.startswith('top') else (T[f'sc{n}'] >= Q['cuts'][w])
        sel = SE.cooldown(T, m.values); r = R[(c['entry'], c['stop'], c['trail'], c['target'], c['time'])][sel]
        X = T.loc[sel].assign(r=r)[np.isfinite(r)]
        out.append(lab)
        for o, l in ((False, 'IS 2020-23'), (True, 'OOS 2024+')): out.append('    ' + line(l, stats(X.r[X.oos == o], X.d[X.oos == o])))
        rows.append(X.assign(filt=fn, cfg=lab.strip()))
    for fn in FILTERS:
        g = G[G.filt == fn].sort_values('obj_is', ascending=False)
        if not len(g): out.append(f'\n{fn}: no config with >= 20 IS trades'); continue
        c = g.iloc[0]; h = g.head(100)
        out.append(f'\n{fn}: {len(g)} configs; IS median > 0 in {(g.med_is > 0).mean():.1%}; top-100 IS configs: OOS median > 0 in '
                   f'{(h.med_oos > 0).mean():.0%}, OOS ex-top-5% > 0 in {(h.obj_oos > 0).mean():.0%}, best OOS median {h.med_oos.max():+.1%}')
        block(fn, c, f'  IS pick {c.watch} n{c.n} x{c.x:.0%} v{c.v} q{c.q} gap{c.gap} {c.entry} stop{c.stop:.0%} trail{c.trail:.0%} '
                     f'target{c.target:.0%} time{c.time}')
        block(fn, SE.BEST, '  round-1 best config + filter')
    X = pd.concat(rows, ignore_index=True); csv(X.drop(columns=['i', 'j']), 'filter_rows')
    CD.mkdir(parents=True, exist_ok=True); open(CD / 'part_a.txt', 'w').write('\n'.join(out) + '\n'); print('\n'.join(out))
    # daily confirmations for options: top-10 watchlist, n 10, +5%, 3x volume, close in the top half
    m = (T.ret >= .05) & (T.rv >= 3) & (T.rng >= .5) & (T.rk10 <= 10)
    conf = T.loc[SE.cooldown(T, m.values), ['t', 'd', 'oos']].assign(src='daily'); say('daily confirmations', len(conf))
    put('conf_daily', conf.reset_index(drop=True))
    # intraday name-days: top-10 in the 10 sessions before, high above the prior-day high, prior close >= $1, DV20 >= $1M, no split
    C, Hi = Q['C'].values, Q['H'].values; idx, cols = Q['idx'], Q['cols']
    rk = Q['RK'].shift(1).rolling(10, 1).min().values
    S = SE.splits(Q['C']); Sw = pd.DataFrame(S).rolling(23, 1).max().shift(-21).fillna(1).values.astype(bool)
    with np.errstate(invalid='ignore'):
        nd = (rk <= 10) & (Hi > np.roll(Hi, 1, 0)) & (np.roll(C, 1, 0) >= 1) & (Q['DV20'].values >= 1e6) & ~Sw
    nd[:25] = False; nd[len(idx) - 2:] = False
    a, b = np.nonzero(nd)
    V = volume(Q); VM = V.shift(1).rolling(20, 10).median().values
    N = pd.DataFrame(dict(i=a, j=b, t=cols[b], d=idx[a], ph=Hi[a - 1, b], vm=VM[a, b], rk10_10=rk[a, b],
                          rk5_5=Q['RK'].shift(1).rolling(5, 1).min().values[a, b]))
    N['oos'] = N.d >= IS_END
    k = np.arange(0, SE.H + 1); r = np.minimum(a[:, None] + k, len(idx) - 1); valid = (a[:, None] + k) < len(idx)
    for nm, A in (('o', Q['O'].values), ('h', Hi), ('l', Q['L'].values), ('c', C)):
        for kk in k: N[f'{nm}{kk}'] = np.where(valid[:, kk], A[r[:, kk], b], np.nan)
    say('intraday name-days', len(N), 'IS', (~N.oos).sum()); put('namedays', N)

def fetch_5m(t, d):
    try: return D.bars_5m(t, str(d.date()))
    except Exception: return None

def step_intraday():
    N = get('namedays'); CAL = D.bars('QQQ').index
    with ThreadPoolExecutor(8) as ex: B = list(ex.map(lambda r: fetch_5m(r[0], r[1]), zip(N.t, N.d)))
    say('fetched', sum(b is not None and len(b) > 0 for b in B), 'of', len(N))
    ev = []
    for n, (x, b) in enumerate(zip(N.itertuples(), B)):
        if b is None or len(b) < 10 or not x.vm > 0: continue
        tm = (b.index.hour * 60 + b.index.minute).values; o, h, l, c, v = (b[k].values.astype(float) for k in ('open', 'high', 'low', 'close', 'volume'))
        cv = np.cumsum(v); el = np.clip((tm + 5 - 570) / 390, 1 / 78, 1)
        or_hi = h[tm < 600].max() if (tm < 600).any() else np.nan
        for rule, lev, start in (('PH', x.ph, 570), ('ORB', max(or_hi, x.ph), 600)):
            if not np.isfinite(lev): continue
            ks = np.nonzero((h > lev) & (tm >= start) & (tm < 930))[0]
            if not len(ks): continue
            k = ks[0]; e = max(lev, o[k])
            ev.append(dict(n=n, i=x.i, j=x.j, rule=rule, t=x.t, d=x.d, oos=x.oos, time=tm[k], e=e, rvi=cv[k] / (x.vm * el[k]), barlow=l[k],
                           daylow=l[:k + 1].min(), lo_after=l[k + 1:].min() if k + 1 < len(b) else np.inf, hi_after=h[k:].max(),
                           c0=c[-1], c1550=o[tm == 950][0] if (tm == 950).any() else np.nan, rk10_10=x.rk10_10, rk5_5=x.rk5_5))
    E = pd.DataFrame(ev); say('intraday triggers', len(E))
    P = {q: N[[f'{q}{k}' for k in range(SE.H + 1)]].values[E.n.values] for q in 'ohlc'}   # column 0 = entry day
    def sim(stop, trail, target, time):
        e = E.e.values
        st = E.barlow.values if stop == 'bar' else E.daylow.values if stop == 'daylow' else e * (1 + stop)
        st = np.minimum(st, e * 0.999); out = np.full(len(e), np.nan); done = np.zeros(len(e), bool)
        hit = E.lo_after.values <= st; out[hit] = st[hit]; done |= hit
        tg = e * (1 + target)
        if target: ht = ~done & (E.hi_after.values >= tg); out[ht] = tg[ht]; done |= ht
        hw = np.maximum(e, E.hi_after.values); last = E.c0.values.copy()
        for k in range(1, time + 1):
            o, h, l, c = (P[q][:, k] for q in 'ohlc'); ok = ~done & np.isfinite(c)
            s = np.maximum(st, hw * (1 - trail)) if trail else st
            gs = ok & (o <= s); hs = ok & ~gs & (l <= s); out[gs] = o[gs]; out[hs] = s[hs]; done |= gs | hs
            if target:
                ok2 = ok & ~done; gt = ok2 & (o >= tg); ht = ok2 & ~gt & (h >= tg); out[gt] = o[gt]; out[ht] = tg[ht]; done |= gt | ht
            live = ok & ~done; hw = np.where(live, np.maximum(hw, h), hw); last = np.where(live, c, last)
        rest = ~done; out[rest] = last[rest]
        return out / e - 1 - np.where(e >= 5, .005, .015)
    exits = list(itertools.product(('bar', 'daylow', -.08, -.12), (0, .15, .25), (0, .30, .50), (5, 10)))
    R = {ex: sim(*ex) for ex in exits}
    res, SEL = [], {}
    for watch, rule, rv in itertools.product(('top5 n5', 'top10 n10'), ('PH', 'ORB'), (0, 1.5, 3)):
        m = (E.rule == rule) & ((E.rk5_5 <= 5) if watch == 'top5 n5' else (E.rk10_10 <= 10)) & (E.rvi >= rv)
        sel = SE.cooldown(E, m.values); o = E.oos.values[sel]; SEL[(watch, rule, rv)] = sel
        for ex in exits:
            r = R[ex][sel]; ri, ro = r[~o], r[o]
            if len(ri) < 40: continue
            res.append(dict(watch=watch, rule=rule, rv=rv, stop=str(ex[0]), trail=ex[1], target=ex[2], time=ex[3], n_is=len(ri), obj_is=obj(ri),
                            med_is=np.median(ri), n_oos=len(ro), obj_oos=obj(ro) if len(ro) >= 10 else np.nan,
                            med_oos=np.median(ro) if len(ro) else np.nan))
    G = pd.DataFrame(res).sort_values('obj_is', ascending=False); csv(G, 'intraday_grid')
    c = G.iloc[0]; h = G.head(100); sel = SEL[(c.watch, c.rule, c.rv)]
    stop = c.stop if c.stop in ('bar', 'daylow') else float(c.stop)
    X = E.loc[sel].assign(r=R[(stop, c.trail, c.target, c.time)][sel]); csv(X, 'intraday_rows')
    out = [f'== (b) intraday entry: {len(N)} watchlist name-days (top-10 in the 10 sessions before, high above prior-day high), '
           f'{len(E)} rule triggers, {len(G)} configs with >= 40 IS trades',
           f'IS pick: watch {c.watch} rule {c.rule} intraday rel. volume >= {c.rv} stop {c.stop} trail {c.trail:.0%} target {c.target:.0%} time {c.time}']
    for o, l in ((False, 'IS 2020-23'), (True, 'OOS 2024+')): out.append('    ' + line(l, stats(X.r[X.oos == o], X.d[X.oos == o])))
    out.append(f'top-100 IS configs: OOS median > 0 in {(h.med_oos > 0).mean():.0%}, OOS ex-top-5% > 0 in {(h.obj_oos > 0).mean():.0%}; '
               f'best OOS median {h.med_oos.max():+.1%}; IS median > 0 in {(G.med_is > 0).mean():.1%} of all configs')
    for rule in ('PH', 'ORB'):
        g = G[G.rule == rule]
        if len(g): out.append(f'  best IS {rule}: IS ex-top-5% {g.obj_is.iloc[0]:+.2%} median {g.med_is.iloc[0]:+.1%} | OOS ex-top-5% '
                              f'{g.obj_oos.iloc[0]:+.2%} median {g.med_oos.iloc[0]:+.1%} n {g.n_oos.iloc[0]}')
    for t, a, b in (('GME', '2021-01-01', '2021-02-28'), ('AMC', '2021-05-01', '2021-06-30'), ('BBBY', '2022-07-15', '2022-08-31')):
        y = X[(X.t == t) & (X.d >= a) & (X.d <= b)]
        out.append(f'  {t} {a[:7]}: ' + ('; '.join(f'{z.d.date()} {z.r:+.0%}' for z in y.itertuples()) or 'no trade'))
    open(CD / 'part_b.txt', 'w').write('\n'.join(out) + '\n'); print('\n'.join(out))
    put('conf_intraday', X[X.time < 950][['t', 'd', 'oos']].assign(src='intraday').reset_index(drop=True))

def capped(f, *a, s=240):   # _theta_call waits forever on a busy key: give up on one request after s seconds
    def boom(*_): raise TimeoutError
    signal.signal(signal.SIGALRM, boom); signal.alarm(s)
    try: return f(*a)
    finally: signal.alarm(0)

def chain_at(t, d, e, hm='15h50min', right='C'):
    try: q = capped(D.chain_5m, t, str(d.date()), str(e.date()))
    except Exception: return None
    if q is None or not len(q): return None
    return q[(q.right == right) & (q.timestamp == pd.Timestamp(d).tz_localize(NY) + pd.Timedelta(hm))].set_index('strike')

def spot1550(t, d):
    b = fetch_5m(t, d)
    if b is None or not len(b): return np.nan
    tm = b.index.hour * 60 + b.index.minute
    return float(b.open[tm == 950].iloc[0]) if (tm == 950).any() else np.nan

def step_options():
    CAL = D.bars('QQQ').index
    conf = pd.concat([get('conf_daily'), get('conf_intraday')]).drop_duplicates(['t', 'd']).sort_values('d').reset_index(drop=True)
    say('confirmations', len(conf), conf.src.value_counts().to_dict())
    rows, miss = [], {}
    def m_(k): miss[k] = miss.get(k, 0) + 1
    for n, x in enumerate(conf.itertuples()):
        if n % 25 == 0:   # deck-stack exec returns output only at the end: progress also goes to a file
            with open(CD / 'options.log', 'a') as lf: print(pd.Timestamp.now(), n, len(conf), x.t, x.d.date(), len(rows), miss, file=lf)
        k = CAL.get_loc(x.d); end = CAL[min(k + 12, len(CAL) - 1)]
        try: ec = capped(W.eod_chain, x.t, x.d, end)
        except TimeoutError: m_('eod timeout'); continue
        except Exception: m_('eod error'); continue
        if ec is None or not len(ec): m_('no options'); continue
        if 'right' in ec: ec = ec[ec.right.astype(str).str.upper().str.startswith('C')]
        s0 = spot1550(x.t, x.d)
        if not np.isfinite(s0): m_('no spot'); continue
        exps = pd.Series(sorted(ec.expiration.unique()))
        for dmin in (7, 14):
            e = exps[exps >= x.d + pd.Timedelta(days=dmin)]
            if not len(e): m_('no expiry'); continue
            e = pd.Timestamp(e.iloc[0]); q0 = chain_at(x.t, x.d, e)
            if q0 is None or not len(q0): m_('no 15:50 chain'); continue
            q0 = q0[q0.ask > 0]
            if not len(q0): m_('no ask'); continue
            kl = q0.index[np.abs(q0.index - s0).argmin()]
            last = CAL[CAL <= e][-1]; days = CAL[(CAL > x.d) & (CAL <= last)]
            if not len(days): continue
            Q1 = {}
            for w in (0, .2, .3):
                if w:
                    qs = q0[(q0.index > kl) & (q0.bid > 0)]
                    if not len(qs): continue
                    ks = qs.index[np.abs(qs.index - s0 * (1 + w)).argmin()]; debit = q0.ask[kl] - q0.bid[ks]
                else: ks, debit = None, q0.ask[kl]
                if not debit > 0: continue
                g = ec[ec.expiration == e]; L_ = g[g.strike == kl].drop_duplicates('date').set_index('date').bid
                S_ = g[g.strike == ks].drop_duplicates('date').set_index('date').ask if ks is not None else pd.Series(0.0, index=L_.index)
                mark = (L_ - S_.reindex(L_.index)).reindex(days)
                hit = mark[mark >= 2 * debit].index
                xd = {'time5': days[min(4, len(days) - 1)], 'time10': days[min(9, len(days) - 1)]}
                xd['2x'] = days[min(days.get_loc(hit[0]) + 1, len(days) - 1)] if len(hit) else xd['time10']
                for rule, d1 in xd.items():
                    if d1 not in Q1: Q1[d1] = chain_at(x.t, d1, e)
                    q1 = Q1[d1]
                    if q1 is not None and kl in q1.index and (ks is None or ks in q1.index):
                        val = q1.bid[kl] - (0 if ks is None else q1.ask[ks])
                    elif d1 == last:
                        s1 = spot1550(x.t, d1); val = max(s1 - kl, 0) - (0 if ks is None else max(s1 - ks, 0))
                        if not np.isfinite(val): m_('no exit'); continue
                    else: m_('no exit quote'); continue
                    rows.append(dict(t=x.t, d=x.d, src=x.src, oos=x.oos, dte=dmin, w=w, exit=rule, d_exit=d1, spot=s0, kl=kl, ks=ks,
                                     debit=debit / s0, r=val / debit - 1, stock=spot1550(x.t, d1) / s0 - 1))
    R = pd.DataFrame(rows); csv(R, 'options_rows'); put('options', R)
    CD.joinpath('options_meta.json').write_text(json.dumps(dict(miss=miss, n=len(conf), src=conf.src.value_counts().to_dict())))
    say('option rows', len(R), miss)

def step_sell():
    """Other side after confirmation: bear call spread (sell the lower strike at the bid, buy the upper at the ask; buy back at
    ask/bid; r on max risk = width - credit) and long ATM put (ask in, bid out). Exits after 5 or 10 sessions or at expiry."""
    CAL = D.bars('QQQ').index
    O = get('options'); rows = []
    for (t, d, src, oos, dmin), g in O[(O.w == 0) & (O.exit == 'time5')].groupby(['t', 'd', 'src', 'oos', 'dte']):
        s0 = g.spot.iloc[0]
        exps = pd.Series(sorted(W.eod_chain(t, d, CAL[min(CAL.get_loc(d) + 12, len(CAL) - 1)]).expiration.unique()))
        e = pd.Timestamp(exps[exps >= d + pd.Timedelta(days=int(dmin))].iloc[0])
        last = CAL[CAL <= e][-1]; days = CAL[(CAL > d) & (CAL <= last)]
        xd = {'time5': days[min(4, len(days) - 1)], 'time10': days[min(9, len(days) - 1)], 'expiry': last}
        qc, qp = chain_at(t, d, e), chain_at(t, d, e, right='P')
        if qc is None or qp is None: continue
        s_last = spot1550(t, last)
        for rule, d1 in xd.items():
            c1 = None if rule == 'expiry' else chain_at(t, d1, e); p1 = None if rule == 'expiry' else chain_at(t, d1, e, right='P')
            s1 = s_last if rule == 'expiry' else spot1550(t, d1)
            for lo, hi in ((0, .2), (0, .3), (.2, .4)):
                k1 = qc[qc.bid > 0].index; k1 = k1[np.abs(k1 - s0 * (1 + lo)).argmin()] if len(k1) else None
                k2 = qc[(qc.index > (k1 or 0)) & (qc.ask > 0)].index
                if k1 is None or not len(k2): continue
                k2 = k2[np.abs(k2 - s0 * (1 + hi)).argmin()]; credit = qc.bid[k1] - qc.ask[k2]; risk = k2 - k1 - credit
                if not (credit > 0 and risk > 0): continue
                if c1 is not None and k1 in c1.index and k2 in c1.index and c1.ask[k1] > 0: cost = c1.ask[k1] - c1.bid[k2]
                elif rule == 'expiry' and np.isfinite(s1): cost = max(s1 - k1, 0) - max(s1 - k2, 0)
                else: continue
                rows.append(dict(t=t, d=d, src=src, oos=oos, dte=dmin, kind=f'bear call spread +{lo:.0%}/+{hi:.0%}', exit=rule,
                                 r=(credit - cost) / risk, prem=credit / s0, stock=s1 / s0 - 1))
            for lo, hi in ((0, .2), (.2, .4)):   # bull put spread: sell the upper put at the bid, buy the lower at the ask
                k1 = qp[qp.bid > 0].index; k1 = k1[np.abs(k1 - s0 * (1 - lo)).argmin()] if len(k1) else None
                k2 = qp[(qp.index < (k1 or 0)) & (qp.ask > 0)].index
                if k1 is None or not len(k2): continue
                k2 = k2[np.abs(k2 - s0 * (1 - hi)).argmin()]; credit = qp.bid[k1] - qp.ask[k2]; risk = k1 - k2 - credit
                if not (credit > 0 and risk > 0): continue
                if p1 is not None and k1 in p1.index and k2 in p1.index and p1.ask[k1] > 0: cost = p1.ask[k1] - p1.bid[k2]
                elif rule == 'expiry' and np.isfinite(s1): cost = max(k1 - s1, 0) - max(k2 - s1, 0)
                else: continue
                rows.append(dict(t=t, d=d, src=src, oos=oos, dte=dmin, kind=f'bull put spread -{lo:.0%}/-{hi:.0%}', exit=rule,
                                 r=(credit - cost) / risk, prem=credit / s0, stock=s1 / s0 - 1))
            for lo in (0, .2):   # covered call: stock at the 15:50 price + 0.5% round trip, call sold at the bid, bought back at the ask
                kc = qc[qc.bid > 0].index
                if not len(kc) or not np.isfinite(s1): continue
                kc = kc[np.abs(kc - s0 * (1 + lo)).argmin()]
                if c1 is not None and kc in c1.index and c1.ask[kc] > 0: cv = c1.ask[kc]
                elif rule == 'expiry': cv = max(s1 - kc, 0)
                else: continue
                rows.append(dict(t=t, d=d, src=src, oos=oos, dte=dmin, kind=f'covered call +{lo:.0%}', exit=rule,
                                 r=(s1 - cv) / (s0 - qc.bid[kc]) - 1.005, prem=qc.bid[kc] / s0, stock=s1 / s0 - 1))
            kp = qp[qp.ask > 0].index
            if not len(kp): continue
            kp = kp[np.abs(kp - s0).argmin()]; debit = qp.ask[kp]
            if p1 is not None and kp in p1.index: val = p1.bid[kp]
            elif rule == 'expiry' and np.isfinite(s1): val = max(kp - s1, 0)
            else: continue
            rows.append(dict(t=t, d=d, src=src, oos=oos, dte=dmin, kind='long ATM put', exit=rule, r=val / debit - 1,
                             prem=debit / s0, stock=s1 / s0 - 1))
    R = pd.DataFrame(rows); csv(R, 'sell_rows')
    out = [f'== (e)+(f) premium selling and puts after confirmation: {R.groupby(["t", "d"]).ngroups} confirmations priced']
    for (src, dte, kind, ex), g in R.groupby(['src', 'dte', 'kind', 'exit']):
        out.append(f'{src} {kind} first expiry >= {dte}d, exit {ex} (premium median {g.prem.median():.1%} of spot)')
        for o, l in ((False, 'IS 2020-23'), (True, 'OOS 2024+')):
            h = g[g.oos == o]
            if len(h): out.append('    ' + line(l, stats(h.r, h.d)) + f' | worst 1% {h.r.quantile(.01):+.0%}')
    txt = '\n'.join(out); open(f'{OUT}_sell.txt', 'w').write(txt + '\n'); print(txt)

def step_report():
    a = open(CD / 'part_a.txt').read(); b = open(CD / 'part_b.txt').read(); O = json.loads(CD.joinpath('options_meta.json').read_text())
    R = get('options')
    out = [a, b, f'== (c) call structures after confirmation: {O["n"]} confirmations {O["src"]}, skipped {O["miss"]}']
    for (src, dte, w, ex), g in R.groupby(['src', 'dte', 'w', 'exit']):
        out.append(f'{src} {"long call" if w == 0 else f"spread ATM/+{w:.0%}"} first expiry >= {dte}d, exit {ex}  '
                   f'(debit median {g.debit.median():.1%} of spot)')
        for o, l in ((False, 'IS 2020-23'), (True, 'OOS 2024+')):
            h = g[g.oos == o]; out.append('    ' + line(l, stats(h.r, h.d)) + (f' | stock median {h.stock.median():+.1%}' if len(h) else ''))
    snap = sorted(Path('engine/.cache/borrow').glob('*.parquet'))
    out.append(f'\n== (d) IBKR borrow snapshots on disk: {len(snap)} ({", ".join(p.stem for p in snap[-3:])}); run '
               f'engine/experiments/borrow_snapshot.py daily to build history')
    txt = '\n'.join(out); open(f'{OUT}.txt', 'w').write(txt + '\n'); print(txt)

if __name__ == '__main__':
    {'daily': step_daily, 'intraday': step_intraday, 'options': step_options, 'report': step_report, 'sell': step_sell}[sys.argv[1]]()
