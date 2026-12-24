"""Perfect three sleeves on the live stack + 4%-day pullback swing sleeve + RSI(2) dip-buy mix (stack_rsi2_mix.py):
  rsi2  RSI(2) dip-buy size curve 0.5x-3x, entry/exit/filter neighbours, close vs next-open fills, 5/10 bp
  tsy   Treasury month-end: fund (IEI IEF TLT AGG LQD GOVT), entry 1-7 sessions before month end, exit 0-2 sessions after, size
  mom   beta-hedged top-30 S&P momentum: grid on IS 2020-23, OOS 2024+, deflated Sharpe, neighbour plateau, rebalance phase
Pick on IS 2020-23 only; OOS 2024+ read once. Tails: per-trade (or per-month) sums without the top 5 and the top 10%.
Run: deck-stack exec backend -- sh -c "PYTHONPATH=/app python engine/experiments/swing_wheel/sleeves_perfect.py rsi2|tsy|mom"
shortcut: daily-rebalanced weights, sleeves funded from the stack as stack_mix_new.py; overlays (tsy, mom) assume margin at bills."""
import sys, itertools, math
src = open('engine/experiments/swing_wheel/stack_rsi2_mix.py').read()
exec(src[:src.index('W = H / 15')])          # sr (stack), R/N (sleeve), C (15 ETFs), ent/ex/rs, st, eq, sess
import numpy as np
from statistics import NormalDist; norm = NormalDist()  # no scipy in the backend image
PART = sys.argv[1]
IS, OOS = slice('2020-03-01', '2023-12-31'), slice('2024-01-01', None)
sh = lambda r: r.mean() / r.std() * 252 ** .5 if r.std() > 0 else 0.0
def stats(r):   # CAGR / Sharpe / maxDD for all | IS | OOS
    f = lambda r: (((1 + r).prod() ** (252 / len(r)) - 1) * 100, sh(r), ((1 + r).cumprod() / (1 + r).cumprod().cummax() - 1).min() * 100)
    return [f(r), f(r[IS]), f(r[OOS])]
fmt = lambda s: ' | '.join('%.2f / %.2f / %.2f' % x for x in s)
def tails(t):   # t: Series of trade (or month) returns indexed by date -> sum all, ex top 5, ex top 10%, for all / IS / OOS
    o = []
    for p in (slice(None), IS, OOS):
        x = t[p].sort_values(); n10 = max(1, int(len(x) * .1))
        o.append(f"n {len(x)} sum {x.sum()*100:.1f} ex5 {x.iloc[:-5].sum()*100:.1f} ex10% {x.iloc[:-n10].sum()*100:.1f} worst5 {x.iloc[:5].sum()*100:.1f}")
    return ' | '.join(o)
O = C if PART != 'rsi2' else C.join(yf.download(E15, start='2018-01-01', progress=False, auto_adjust=True)['Open'], rsuffix='_o')

def rsi2(x=1.0, thr=10, exit_='sma5', trend=True, fill='close', cost=5e-4):
    e = (rs < thr) & ((C > C.rolling(200).mean()) if trend else True)
    xx = (C > C.rolling(5).mean()) if exit_ == 'sma5' else (rs > 70)
    Hh = pd.DataFrame(0.0, C.index, E15); trades = []
    for a in E15:
        on, t0 = False, None; ea, xa, ca = e[a].values, xx[a].values, C[a].values
        col = np.zeros(len(C))
        for i in range(len(C)):
            if on and xa[i]: on = False; trades.append((C.index[t0], ca[i] / ca[t0] - 1 - 2 * cost))
            elif not on and ea[i]: on, t0 = True, i
            col[i] = on
        Hh[a] = col
    W = Hh * x / 15
    if fill == 'close':
        r = (W.shift() * C.pct_change()).sum(1)
    else:   # signal at the close, traded at the next open
        Op = O[[a + '_o' for a in E15]].set_axis(E15, axis=1)
        r = (W.shift(2) * (Op / C.shift() - 1)).sum(1) + (W.shift() * (C / Op - 1)).sum(1)
    r = (r - cost * W.diff().abs().sum(1)).reindex(sess).fillna(0)
    tr = pd.Series([b for _, b in trades], [a for a, _ in trades]).sort_index()
    return r, W.shift().sum(1).reindex(sess).fillna(0), tr

