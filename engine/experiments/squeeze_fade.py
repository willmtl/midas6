"""Short-squeeze fade: short the stock after a detected squeeze peaks (prior: logs 187-191, every long entry refuted).
Candidates on day i: a squeeze alarm (log-187 score above the IS top-0.5% / top-2% cut, or 'hiSI' = any eligible high-SI name,
the no-detector baseline) on any session in [i-20, i], and a run-up: the L-session close gain (L = 5 / 10) reached g (+40 / +60 /
+100%) on some session in [i-5, i]. Peak trigger on day i: down (close < previous close), lowbreak (close < previous low),
gapdown (open < previous low), off15 / off25 (close <= 85% / 75% of the 5-session high). One trade per name per 20 sessions.
Short at the next open; exits on daily bars: buy-stop at entry x (1 + s) (fill at max(stop, open) on a gap), optional target at
entry x 0.7 (fill at min(target, open)), stop checked first, else the close of session T (entry day = session 1).
Costs: IBorrowDesk fee (annual %, last snapshot before the entry day) x calendar days / 360, plus 0.2% round trip; no borrow row
or zero available shares = cannot short, skipped. Close >= $1, 20-session dollar volume >= $1M; trades with a split in the window
dropped. Grid fit on IS 2020-23 by median (n >= 30), judged on OOS 2024+. Unadjusted Polygon grouped daily bars, no intraday.
  deck-stack exec backend -- timeout 2h env THREADS=1 python -u -W ignore -m engine.experiments.squeeze_fade"""
import itertools, json, os, sys, numpy as np, pandas as pd
import engine.data as D
import engine.experiments.short_squeeze_warn as W
import engine.experiments.squeeze_entry as E
OUT = 'engine/reports/squeeze_fade'
IS_END = W.IS_END
ALARMS, LS, GS = ('q0.5%', 'q2%', 'hiSI'), (5, 10), (.4, .6, 1.0)
TRIGS, TIMES, STOPS, TARGETS = ('down', 'lowbreak', 'gapdown', 'off15', 'off25'), (5, 10, 20), (.25, .50), (0, .30)
MEME = {'GME', 'AMC', 'BBBY'}
H, SLIP = 20, .002
say = E.say

def borrow(idx, cols):
    """Fee (annual %) and available shares known before each day: last snapshot dated before d, ffilled <= 5 days."""
    p = D.ROOT / 'iborrowdesk' / 'usa.parquet'
    if not p.exists(): D.borrow()
    B = pd.read_parquet(p, columns=['date', 'ticker', 'conid', 'fee', 'available'], filters=[('date', '>=', idx[0] - pd.Timedelta(days=30))])
    have, cs = set(B.ticker.cat.categories), set(cols)
    m = {t: t for t in cols if t in have}
    m.update({t + 'Q': t for t in cols if t not in have and t + 'Q' in have and t + 'Q' not in cs})
    B = B[B.ticker.isin(list(m))]; B = B.assign(t=B.ticker.astype(str).map(m)).sort_values(['date', 't', 'conid'])
    B = B.drop_duplicates(['date', 't'], keep='last')
    def piv(c):
        x = B.pivot(index='date', columns='t', values=c)
        return x.reindex(x.index.union(idx)).ffill(limit=5).reindex(index=idx, columns=cols).shift(1).values
    return piv('fee'), piv('available')

def events(Q):
    """All (alarm, L, g, trigger) day-i candidates, first per name per 20 sessions."""
    C, O, Hi, Lo = (Q[k].values for k in ('C', 'O', 'H', 'L'))
    SP, P, idx = Q['SP'], Q['P'], Q['idx']
    elig = ((Q['C'] >= 3) & P['hi'] & ~P['back']).values
    pc, pl = np.roll(C, 1, 0), np.roll(Lo, 1, 0); pc[0] = pl[0] = np.nan
    h5 = pd.DataFrame(Hi).rolling(5, 1).max().values
    trig = dict(down=C < pc, lowbreak=C < pl, gapdown=O < pl, off15=C <= .85 * h5, off25=C <= .75 * h5)
    ok = (C >= 1) & (Q['DV20'].values >= 1e6) & (np.asarray(idx >= '2020-01-01')[:, None])
    win = lambda A, n: pd.DataFrame(A.astype(float)).rolling(n + 1, 1).max().values > 0
    al = {a: win(((SP >= Q['cuts'][a]) if a != 'hiSI' else SP.notna()).values & elig, 20) for a in ALARMS}
    run = {(L, g): win((Q['C'] / Q['C'].shift(L) - 1 >= g).values, 5) for L in LS for g in GS}
    out = []
    for a, (L, g), tr in itertools.product(ALARMS, run, TRIGS):
        ii, jj = np.nonzero(al[a] & run[(L, g)] & trig[tr] & ok)
        T = pd.DataFrame(dict(i=ii, j=jj))
        T = T.loc[E.cooldown(T, np.ones(len(T), bool), gap=20)]   # first trigger of each episode
        out.append(T.assign(alarm=a, L=L, g=g, trig=tr))
    return pd.concat(out, ignore_index=True)

