"""Short-squeeze detection and entry with IBorrowDesk borrow history (things_to_try: short-squeeze entry; prior logs 187-189).
Borrow features (IB stock loan via IBorrowDesk, D.borrow()), all lagged one session (the value at day d is the last snapshot dated
before d, ffilled <= 5 days): lfee = log1p(fee %), fch5 / fch20 = its 5 / 20-session change, lavail = log1p(available shares),
ach5 = its 5-session change, adraw = lavail - its 60-session max (availability collapse / utilization proxy), spike = fee >= 2x its
20-session median and >= 5%, bor_na = no borrow row.
1) Detection: the log-187 L2 logistic (short_squeeze_warn) with and without the borrow features, fit IS 2020-23, OOS 2024+.
2) Entry: squeeze_entry's trigger / exit grid with watchlists from the borrow model (top-k rank, IS score cuts), from the 187 model
(prefix o) and pure borrow triggers on high-SI names in the N sessions up to d (bspike: fee spike; bsq: fee +50% and available
shares halved over 5 sessions; bhot: fee >= 20%). Grid fit on IS only (objective: IS mean ex-top-5%, n >= 40).
3) Live: squeeze_borrow_entries(date).
Ticker join: IBorrowDesk files carry IB's latest symbol; panel ticker t is matched to t, else to t+'Q' (BBBY -> BBBYQ); duplicate
conids on one ticker-date keep the highest conid.
  deck-stack exec backend -- timeout 2h python -u -W ignore -m engine.experiments.squeeze_borrow"""
import itertools, os, numpy as np, pandas as pd
import engine.data as D
import engine.experiments.short_squeeze_warn as W
import engine.experiments.squeeze_entry as E
OUT = 'engine/reports/squeeze_borrow'
IS_END = W.IS_END
F187 = list(W.FEATS)
FB = F187 + ['lfee', 'fch5', 'fch20', 'lavail', 'ach5', 'adraw', 'spike', 'bor_na']
BWATCH = ['bspike', 'bsq', 'bhot']
OWATCH = ['o' + w for w in E.WATCH]
# IS winner of the run (refuted OOS, see engine/reports/squeeze_borrow.md); default of squeeze_borrow_entries
BEST = dict(watch='bspike', n=10, x=.15, v=3, q=.75, gap=0, entry='close', stop=-.20, trail=0, target=0, time=20)
say = E.say

def use(F): W.FEATS[:] = F   # W's fit / score functions read the module-level feature list

def borrow_feats(idx, cols):
    p = D.ROOT / 'iborrowdesk' / 'usa.parquet'
    if not p.exists(): D.borrow()
    B = pd.read_parquet(p, columns=['date', 'ticker', 'conid', 'fee', 'available'], filters=[('date', '>=', idx[0] - pd.Timedelta(days=90))])
    have, cs = set(B.ticker.cat.categories), set(cols)
    m = {t: t for t in cols if t in have}
    m.update({t + 'Q': t for t in cols if t not in have and t + 'Q' in have and t + 'Q' not in cs})
    B = B[B.ticker.isin(list(m))]; B = B.assign(t=B.ticker.astype(str).map(m)).sort_values(['date', 't', 'conid'])
    B = B.drop_duplicates(['date', 't'], keep='last'); say('borrow rows', len(B), 'tickers matched', len(m))
    def piv(c):
        x = B.pivot(index='date', columns='t', values=c)
        return x.reindex(x.index.union(idx)).ffill(limit=5).reindex(index=idx, columns=cols).shift(1)
    FE, AV = piv('fee'), piv('available'); lf, la = np.log1p(FE), np.log1p(AV)
    f = dict(lfee=lf, fch5=lf - lf.shift(5), fch20=lf - lf.shift(20), lavail=la, ach5=la - la.shift(5), adraw=la - la.rolling(60, 10).max(),
             spike=((FE >= 2 * FE.rolling(20, 10).median()) & (FE >= 5)).astype(float), bor_na=lf.isna().astype(float))
    trig = dict(bspike=f['spike'] > 0, bsq=(f['fch5'] >= np.log(1.5)) & (f['ach5'] <= np.log(.5)), bhot=FE >= 20)
    return {k: v.astype('float32') for k, v in f.items()}, trig

