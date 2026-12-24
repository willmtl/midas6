"""Two-stage short-squeeze entry (things_to_try: short-squeeze entry, two stages). Prior: short_squeeze_warn (log 187).
Stage 1 watchlist: squeeze_score (L2 logistic fit on IS 2020-23) on the live population (close >= $3, SI >= 15% of shares or
DTC >= 5, no split in the last 26 sessions); a name is on the list on day d if it ranked top-k (5/10/20) or scored above the IS
top-0.5% / top-2% cut on any of the N (5/10) sessions before d.
Stage 2 trigger on day d: close/prev close - 1 >= x, volume >= v x the median of the 20 sessions before, close in the top of the
day's range ((C-L)/(H-L) >= q), optional gap up (open > prev close); close >= $1, 20-session dollar volume >= $1M; one trigger
per name per 10 sessions. Entry at the next open, or at the trigger-day close (15:50 proxy, daily bars only).
Exits on daily bars, from the session after the trigger: fixed stop (fill at the open when it gaps through), trailing stop off
the highest high before the day, target (fill at the open when it gaps through), time stop at the close of session T; stop is
checked before target on a day that touches both. Costs: 0.5% round trip (entry >= $5) or 1.5% (< $5). Trades with a split
(Polygon list or one-day close ratio outside [0.25, 4]) in [d-1, d+21] are dropped.
Grid fit on IS 2020-23 (objective: mean trade return after dropping the top 5% of IS trades, n >= 40); judged on OOS 2024+
by median, win rate, ex-top-5%, ex-2021. Baselines: the same trigger on every high-SI name, and on every name.
Unadjusted Polygon grouped daily bars; no borrow, float, intraday or halts. Live: squeeze_entries(date).
  deck-stack exec backend -- timeout 3h env THREADS=1 python -W ignore -m engine.experiments.squeeze_entry"""
import itertools, os, numpy as np, pandas as pd
from pathlib import Path
import engine.experiments.short_squeeze_warn as W
OUT = 'engine/reports/squeeze_entry'
IS_END = W.IS_END
WATCH = ['top5', 'top10', 'top20', 'q0.5%', 'q2%']
XS, VS, QS, GAPS, NS = (.05, .10, .15), (2, 3, 5), (.5, .75), (0, 1), (5, 10)
STOPS, TRAILS, TARGETS, TIMES = (-.08, -.12, -.20), (0, .15, .25), (0, .30, .50), (5, 10, 20)
H = 21   # path sessions after the trigger day
# IS winner of the run (refuted OOS, see engine/reports/squeeze_entry.md); default of squeeze_entries
BEST = dict(watch='top5', n=10, x=.05, v=5, q=.75, gap=0, entry='close', stop=-.08, trail=.25, target=.30, time=10)

def say(*a): print(*a, flush=True)

def ohl(cols, idx):
    """Open / high / low panels of the grouped daily bars (same grid as W.build's close)."""
    L = []
    for p in sorted(Path('engine/.cache/grouped').glob('*.parquet')):
        d = pd.Timestamp(p.stem)
        if d < idx[0] or d > idx[-1]: continue
        g = pd.read_parquet(p, columns=['ticker', 'open', 'high', 'low'])
        L.append(g[g.ticker.isin(cols)].assign(d=d))
    L = pd.concat(L, ignore_index=True)
    return [L.pivot_table(index='d', columns='ticker', values=c, aggfunc='last').reindex(index=idx, columns=cols).astype('float32')
            for c in ('open', 'high', 'low')]

def splits(C):
    idx, cols = C.index, C.columns
    sp = pd.read_parquet('engine/.cache/grouped_splits.parquet'); sp = sp[sp.ticker.isin(cols)]
    S = np.zeros(C.shape, bool)
    for t, d in zip(sp.ticker, pd.to_datetime(sp.date)):
        i = idx.searchsorted(d)
        if i < len(idx): S[i, cols.get_loc(t)] = True
    r1 = (C / C.ffill().shift(1)).values
    return S | (r1 < .25) | (r1 > 4)