def simulate(T, Q, FE, AV, SPL):
    C, O, Hi, Lo, idx = Q['C'].values, Q['O'].values, Q['H'].values, Q['L'].values, Q['idx']
    n = len(idx); rows = []
    for x in T.itertuples():
        e = x.i + 1
        if e + H > n: continue
        if SPL[max(x.i - 1, 0):e + H, x.j].any(): continue
        fee, av = FE[e, x.j], AV[e, x.j]
        if not (np.isfinite(fee) and av > 0): continue
        p0 = O[e, x.j]
        if not p0 > 0: continue
        for tm, s, tg in itertools.product(TIMES, STOPS, TARGETS):
            px, k_out, how = np.nan, None, 'time'
            for k in range(tm):
                d = e + k; o, h, l, c = O[d, x.j], Hi[d, x.j], Lo[d, x.j], C[d, x.j]
                if not np.isfinite(c): continue
                stop = p0 * (1 + s)
                if k and o >= stop: px, how = o, 'stop'
                elif h >= stop: px, how = stop, 'stop'
                elif tg and k and o <= p0 * (1 - tg): px, how = o, 'target'
                elif tg and l <= p0 * (1 - tg): px, how = p0 * (1 - tg), 'target'
                if how != 'time': k_out = d; break
            if k_out is None:
                k_out = e + tm - 1; px = C[k_out, x.j]
                if not np.isfinite(px): continue
            days = (idx[k_out] - idx[e]).days + 1
            r = 1 - px / p0 - fee / 100 * days / 360 - SLIP
            rows.append((x.alarm, x.L, x.g, x.trig, tm, s, tg, idx[x.i], Q['cols'][x.j], p0, px, how, fee, r))
    return pd.DataFrame(rows, columns=['alarm', 'L', 'g', 'trig', 'time', 'stop', 'target', 'd', 't', 'entry', 'exit', 'how', 'fee', 'r'])

