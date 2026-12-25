"""Proper test of log 198/199's lone survivor (buy 5% under the next open after a top-0.5% alarm name rises >= 25% in 3 sessions;
stop -25%, target +30%, 10 sessions), which was picked as the best of 1,908 configs and so carries selection bias.
(a) walk-forward: each year from 2021, pick the dip config with the best median over all earlier years (n >= 30) and trade it that
    year only; the concatenated next-year trades are the honest out-of-sample result;
(b) neighbourhood of the chosen config: dip depth, stop, target, time, alarm cut, rise trigger one at a time (plateau or spike?);
(c) fills: the limit fills only when a 5-minute low trades 1% through it (queue / adverse selection);
(d) chosen config per year, ex-top 5%, ex-GME/AMC/BBBY, 12-month block bootstrap of the OOS median;
(e) the forward paper signals (paper/squeeze_dip.jsonl) scored on the bars that exist so far.
Same mechanics and costs as squeeze_entry4 (0.5% round trip >= $5, 1.5% under).
  deck-stack exec backend -- timeout 3h env THREADS=1 python -u -W ignore -m engine.experiments.squeeze_dip_test"""
import json, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
import engine.experiments.squeeze_entry as E
import engine.experiments.squeeze_entry2 as E2
import engine.experiments.squeeze_entry3 as E3
import engine.experiments.squeeze_entry4 as E4
import engine.experiments.squeeze_fade as F
OUT = 'engine/reports/squeeze_dip_test'
DIPS, SLIPS = (.03, .04, .05, .06, .07, .1), (0, .01)
GRID = (.15, .2, .25, .3, .35), (0, .2, .25, .3, .35, .4, .5), (5, 7, 10, 15, 20)
BASE = dict(univ='q0.5%', g=.25, dip=.05, slip=0, stop='0.25', target=.3, time=10)
MEME = {'GME', 'AMC', 'BBBY'}

def entries(T, B):
    """Dip entries per (event, depth, slip): first 5-minute bar 09:30-15:30 whose low reaches open x (1 - dip) x (1 - slip)."""
    out = []
    for x, b in zip(T.itertuples(), B):
        if b is None or len(b) < 10: continue
        tm = (b.index.hour * 60 + b.index.minute).values; o, h, l = (b[k].values.astype(float) for k in ('open', 'high', 'low'))
        for dp in DIPS:
            for sl in SLIPS:
                lev = o[0] * (1 - dp); ks = np.nonzero((l <= lev * (1 - sl)) & (tm >= 570) & (tm < 930))[0]
                if not len(ks): continue
                k = ks[0]; px = min(lev, o[k])
                out.append((x.Index, f'{dp}/{sl}', px, l[:k + 1].min(), l[k + 1:].min() if k + 1 < len(b) else np.inf,
                            h[k + 1:].max() if k + 1 < len(b) else -np.inf, b.close.iloc[-1]))
    return pd.DataFrame(out, columns=['ev', 'rule', 'px', 'daylow', 'lo_after', 'hi_after', 'c0'])

def run(T, B, Q):
    """Full stop / target / time grid without slip; the 1%-through fill only for the log 198 exits (memory)."""
    X = entries(T, B); R = []
    for sl, grid in ((0, GRID), (.01, ((.25,), (.3,), (10,)))):
        E4.STOPS, E4.TARGETS, E4.TIMES = grid   # simulate() reads these
        R.append(E4.simulate(T, X[X.rule.str.endswith(f'/{sl}')], Q))
    R = pd.concat(R, ignore_index=True)
    R[['dip', 'slip']] = R.rule.str.split('/', expand=True).astype(float); R['y'] = pd.to_datetime(R.d).dt.year
    return R

def pick(R, c):
    return R[np.logical_and.reduce([R[k] == v for k, v in c.items()])]

def stats(g):
    r = g.r.sort_values(); top = r.iloc[:max(1, int(len(r) * .95))] if len(r) >= 20 else r
    return (f'n {len(g):4d} median {r.median():+6.1%} win {(r > 0).mean():4.0%} mean ex-top5% {top.mean():+6.1%} '
            f'worst {r.min():+6.1%} best {r.max():+6.1%} | median ex-GME/AMC/BBBY {g.r[~g.t.isin(MEME)].median():+6.1%}') if len(g) else 'n 0'