def panels():
    P = W.build(); X = W.long_frame(P); isr = (X.d < IS_END).values
    M = W.fit(X, isr); s = W.score_long(X[isr], M)
    cuts = {'q0.5%': np.quantile(s, .995), 'q2%': np.quantile(s, .98)}
    C = P['C'].astype('float32'); idx, cols = C.index, C.columns
    O, Hi, Lo = ohl(cols, idx)
    V = P['feats']['lrv']   # log volume / 20-session median (W.build)
    elig = (C >= 3) & P['hi'] & ~P['back']
    SP = W.score_panel(P, M).where(elig)
    return dict(P=P, M=M, cuts=cuts, C=C, O=O, H=Hi, L=Lo, LRV=V, SP=SP, RK=SP.rank(axis=1, ascending=False, method='first'),
                idx=idx, cols=cols)

def build_trades(Q):
    idx, cols = Q['idx'], Q['cols']; C, O, Hi, Lo = (Q[k].values for k in ('C', 'O', 'H', 'L'))
    P = Q['P']
    pc = np.vstack([np.full((1, C.shape[1]), np.nan), C[:-1]])
    ret = C / pc - 1
    rng = np.where(Hi > Lo, (C - Lo) / np.where(Hi > Lo, Hi - Lo, 1), 1.0)
    rv = np.exp(Q['LRV'].values)
    DV = Q['DV20'].values
    S = splits(Q['C']); Sw = pd.DataFrame(S).rolling(23, 1).max().shift(-21).fillna(1).values.astype(bool)   # split in [d-1, d+21]
    cand = (ret >= XS[0]) & (rv >= VS[0]) & (rng >= QS[0]) & (C >= 1) & (DV >= 1e6) & ~Sw & np.isfinite(pc)
    cand[: 25] = False; cand[len(idx) - 2:] = False
    ii, jj = np.nonzero(cand)
    T = pd.DataFrame(dict(i=ii, j=jj, d=idx[ii], t=cols[jj], ret=ret[ii, jj], rv=rv[ii, jj], rng=rng[ii, jj],
                          gap=(O[ii, jj] > pc[ii, jj]).astype(int), close=C[ii, jj], hi=P['hi'].values[ii, jj]))
    for n in NS:
        rk = Q['RK'].shift(1).rolling(n, 1).min().values; sc = Q['SP'].shift(1).rolling(n, 1).max().values
        T[f'rk{n}'] = rk[ii, jj]; T[f'sc{n}'] = sc[ii, jj]
    T['sc0'] = Q['SP'].values[ii, jj]   # same-day score (known at the close, includes the move)
    # paths: sessions i+1 .. i+H
    k = np.arange(1, H + 1); r = np.minimum(ii[:, None] + k, len(idx) - 1); valid = (ii[:, None] + k) < len(idx)
    path = {nm: np.where(valid, A[r, jj[:, None]], np.nan) for nm, A in (('o', O), ('h', Hi), ('l', Lo), ('c', C))}
    return T, path

def simulate(T, path, entry, stop, trail, target, time):
    """Return per trade (net of costs). entry 'open': at path open of day 1; 'close': at the trigger-day close."""
    o, h, l, c = (path[k][:, :time] for k in 'ohlc')
    e = o[:, 0] if entry == 'open' else T.close.values
    n = len(e); out = np.full(n, np.nan); done = ~np.isfinite(e)
    hw = e.copy(); last = e.copy()
    for k in range(time):
        ok = ~done & np.isfinite(c[:, k])
        st = e * (1 + stop)
        if trail: st = np.maximum(st, hw * (1 - trail))
        gap_s = ok & (o[:, k] <= st); hit_s = ok & ~gap_s & (l[:, k] <= st)
        out[gap_s] = o[gap_s, k]; out[hit_s] = st[hit_s]; done |= gap_s | hit_s
        if target:
            tg = e * (1 + target); ok2 = ok & ~done
            gap_t = ok2 & (o[:, k] >= tg); hit_t = ok2 & ~gap_t & (h[:, k] >= tg)
            out[gap_t] = o[gap_t, k]; out[hit_t] = tg[hit_t]; done |= gap_t | hit_t
        live = ok & ~done
        hw = np.where(live, np.maximum(hw, h[:, k]), hw); last = np.where(ok, c[:, k], last)
    rest = ~done & np.isfinite(e); out[rest] = last[rest]
    cost = np.where(e >= 5, .005, .015)
    return out / e - 1 - cost