def stats(g):
    r, d = g.r.reset_index(drop=True), pd.to_datetime(g.d).reset_index(drop=True)
    if not len(r): return dict(n=0)
    k = max(1, len(r) // 20); months = max(1, (d.max() - d.min()).days / 30.4)
    nm = ~g.t.isin(MEME).values
    return dict(n=len(r), pm=len(r) / months, med=r.median(), win=(r > 0).mean(), ext=r.drop(r.nlargest(k).index).mean(),
                exw=r.drop(r.nsmallest(k).index).mean(), worst=r.min(), q1=r.quantile(.01), best=r.max(),
                exmeme=r[nm].median() if nm.any() else np.nan, ex21=r[(d.dt.year != 2021).values].median(), fee=g.fee.median())

def line(lab, s):
    if not s.get('n'): return f'{lab:12s} n 0'
    return (f'{lab:12s} n {s["n"]:4d} ({s["pm"]:4.1f}/mo) median {s["med"]:+6.1%} win {s["win"]:4.0%} mean ex-top5% {s["ext"]:+6.1%} '
            f'mean ex-worst5% {s["exw"]:+6.1%} worst {s["worst"]:+7.1%} 1% {s["q1"]:+7.1%} best {s["best"]:+6.1%} | median ex-GME/AMC/BBBY '
            f'{s["exmeme"]:+6.1%} ex-2021 {s["ex21"]:+6.1%} | fee median {s["fee"]:.1f}%')

PAPER = D.ROOT / 'paper' / 'squeeze_fade.jsonl'
WATCH = {('q0.5%', 10, .4, 'off25'), ('hiSI', 5, 1.0, 'off15'), ('q2%', 5, 1.0, 'down')}   # log 193: OOS-best, no-detector, IS-picked

def paper():
    """Forward test, weekdays (Celery squeeze-fade-paper-daily): append each new trigger of the WATCH configs in the last 5
    sessions, with today's IBKR fee and shares available, to an append-only ledger. The trade (short at the next open, stop +50%,
    target -30%, 20 sessions) is scored later by this backtest once the bars exist; the ledger adds the real locate and fee."""
    from engine.experiments.auditor_scan import ibkr_borrow
    rows = [json.loads(l) for l in PAPER.read_text().splitlines()] if PAPER.exists() else []
    seen = {(r['date'], r['ticker'], r['alarm'], r['L'], r['g'], r['trig']) for r in rows}
    Q = E.panels(); Q['DV20'] = E.dv20(Q); idx, last = Q['idx'], len(Q['idx']) - 1
    T = events(Q); T = T[(T.i >= last - 4) & np.array([k in WATCH for k in zip(T.alarm, T.L, T.g, T.trig)], bool)]
    ib, num = ibkr_borrow().set_index('ticker'), lambda x: None if pd.isna(x) else float(x)
    new = [dict(date=str(idx[x.i].date()), recorded=str(pd.Timestamp.now('UTC')), ticker=t, alarm=x.alarm, L=int(x.L), g=float(x.g),
                trig=x.trig, close=float(Q['C'].iat[x.i, x.j]), fee=num(ib.fee.get(t)), available=num(ib.available.get(t)))
           for x in T.itertuples() for t in [Q['cols'][x.j]]]
    new = [r for r in new if (r['date'], r['ticker'], r['alarm'], r['L'], r['g'], r['trig']) not in seen]
    PAPER.parent.mkdir(parents=True, exist_ok=True)
    with PAPER.open('a') as f: f.writelines(json.dumps(r) + '\n' for r in new)
    print(f'last session {idx[last].date()}: {len(new)} new fade signals, ledger {len(rows) + len(new)}')
    for r in new: print(r)

if __name__ == '__main__' and sys.argv[1:] == ['paper']:
    paper(); import engine.experiments.squeeze_entry4 as E4; E4.paper(); sys.exit()
if __name__ == '__main__':
    Q = E.panels(); Q['DV20'] = E.dv20(Q); say('panels', Q['C'].shape)
    FE, AV = borrow(Q['idx'], Q['cols']); SPL = E.splits(Q['C'])
    T = events(Q); say('events', len(T), T.groupby('alarm').size().to_dict())
    R = simulate(T, Q, FE, AV, SPL); R['oos'] = R.d >= IS_END
    tmp = f'{OUT}_rows.csv.tmp'; R.to_csv(tmp, index=False); os.replace(tmp, f'{OUT}_rows.csv')
    K = ['alarm', 'L', 'g', 'trig', 'time', 'stop', 'target']
    G = []
    for key, g in R.groupby(K):
        a, b = stats(g[~g.oos]), stats(g[g.oos])
        G.append(dict(zip(K, key), n_is=a['n'], med_is=a.get('med', np.nan), n_oos=b['n'], med_oos=b.get('med', np.nan)))
    G = pd.DataFrame(G); G.to_csv(f'{OUT}_grid.csv', index=False)
    fit = G[G.n_is >= 30].sort_values('med_is', ascending=False)
    lab = lambda c: (f'alarm {c.alarm}, run +{c.g:.0%} in {c.L}d, trigger {c.trig}, stop +{c.stop:.0%}, '
                     f'target {"-30%" if c.target else "none"}, time {c.time}')
    out = [f'events {len(T)}, simulated trade rows {len(R)}, configs {len(G)} ({len(fit)} with IS n >= 30)',
           f'share of configs with positive median: IS {(fit.med_is > 0).mean():.0%}, OOS {(fit.med_oos > 0).mean():.0%} (same configs)']
    def block(title, c):
        g = R[(R[K] == pd.Series(c[K])).all(1)]
        out.append(f'\n== {title}: {lab(c)}')
        for o, l in ((False, 'IS 2020-23'), (True, 'OOS 2024+')): out.append('  ' + line(l, stats(g[g.oos == o])))
        h = g[g.oos]; out.append(f'  OOS exits: {h.how.value_counts().to_dict()}; worst 5 OOS: ' +
                                 ', '.join(f'{z.t} {z.d.date()} {z.r:+.0%}' for z in h.nsmallest(5, 'r').itertuples()))
    best = fit.iloc[0]; block('IS-best config by median', best)
    for a in ALARMS:
        f = fit[fit.alarm == a]
        if len(f): block(f'IS-best with alarm {a}', f.iloc[0])
    for tr in TRIGS:
        f = fit[fit.trig == tr]
        if len(f): block(f'IS-best with trigger {tr}', f.iloc[0])
    out.append('\n== top 25 configs by IS median (OOS alongside)')
    for c in fit.head(25).itertuples():
        out.append(f'  {lab(c):95s} IS n {c.n_is:4d} {c.med_is:+6.1%} | OOS n {c.n_oos:4d} {c.med_oos:+6.1%}')
    txt = '\n'.join(out); open(f'{OUT}.txt', 'w').write(txt + '\n'); print(txt)