def mix(rr, n2, extra=0):   # stack funded with what the sleeve and RSI(2) leave; extra = margin overlay
    return (1 - .3 * N - n2).clip(lower=0) * sr + .3 * R + rr + extra

base_r, base_n, _ = rsi2()
BASE = mix(base_r, base_n)
print('stack alone          ', fmt(stats(sr)))
print('stack+sleeve+RSI(2)  ', fmt(stats(BASE)))

if PART == 'rsi2':
    rows = []
    for x, thr, exit_, trend in itertools.product((.5, 1, 1.5, 2, 2.5, 3), (5, 10, 15), ('sma5', 'rsi70'), (True, False)):
        r, n2, tr = rsi2(x, thr, exit_, trend)
        m = mix(r, n2); s = stats(m)
        rows.append(dict(x=x, thr=thr, exit=exit_, trend=trend, alone_IS=sh(r[IS]), alone_OOS=sh(r[OOS]), mix_all=s[0][1], mix_IS=s[1][1], mix_OOS=s[2][1],
                         cagr_IS=s[1][0], dd_all=s[0][2], cash_lt50=((1 - .3 * N - n2) < .5).mean() * 100, gross_max=n2.max()))
    T = pd.DataFrame(rows); print(f'{len(T)} variants'); print(T.sort_values('mix_IS', ascending=False).round(2).to_string(index=False))
    print('\nplateau: mean mix_IS over thr x exit x trend at each size'); print(T.groupby('x')[['mix_IS', 'mix_OOS', 'dd_all', 'cash_lt50']].mean().round(2))
    print('\nlive rule (thr 10, sma5, trend) by size, fills and cost:')
    for x in (1, 1.5, 2, 2.5, 3):
        for fill, cost in (('close', 5e-4), ('close', 10e-4), ('open', 5e-4), ('open', 10e-4)):
            r, n2, tr = rsi2(x, fill=fill, cost=cost); m = mix(r, n2)
            print(f"  {x}x {fill:5s} {cost*1e4:.0f}bp  mix {fmt(stats(m))}  alone {fmt(stats(r))}  stack<50% {((1 - .3 * N - n2) < .5).mean():.1%} max gross {n2.max():.2f}")
    r, n2, tr = rsi2(); print('\ntrade tails (1x, per-trade, all | IS | OOS):', tails(tr))
    for x in (1, 2):
        r, n2, _ = rsi2(x); m = mix(r, n2)
        mo = (1 + m).groupby(m.index.to_period('M')).prod() - 1
        print(f'  mix {x}x worst day {m.min()*100:.2f}% worst month {mo.min()*100:.2f}% best 3 months share {mo.nlargest(3).sum()/mo.sum():.0%}')
    d = mix(*rsi2(2)[:2]) - BASE; dm = d.groupby(d.index.to_period('M')).sum(); dm.index = dm.index.to_timestamp()
    print('2x minus 1x, monthly diffs:', tails(dm))