def cooldown(T, m, gap=10):
    sub = T[m].sort_values(['j', 'i']); keep = np.zeros(len(sub), bool); lj, li = -1, -999
    for n, (j, i) in enumerate(zip(sub.j.values, sub.i.values)):
        if j != lj or i - li >= gap: keep[n] = True; lj, li = j, i
    return sub.index[keep]

def select(T, Q, watch, n, x, v, q, gap):
    m = (T.ret >= x) & (T.rv >= v) & (T.rng >= q) & ((T.gap == 1) | (gap == 0))
    if watch == 'all': pass
    elif watch == 'hiSI': m &= T.hi
    elif watch.startswith('top'): m &= T[f'rk{n}'] <= int(watch[3:])
    else: m &= T[f'sc{n}'] >= Q['cuts'][watch]
    return cooldown(T, m.values)

def stats(r, d):
    r = pd.Series(np.asarray(r)); d = pd.Series(pd.to_datetime(np.asarray(d)))
    if not len(r): return dict(n=0)
    top = r.nlargest(max(1, len(r) // 20)); ex = r.drop(top.index)
    months = max(1, (d.max() - d.min()).days / 30.4) if len(d) > 1 else 1
    return dict(n=len(r), med=r.median(), win=(r > 0).mean(), ex5=ex.mean(), ex5sum=ex.sum(), sum=r.sum(), worst=r.min(), best=r.max(),
                ex21=r[d.dt.year != 2021].median() if (d.dt.year != 2021).any() else np.nan, ex21mean_ex5=np.nan, pm=len(r) / months)

def line(lab, s):
    if not s.get('n'): return f'{lab:34s} n 0'
    return (f'{lab:34s} n {s["n"]:4d} ({s["pm"]:4.1f}/mo) median {s["med"]:+6.1%} win {s["win"]:4.0%} ex-top5% mean {s["ex5"]:+6.2%} '
            f'(sum {s["ex5sum"]:+6.2f}) sum {s["sum"]:+6.2f} worst {s["worst"]:+6.1%} best {s["best"]:+7.1%} median ex-2021 {s["ex21"]:+6.1%}')

_Q = None
def squeeze_entries(date, cfg=None):
    """Triggers at the close of `date` (last session <= date) for the IS-chosen config: name, day return, relative volume,
    close-in-range, best watchlist rank / score in the N sessions before, stop / trailing / target / time stop to use.
    Entry next open (or this close, 15:50 proxy). Uses W.build on the cached data: refresh the caches first for live use."""
    global _Q
    cfg = cfg or BEST
    if _Q is None: _Q = panels(); _Q['DV20'] = dv20(_Q)
    Q = _Q; i = Q['idx'].searchsorted(pd.Timestamp(date), side='right') - 1
    C, O, Hi, Lo = (Q[k].iloc[i] for k in ('C', 'O', 'H', 'L')); pc = Q['C'].iloc[i - 1]
    n = cfg['n']; rk = Q['RK'].iloc[i - n:i].min(); sc = Q['SP'].iloc[i - n:i].max()
    f = pd.DataFrame(dict(ret=C / pc - 1, rv=np.exp(Q['LRV'].iloc[i]), rng=((C - Lo) / (Hi - Lo)).where(Hi > Lo, 1.0), gap=O > pc,
                          close=C, dv20=Q['DV20'].iloc[i], rank=rk, score=sc))
    m = (f.ret >= cfg['x']) & (f.rv >= cfg['v']) & (f.rng >= cfg['q']) & (f.gap | (cfg['gap'] == 0)) & (f.close >= 1) & (f.dv20 >= 1e6)
    w = cfg['watch']
    m &= (f['rank'] <= int(w[3:])) if w.startswith('top') else (f.score >= Q['cuts'][w])
    return f[m].sort_values('rank').assign(date=Q['idx'][i], stop=cfg['stop'], trail=cfg['trail'], target=cfg['target'], time=cfg['time'])

def dv20(Q):
    L = []
    for p in sorted(Path('engine/.cache/grouped').glob('*.parquet')):
        d = pd.Timestamp(p.stem)
        if d < Q['idx'][0] or d > Q['idx'][-1]: continue
        g = pd.read_parquet(p, columns=['ticker', 'close', 'volume']); g = g[g.ticker.isin(Q['cols'])]
        L.append(pd.Series((g.close * g.volume).values, index=g.ticker.values, name=d))
    DV = pd.DataFrame(L).reindex(index=Q['idx'], columns=Q['cols'])
    return DV.shift(1).rolling(20, 10).mean()

if __name__ == '__main__':
    Q = panels(); Q['DV20'] = dv20(Q); say('panels', Q['C'].shape)
    T, path = build_trades(Q); T['oos'] = T.d >= IS_END; say('candidate triggers', len(T))
    exits = list(itertools.product(('open', 'close'), STOPS, TRAILS, TARGETS, TIMES))
    R = {ex: simulate(T, path, *ex) for ex in exits}; say('simulated', len(exits))
    res = []
    for watch, n, x, v, q, g in itertools.product(WATCH, NS, XS, VS, QS, GAPS):
        sel = select(T, Q, watch, n, x, v, q, g); s_is = sel[~T.oos.values[sel]]
        if len(s_is) < 40: continue
        for ex in exits:
            r = R[ex][s_is]; r = r[np.isfinite(r)]
            if len(r) < 40: continue
            top = np.sort(r)[-max(1, len(r) // 20):]
            res.append(dict(watch=watch, n=n, x=x, v=v, q=q, gap=g, entry=ex[0], stop=ex[1], trail=ex[2], target=ex[3], time=ex[4],
                            n_is=len(r), obj=(r.sum() - top.sum()) / (len(r) - len(top)), med_is=np.median(r)))
    G = pd.DataFrame(res).sort_values('obj', ascending=False); say('configs', len(G))
    out = [f'universe {Q["C"].shape[1]} tickers {Q["idx"][0].date()}..{Q["idx"][-1].date()}; candidate triggers (x>=5%, rv>=2, range>=0.5) {len(T)}; '
           f'configs with >= 40 IS trades {len(G)}']
    def evalcfg(c, watch=None):
        sel = select(T, Q, watch or c['watch'], c['n'], c['x'], c['v'], c['q'], c['gap'])
        r = R[(c['entry'], c['stop'], c['trail'], c['target'], c['time'])][sel]; ok = np.isfinite(r)
        return T.loc[sel[ok]].assign(r=r[ok])
    def block(lab, c, watch=None):
        X = evalcfg(c, watch); L = [line(f'{lab} IS', stats(X.r[~X.oos], X.d[~X.oos])), line(f'{lab} OOS', stats(X.r[X.oos], X.d[X.oos]))]
        return X, L
    cfgs = G.head(10).to_dict('records')
    out.append('\n== top 10 IS configs (objective: IS mean ex-top-5%) and their OOS')
    rows = []
    for n_, c in enumerate(cfgs):
        X, L = block(f'#{n_ + 1}', c)
        out.append(f'#{n_ + 1} ' + ' '.join(f'{k}={c[k]}' for k in ('watch', 'n', 'x', 'v', 'q', 'gap', 'entry', 'stop', 'trail', 'target', 'time')))
        out += ['   ' + l for l in L]
    # robustness: share of IS-positive configs that stay positive OOS (median and ex-top-5%)
    best = cfgs[0]
    out.append('\n== best IS config across watchlists / baselines (same trigger and exits)')
    for w in WATCH + ['hiSI', 'all']:
        X, L = block(w, best, w); out += L
        if w == best['watch']: BX = X
    out.append('\n== best config by year (median, win, n, ex-top-5% mean)')
    for y, g in BX.groupby(BX.d.dt.year):
        s = stats(g.r, g.d); out.append(f'{y} n {s["n"]:3d} median {s["med"]:+6.1%} win {s["win"]:4.0%} ex-top5% {s.get("ex5", np.nan):+6.2%} sum {s["sum"]:+.2f}')
    out.append('\n== best config: 10 biggest trades')
    for x in BX.nlargest(10, 'r').itertuples(): out.append(f'  {x.t:6s} {x.d.date()} r {x.r:+7.1%} trigger day {x.ret:+.0%} rv {x.rv:.1f}')
    out.append('== best config: 5 worst trades')
    for x in BX.nsmallest(5, 'r').itertuples(): out.append(f'  {x.t:6s} {x.d.date()} r {x.r:+7.1%}')
    for t, a, b in (('GME', '2021-01-01', '2021-02-28'), ('AMC', '2021-05-01', '2021-06-30'), ('BBBY', '2022-07-15', '2022-08-31')):
        g = BX[(BX.t == t) & (BX.d >= a) & (BX.d <= b)]
        out.append(f'  {t} {a[:7]}: ' + ('; '.join(f'{x.d.date()} {x.r:+.0%}' for x in g.itertuples()) or 'no trade'))
    # grid robustness on OOS: all configs, IS vs OOS objective
    oo = []
    for c in G.head(200).to_dict('records'):
        X = evalcfg(c); r = X.r[X.oos].values
        if len(r) >= 10:
            top = np.sort(r)[-max(1, len(r) // 20):]
            oo.append(dict(obj_is=c['obj'], obj_oos=(r.sum() - top.sum()) / (len(r) - len(top)), med_oos=np.median(r), n_oos=len(r)))
    oo = pd.DataFrame(oo)
    out.append(f'\n== top 200 IS configs on OOS: ex-top-5% mean > 0 in {(oo.obj_oos > 0).mean():.0%}, median > 0 in {(oo.med_oos > 0).mean():.0%}; '
               f'median of OOS ex-top-5% means {oo.obj_oos.median():+.2%}, of OOS medians {oo.med_oos.median():+.2%}, OOS n median {oo.n_oos.median():.0f}')
    out.append(f'all {len(G)} configs, IS: ex-top-5% mean > 0 in {(G.obj > 0).mean():.0%}, median > 0 in {(G.med_is > 0).mean():.0%}')
    # 4% day swing sleeve for scale
    sw = pd.read_csv('engine/.cache/swing_entry.csv', parse_dates=['d_in', 'd_out'])
    sw = sw[(sw.entry == 'pullback10') & sw.rule.str.contains('4%') & (sw.d_in >= '2020-03-02') & (sw.t != 'FB_old')]
    o = sw.d_in >= IS_END
    out.append('\n== 4% day swing sleeve (pullback10, gross of costs) for scale')
    out += [line('swing IS', stats(sw.r[~o], sw.d_in[~o])), line('swing OOS', stats(sw.r[o], sw.d_in[o]))]
    BX.to_csv(OUT + '_rows.csv.tmp', index=False); os.replace(OUT + '_rows.csv.tmp', OUT + '_rows.csv')
    G.head(200).to_csv(OUT + '_grid.csv', index=False)
    txt = '\n'.join(out); print(txt); open(OUT + '.txt', 'w').write(txt + '\n')