def setup():
    """Panels, both models (fit IS 2020-23), entry panels Q with the borrow model's watchlist."""
    P = W.build(); idx, cols = P['idx'], P['cols']
    bf, trig = borrow_feats(idx, cols); P['feats'].update(bf)
    X = W.long_frame(P); X = X[X.d >= '2020-01-01']; isr = (X.d < IS_END).values
    C = P['C'].astype('float32'); elig = (C >= 3) & P['hi'] & ~P['back']
    mods = {}
    for name, F in (('187', F187), ('borrow', FB)):
        use(F); M = W.fit(X, isr); s = W.score_long(X, M); SP = W.score_panel(P, M)
        mods[name] = dict(F=F, M=M, s=s, SP=SP, cuts={'q0.5%': np.quantile(s[isr], .995), 'q2%': np.quantile(s[isr], .98),
                                                     'q0.1%': np.quantile(s[isr], .999)})
    use(F187)
    O, Hi, Lo = E.ohl(cols, idx)
    Q = dict(P=P, C=C, O=O, H=Hi, L=Lo, LRV=P['feats']['lrv'], idx=idx, cols=cols, trig=trig)
    for pre, name in (('', 'borrow'), ('o', '187')):
        SP = mods[name]['SP'].where(elig)
        Q[pre + 'SP'] = SP; Q[pre + 'RK'] = SP.rank(axis=1, ascending=False, method='first'); Q[pre + 'cuts'] = mods[name]['cuts']
    Q['DV20'] = E.dv20(Q)
    return P, X, isr, mods, Q

def add_cols(T, Q):
    for n in E.NS:
        T[f'ork{n}'] = Q['oRK'].shift(1).rolling(n, 1).min().values[T.i, T.j]
        T[f'osc{n}'] = Q['oSP'].shift(1).rolling(n, 1).max().values[T.i, T.j]
        for w in BWATCH: T[f'{w}{n}'] = Q['trig'][w].astype(float).rolling(n, 1).max().values[T.i, T.j] > 0   # borrow already lagged
    for k in ('lfee', 'fch5', 'ach5', 'adraw'): T[k] = Q['P']['feats'][k].values[T.i, T.j]
    return T

def select2(T, Q, watch, n, x, v, q, gap):
    if watch not in BWATCH and not watch.startswith('o'): return E.select(T, Q, watch, n, x, v, q, gap)
    m = (T.ret >= x) & (T.rv >= v) & (T.rng >= q) & ((T.gap == 1) | (gap == 0))
    if watch in BWATCH: m &= T.hi & T[f'{watch}{n}']
    elif watch.startswith('otop'): m &= T[f'ork{n}'] <= int(watch[4:])
    else: m &= T[f'osc{n}'] >= Q['ocuts'][watch[1:]]
    return E.cooldown(T, m.values)