if PART == 'tsy':
    F = ['IEI', 'IEF', 'TLT', 'AGG', 'LQD', 'GOVT', 'BIL']
    B = yf.download(F, start='2007-06-01', progress=False, auto_adjust=True)['Close']; BR = B.pct_change()
    d = BR.index.to_series(); m = d.dt.to_period('M')
    left = d.groupby(m).transform(lambda z: len(z) - 1 - pd.Series(range(len(z)), z.index))   # sessions left in the month
    first = d.groupby(m).transform(lambda z: pd.Series(range(len(z)), z.index))                # sessions since month start
    def leg(a, k, j, cost=2e-4):   # held from the close k sessions before month end through j sessions of next month
        pos = ((left < k) | (first < j)).astype(float).shift().fillna(0)   # position earning day t
        ex = BR[a] - BR['BIL']
        r = pos * ex - cost * pos.diff().abs()
        tid = (pos.diff() == 1).cumsum(); tr = r[pos > 0].groupby(tid[pos > 0]).sum()
        tr.index = r[pos > 0].groupby(tid[pos > 0]).apply(lambda z: z.index[0]); return r.dropna(), tr
    rows = []
    for a, k, j in itertools.product(F[:-1], range(1, 8), range(0, 3)):
        r, tr = leg(a, k, j); ov = r.reindex(sess).fillna(0)
        rows.append(dict(leg=a, k=k, j=j, pre2020=sh(r[:'2019']), IS=sh(r[IS]), OOS=sh(r[OOS]), all08=sh(r['2008':]), pct_yr=r.mean() * 252 * 100,
                         neg_yrs=int(((1 + r).groupby(r.index.year).prod() < 1).sum()), mix_IS=sh((BASE + ov)[IS]), mix_OOS=sh((BASE + ov)[OOS])))
    T = pd.DataFrame(rows); print(f'{len(T)} variants (pick on pre-2020 + IS)')
    T['pick'] = (T.pre2020 + T.IS) / 2
    print(T.sort_values('pick', ascending=False).head(25).round(2).to_string(index=False))
    print('\nplateau by leg (mean over k 2-5, j 0-1):'); print(T[T.k.between(2, 5) & (T.j <= 1)].groupby('leg')[['pre2020', 'IS', 'OOS', 'mix_IS', 'mix_OOS']].mean().round(2))
    print('\nplateau by k (IEF, j 0):'); print(T[(T.leg == 'IEF') & (T.j == 0)].set_index('k')[['pre2020', 'IS', 'OOS']].round(2).T)
    top = T.sort_values('pick', ascending=False).iloc[0]
    for a, k, j in {(top.leg, int(top.k), int(top.j)), ('IEF', 3, 0)}:
        r, tr = leg(a, k, j); print(f'\n{a} last {k} + {j}: alone {fmt(stats(r["2020-03":]))}; per-trade tails {tails(tr["2020-03":])}')
        print('  pre-2020 trades:', tails(tr[:'2019']).split(' | ')[0])
        for w in (.5, 1, 2, 3):
            ov = w * r.reindex(sess).fillna(0); print(f'  mix + {w}x: {fmt(stats(BASE + ov))}')
        r10, _ = leg(a, k, j, 5e-4); print(f'  5bp a side alone IS {sh(r10[IS]):.2f} OOS {sh(r10[OOS]):.2f}')