if __name__ == '__main__':
    Q = E.panels(); Q['DV20'] = E.dv20(Q); FE, _ = F.borrow(Q['idx'], Q['cols']); SPL = E.splits(Q['C']); idx, n = Q['idx'], len(Q['idx'])
    T0 = E3.events(Q, FE); T0 = T0[T0.univ.isin(['q0.5%', 'q2%']) & (T0.trig == 'early')]
    T = T0[T0.i + 1 + F.H <= n]
    T = T[[not SPL[max(i - 1, 0):i + 1 + F.H, j].any() for i, j in zip(T.i, T.j)]].reset_index(drop=True)
    T['d'] = idx[T.i]; T['t'] = Q['cols'][T.j]
    F.say('events', len(T), T.groupby(['univ', 'g']).size().to_dict())
    with ThreadPoolExecutor(8) as ex: B = list(ex.map(lambda r: E2.fetch_5m(r[0], idx[r[1] + 1]), zip(T.t, T.i)))
    R = run(T, B, Q); R['oos'] = R.d >= F.IS_END; F.say('trades', len(R))
    K = ['univ', 'g', 'dip', 'slip', 'stop', 'target', 'time']
    G = R.groupby(K).agg(n=('r', 'size'), med=('r', 'median')).reset_index()
    out = [f'events {len(T)} ({T.groupby(["univ", "g"]).size().to_dict()}), configs {len(G)}']

    out.append('\n(a) walk-forward: best dip config on all earlier years (median, n >= 30, no slip), traded the next year')
    wf = []
    for y in range(2021, int(R.y.max()) + 1):
        tr = R[(R.y < y) & (R.slip == 0)].groupby(K).r.agg(['size', 'median']); tr = tr[tr['size'] >= 30]
        if not len(tr): continue
        c = dict(zip(K, tr['median'].idxmax())); g = pick(R[R.y == y], c); wf.append(g)
        out.append(f'  {y}: {c["univ"]} +{c["g"]:.0%} dip {c["dip"]:.0%} stop -{float(c["stop"]):.0%} target {c["target"]:.0%} '
                   f'time {c["time"]} (train median {tr["median"].max():+.1%})  ->  {stats(g)}')
    out.append('  all next-year trades: ' + stats(pd.concat(wf)) if wf else '  none')

    out.append('\n(b) neighbourhood of the log 198 config (one parameter changed at a time), median IS | OOS (n)')
    grid = {'dip': DIPS, 'stop': [str(s) for s in GRID[0]], 'target': GRID[1], 'time': GRID[2], 'univ': ('q0.5%', 'q2%'), 'g': (.15, .25)}
    for k, vals in grid.items():
        for v in vals:
            g = pick(R, dict(BASE, **{k: v}))
            out.append(f'  {k:6s} {str(v):6s} {g.r[~g.oos].median():+6.1%} | {g.r[g.oos].median():+6.1%}  (n {(~g.oos).sum()} | {g.oos.sum()})'
                       + ('  <- log 198' if v == BASE[k] else ''))
    M = R[(R.univ == 'q0.5%') & (R.slip == 0)].groupby(K + ['oos']).r.median().unstack()
    out.append(f'  all {len(M)} top-0.5% dip configs (both triggers): positive median IS {(M[False] > 0).mean():.0%}, OOS {(M[True] > 0).mean():.0%}, '
               f'both {((M[False] > 0) & (M[True] > 0)).mean():.0%}')

    out.append('\n(c)+(d) log 198 config, no slip vs limit traded 1% through')
    for sl in SLIPS:
        g = pick(R, dict(BASE, slip=sl)); out.append(f'  slip {sl:.0%} IS  {stats(g[~g.oos])}'); out.append(f'  slip {sl:.0%} OOS {stats(g[g.oos])}')
    g = pick(R, BASE); out.append('  per year: ' + ', '.join(f'{y} {h.r.median():+.1%} (n {len(h)})' for y, h in g.groupby('y')))
    o = g[g.oos].assign(m=lambda x: pd.to_datetime(x.d).dt.to_period('M')); ms = o.m.unique(); rng = np.random.default_rng(0)
    bs = [o[o.m.isin(rng.choice(ms, len(ms)))].r.median() for _ in range(2000)] if len(ms) else [np.nan]
    out.append(f'  OOS median, month-block bootstrap: 5% {np.nanpercentile(bs, 5):+.1%}, 95% {np.nanpercentile(bs, 95):+.1%}, P(median > 0) {np.nanmean(np.array(bs) > 0):.0%}')

    out.append('\n(e) forward paper signals (scored on bars so far; open = fewer sessions than the 10-session hold)')
    led = [json.loads(l) for l in E4.PAPER.read_text().splitlines()] if E4.PAPER.exists() else []
    P = pd.DataFrame([dict(i=idx.get_loc(pd.Timestamp(r['date'])), j=Q['cols'].get_loc(r['ticker']), univ='q0.5%', trig='early', g=.25,
                           d=pd.Timestamp(r['date']), t=r['ticker']) for r in led if r['ticker'] in Q['cols'] and pd.Timestamp(r['date']) in idx])
    P = P[P.i + 1 < n].reset_index(drop=True) if len(P) else P
    if len(P):
        PB = [E2.fetch_5m(t, idx[i + 1]) for t, i in zip(P.t, P.i)]
        S = pick(run(P, PB, Q), {k: v for k, v in BASE.items() if k not in ('univ', 'g')})
        for x in P.itertuples():
            s = S[(S.t == x.t) & (S.d == x.d)]
            out.append(f'  {x.t:6s} {x.d.date()}  ' + (f'filled {s.entry.iat[0]:.2f}  r {s.r.iat[0]:+.1%}' if len(s) else 'no 5% dip next day (no trade)')
                       + ('  (open)' if x.i + 10 >= n else ''))
    out.append(f'  ledger {len(led)}, scoreable {len(P)}, last panel day {idx[-1].date()}')
    txt = '\n'.join(out); open(f'{OUT}.txt', 'w').write(txt + '\n'); print(txt)