_S = None
def squeeze_borrow_entries(date, cfg=None):
    """Triggers at the close of `date` (last session <= date) for the IS-chosen config of this study: ticker, day return, relative
    volume, close-in-range, borrow fee / changes (previous day's snapshot), watchlist rank / score, exits to use. Entry next open (or
    this close, 15:50 proxy). Uses the cached panels and IBorrowDesk export: refresh them first for live use."""
    global _S
    cfg = cfg or BEST
    if _S is None: _S = setup()[4]
    Q = _S; i = Q['idx'].searchsorted(pd.Timestamp(date), side='right') - 1; n = cfg['n']
    C, O, Hi, Lo = (Q[k].iloc[i] for k in ('C', 'O', 'H', 'L')); pc = Q['C'].iloc[i - 1]; bf = Q['P']['feats']
    f = pd.DataFrame(dict(ret=C / pc - 1, rv=np.exp(Q['LRV'].iloc[i]), rng=((C - Lo) / (Hi - Lo)).where(Hi > Lo, 1.0), gap=O > pc, close=C,
                          dv20=Q['DV20'].iloc[i], hi=Q['P']['hi'].iloc[i], fee=np.expm1(bf['lfee'].iloc[i]), fch5=bf['fch5'].iloc[i],
                          ach5=bf['ach5'].iloc[i], rank=Q['RK'].iloc[i - n:i].min(), score=Q['SP'].iloc[i - n:i].max(),
                          orank=Q['oRK'].iloc[i - n:i].min(), oscore=Q['oSP'].iloc[i - n:i].max()))
    m = (f.ret >= cfg['x']) & (f.rv >= cfg['v']) & (f.rng >= cfg['q']) & (f.gap | (cfg['gap'] == 0)) & (f.close >= 1) & (f.dv20 >= 1e6)
    w = cfg['watch']
    if w in BWATCH: m &= f.hi & Q['trig'][w].iloc[i - n + 1:i + 1].any()
    elif w.startswith('otop'): m &= f.orank <= int(w[4:])
    elif w.startswith('o'): m &= f.oscore >= Q['ocuts'][w[1:]]
    elif w.startswith('top'): m &= f['rank'] <= int(w[3:])
    else: m &= f.score >= Q['cuts'][w]
    return f[m].sort_values('rank').assign(date=Q['idx'][i], **{k: cfg[k] for k in ('entry', 'stop', 'trail', 'target', 'time')})