if PART == 'mom':
    import json
    from engine import data
    TOP = {pd.Timestamp(dd): [kk.replace('-', '.') for kk in v] for dd, v in json.load(open('engine/.cache/top30_sp_pit.json')).items()}
    fresh = lambda b: b[(g := b.index.to_series().diff().dt.days > 20).cumsum() == g.sum()]
    names = sorted({kk for v in TOP.values() for kk in v})
    spy = data.bars('SPY', start='2017-06-01').adj_close
    P = pd.DataFrame({kk: fresh(data.bars(kk, start='2017-06-01')).adj_close for kk in names}).reindex(spy.index).ffill(limit=5)
    M = pd.DataFrame(False, P.index, names)
    for dd, v in TOP.items():
        if dd in M.index: M.loc[dd, v] = True
    Rr, rsp = P.pct_change(), spy.pct_change()
    beta = Rr.rolling(252, min_periods=126).cov(rsp).div(rsp.rolling(252, min_periods=126).var(), axis=0)
    res = Rr - beta.shift(1).mul(rsp, axis=0)
    def sig(kind, L, s=21):
        if kind == 'raw': return P.shift(s) / P.shift(L) - 1
        x = res.rolling(L - s).sum().shift(s)
        return x if kind == 'res' else x / res.rolling(L - s).std().shift(s)
    def book(S, k, H, side, phase=0, cost=5e-4, hcost=1e-4):
        r = S.where(M).rank(axis=1, ascending=False); n = M.sum(axis=1)
        w = r.le(k).astype(float).div(k)
        if side == 'ls': w = w - r.gt(n.sub(k), axis=0).astype(float).div(k)
        w = w.iloc[phase::H].reindex(P.index).ffill().shift(1).fillna(0)
        hb = (w * beta.shift(1)).sum(axis=1)
        g = (w * Rr.fillna(0)).sum(axis=1) - hb * rsp - w.diff().abs().sum(axis=1) * cost - hb.diff().abs() * hcost
        return g.reindex(sess).fillna(0)
    grid = list(itertools.product(('raw', 'res', 'resz'), (63, 126, 252), (3, 5, 10), (5, 21), ('long', 'ls')))
    S = {(kd, L): sig(kd, L) for kd in ('raw', 'res', 'resz') for L in (63, 126, 252)}
    rows, rets = [], {}
    for kd, L, k, H, side in grid:
        r = sum(book(S[kd, L], k, H, side, ph) for ph in range(0, H, max(1, H // 5))) / len(range(0, H, max(1, H // 5)))   # phase-averaged
        rets[kd, L, k, H, side] = r
        rows.append(dict(kind=kd, L=L, k=k, H=H, side=side, IS=sh(r[IS]), OOS=sh(r[OOS]), mixIS=sh((BASE + .25 * r)[IS]), mixOOS=sh((BASE + .25 * r)[OOS]), corr=r.corr(BASE)))
    T = pd.DataFrame(rows)
    # neighbour plateau: mean IS Sharpe of the cell and its one-step neighbours in L and k (same kind, H, side)
    Ls, ks = [63, 126, 252], [3, 5, 10]
    T['nbIS'] = [T[(T.kind == x.kind) & (T.H == x.H) & (T.side == x.side) & T.L.isin(Ls[max(0, Ls.index(x.L) - 1):Ls.index(x.L) + 2])
                   & T.k.isin(ks[max(0, ks.index(x.k) - 1):ks.index(x.k) + 2])].IS.mean() for x in T.itertuples()]
    print(f'{len(T)} variants, phase-averaged rebalance, 5 bp + 1 bp hedge'); print(T.sort_values('nbIS', ascending=False).head(20).round(2).to_string(index=False))
    # deflated Sharpe of the IS best (Bailey & Lopez de Prado 2014), daily
    best = T.sort_values('IS', ascending=False).iloc[0]; rb = rets[tuple(best[['kind', 'L', 'k', 'H', 'side']])][IS]
    srs = T.IS / 252 ** .5; Nn = len(T); g = 0.5772
    sr0 = srs.std() * ((1 - g) * norm.inv_cdf(1 - 1 / Nn) + g * norm.inv_cdf(1 - 1 / (Nn * math.e)))
    srh, n, sk, ku = rb.mean() / rb.std(), len(rb), rb.skew(), rb.kurt() + 3
    dsr = norm.cdf((srh - sr0) * (n - 1) ** .5 / (1 - sk * srh + (ku - 1) / 4 * srh ** 2) ** .5)
    print(f"\nIS best {best[['kind', 'L', 'k', 'H', 'side']].tolist()} IS {best.IS:.2f}: deflated Sharpe prob {dsr:.2f} (expected max of {Nn} noise ann {sr0 * 252 ** .5:.2f})")
    pk = T.sort_values('nbIS', ascending=False).iloc[0]; key = tuple(pk[['kind', 'L', 'k', 'H', 'side']]); r = rets[key]
    print(f'plateau pick {key}: alone {fmt(stats(r))}')
    print('  monthly tails:', tails(r.groupby(r.index.to_period('M')).sum().pipe(lambda z: z.set_axis(z.index.to_timestamp()))))
    for w in (.1, .25, .5, 1):
        print(f'  mix + {w}x: {fmt(stats(BASE + w * r))}')
    print('  10 bp a side: IS %.2f OOS %.2f' % (sh(book(S[key[:2]], *key[2:], cost=1e-3)[IS]), sh(book(S[key[:2]], *key[2:], cost=1e-3)[OOS])))
    print('\nshare of grid with OOS Sharpe > 0: %.0f%%; corr IS vs OOS Sharpe across grid %.2f' % ((T.OOS > 0).mean() * 100, T.IS.corr(T.OOS)))
    print('long side only, OOS > 0: %.0f%%; ls OOS > 0: %.0f%%' % ((T[T.side == 'long'].OOS > 0).mean() * 100, (T[T.side == 'ls'].OOS > 0).mean() * 100))