if __name__ == '__main__':
    P, X, isr, mods, Q = setup(); idx = P['idx']; y = X.y.values; out = []
    bn = X.bor_na.values == 0
    out.append(f'universe {P["C"].shape[1]} tickers {idx[0].date()}..{idx[-1].date()}; population name-days IS {isr.sum()} OOS {(~isr).sum()}; '
               f'with a borrow row: IS {bn[isr].mean():.0%} OOS {bn[~isr].mean():.0%}')
    out.append('borrow coverage of population by year: ' + ', '.join(f'{yy} {g.mean():.0%}' for yy, g in pd.Series(bn).groupby(X.d.dt.year.values)))
    out.append('\nIS medians y=1 / y=0 (borrow rows only): ' + ', '.join(
        f'{k} {X.loc[isr & bn & (y == 1), k].median():+.3f}/{X.loc[isr & bn & (y == 0), k].median():+.3f}' for k in FB[-8:-1]))
    out.append('\n== 1) detection')
    alarms = {}
    for name, m in mods.items():
        s = m['s']; use(m['F'])
        out.append(f'model {name}: AUC IS {W.auc(s[isr], y[isr]):.3f} OOS {W.auc(s[~isr], y[~isr]):.3f} | OOS borrow rows only '
                   f'{W.auc(s[~isr & bn], y[~isr & bn]):.3f} | IS ex-2021 {W.auc(s[isr & (X.d.dt.year != 2021).values], y[isr & (X.d.dt.year != 2021).values]):.3f}')
        if name == 'borrow': out.append('  coef (per IS sd): ' + ', '.join(f'{k} {w:+.2f}' for k, w in zip(m['F'], m['M']['w'][1:])))
        for q in ('q0.5%', 'q0.1%', 'q2%'):
            A = (m['SP'] >= m['cuts'][q]) & P['pop']; alarms[(name, q)] = A
            for lab, lo, hi in (('IS', '2020-01-01', IS_END), ('OOS', IS_END, '2099')): out.append(W.fmt(f'  {name} top {q[1:]} {lab}', W.evaluate(P, A, lo, hi)))
    use(F187)
    out.append('borrow-only rules on the population (alarm = rule true that day):')
    for w in BWATCH:
        A = Q['trig'][w] & P['pop']
        for lab, lo, hi in (('IS', '2020-01-01', IS_END), ('OOS', IS_END, '2099')): out.append(W.fmt(f'  {w} {lab}', W.evaluate(P, A, lo, hi)))
    ru = P['runs']; cols = P['cols']
    out.append('famous events: borrow at the event start (prev-day snapshot), alarm in the 10 sessions before (top 0.5%: 187 / borrow)')
    for t, a, b in (('GME', '2021-01-01', '2021-02-15'), ('AMC', '2021-05-01', '2021-06-30'), ('BBBY', '2022-07-15', '2022-08-31')):
        for x in ru[(ru.t == t) & (ru.d >= a) & (ru.d <= b)].itertuples():
            i, j = idx.get_loc(x.d), cols.get_loc(t); bf = P['feats']
            al = ['yes' if alarms[(nm, 'q0.5%')].values[max(i - 10, 0):i, j].any() else 'no' for nm in ('187', 'borrow')]
            out.append(f'  {t} {x.d.date()}: fee {np.expm1(bf["lfee"].iat[i, j]):.1f}% (5d change {bf["fch5"].iat[i, j]:+.2f} log), available '
                       f'{np.expm1(bf["lavail"].iat[i, j]):,.0f} (5d {bf["ach5"].iat[i, j]:+.2f} log) | alarm {al[0]} / {al[1]}')

    # 2) entry grid
    T, path = E.build_trades(Q); T['oos'] = T.d >= IS_END; T = add_cols(T, Q); say('candidate triggers', len(T))
    exits = list(itertools.product(('open', 'close'), E.STOPS, E.TRAILS, E.TARGETS, E.TIMES))
    R = {ex: E.simulate(T, path, *ex) for ex in exits}; say('simulated', len(exits))
    WATCHES = E.WATCH + BWATCH + OWATCH; res = []
    for watch, n, x, v, q, g in itertools.product(WATCHES, E.NS, E.XS, E.VS, E.QS, E.GAPS):
        sel = select2(T, Q, watch, n, x, v, q, g); s_is = sel[~T.oos.values[sel]]
        if len(s_is) < 40: continue
        for ex in exits:
            r = R[ex][s_is]; r = r[np.isfinite(r)]
            if len(r) < 40: continue
            top = np.sort(r)[-max(1, len(r) // 20):]
            res.append(dict(watch=watch, n=n, x=x, v=v, q=q, gap=g, entry=ex[0], stop=ex[1], trail=ex[2], target=ex[3], time=ex[4],
                            n_is=len(r), obj=(r.sum() - top.sum()) / (len(r) - len(top)), med_is=np.median(r)))
    G = pd.DataFrame(res).sort_values('obj', ascending=False); say('configs', len(G))
    G['fam'] = np.where(G.watch.isin(BWATCH), 'borrow trigger', np.where(G.watch.str.startswith('o'), '187 model', 'borrow model'))
    KEYS = ('watch', 'n', 'x', 'v', 'q', 'gap', 'entry', 'stop', 'trail', 'target', 'time')
    def evalcfg(c, watch=None):
        sel = select2(T, Q, watch or c['watch'], c['n'], c['x'], c['v'], c['q'], c['gap'])
        r = R[(c['entry'], c['stop'], c['trail'], c['target'], c['time'])][sel]; ok = np.isfinite(r)
        return T.loc[sel[ok]].assign(r=r[ok])
    def block(lab, c, watch=None):
        X_ = evalcfg(c, watch); return X_, [E.line(f'{lab} IS', E.stats(X_.r[~X_.oos], X_.d[~X_.oos])), E.line(f'{lab} OOS', E.stats(X_.r[X_.oos], X_.d[X_.oos]))]
    out.append(f'\n== 2) entry: candidate triggers {len(T)}; configs with >= 40 IS trades {len(G)} ({G.fam.value_counts().to_dict()})')
    out.append('== best IS config per watchlist family (objective IS mean ex-top-5%), with OOS')
    rows = []
    for fam, g in G.groupby('fam'):
        c = g.iloc[0].to_dict(); X_, L = block(fam, c)
        out.append(f'{fam}: ' + ' '.join(f'{k}={c[k]}' for k in KEYS)); out += ['   ' + l for l in L]
        rows.append(X_.assign(fam=fam))
    out.append('\n== top 10 IS configs overall and their OOS')
    for n_, c in enumerate(G.head(10).to_dict('records')):
        X_, L = block(f'#{n_ + 1}', c); out.append(f'#{n_ + 1} ' + ' '.join(f'{k}={c[k]}' for k in KEYS)); out += ['   ' + l for l in L]
    best = G.iloc[0].to_dict()
    out.append('\n== best IS config across watchlists / baselines (same trigger and exits)')
    for w in WATCHES + ['hiSI', 'all']:
        X_, L = block(w, best, w); out += L
        if w == best['watch']: BX = X_
    out.append('\n== best config by year')
    for yy, g in BX.groupby(BX.d.dt.year):
        s = E.stats(g.r, g.d); out.append(f'{yy} n {s["n"]:3d} median {s["med"]:+6.1%} win {s["win"]:4.0%} ex-top5% {s["ex5"]:+6.2%} sum {s["sum"]:+.2f}')
    out.append('== best config: 10 biggest trades')
    for x in BX.nlargest(10, 'r').itertuples(): out.append(f'  {x.t:6s} {x.d.date()} r {x.r:+7.1%} trigger day {x.ret:+.0%} rv {x.rv:.1f} fee {np.expm1(x.lfee):.1f}%')
    out.append('== best config: 5 worst trades')
    for x in BX.nsmallest(5, 'r').itertuples(): out.append(f'  {x.t:6s} {x.d.date()} r {x.r:+7.1%} fee {np.expm1(x.lfee):.1f}%')
    out.append('== GME / AMC / BBBY trades (best config of each family)')
    for X_ in rows:
        for t, a, b in (('GME', '2021-01-01', '2021-02-28'), ('AMC', '2021-05-01', '2021-06-30'), ('BBBY', '2022-07-15', '2022-08-31')):
            g = X_[(X_.t == t) & (X_.d >= a) & (X_.d <= b)]
            out.append(f'  {X_.fam.iat[0] if len(X_) else ""} {t} {a[:7]}: ' + ('; '.join(f'{x.d.date()} {x.r:+.0%}' for x in g.itertuples()) or 'no trade'))
    for X_ in rows:
        if not len(X_): continue
        nf = X_[~X_.t.isin(['GME', 'AMC', 'BBBY'])]
        out += [E.line(f'{X_.fam.iat[0]} ex GME/AMC/BBBY IS', E.stats(nf.r[~nf.oos], nf.d[~nf.oos])),
                E.line(f'{X_.fam.iat[0]} ex GME/AMC/BBBY OOS', E.stats(nf.r[nf.oos], nf.d[nf.oos]))]
    oo = []
    for c in G.head(200).to_dict('records'):
        X_ = evalcfg(c); r = X_.r[X_.oos].values
        if len(r) >= 10:
            top = np.sort(r)[-max(1, len(r) // 20):]
            oo.append(dict(fam=c['fam'], obj_oos=(r.sum() - top.sum()) / (len(r) - len(top)), med_oos=np.median(r), n_oos=len(r)))
    oo = pd.DataFrame(oo)
    out.append(f'\n== top 200 IS configs on OOS (n >= 10): ex-top-5% mean > 0 in {(oo.obj_oos > 0).mean():.0%}, median > 0 in {(oo.med_oos > 0).mean():.0%}; '
               f'median OOS ex-top-5% mean {oo.obj_oos.median():+.2%}, median OOS median {oo.med_oos.median():+.2%}, n {len(oo)} '
               f'(families {oo.fam.value_counts().to_dict()})')
    out.append(f'all {len(G)} configs, IS: ex-top-5% mean > 0 in {(G.obj > 0).mean():.0%}, median > 0 in {(G.med_is > 0).mean():.0%}')
    out.append('best IS config: ' + repr({k: best[k] for k in KEYS}))
    pd.concat(rows).to_csv(OUT + '_rows.csv.tmp', index=False); os.replace(OUT + '_rows.csv.tmp', OUT + '_rows.csv')
    G.head(300).to_csv(OUT + '_grid.csv', index=False)
    txt = '\n'.join(out); print(txt); open(OUT + '.txt', 'w').write(txt + '\n')
