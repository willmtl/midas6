"""Short-squeeze way in on SEC Rule 201: once a stock trades 10% under the prior close, short sales may not hit the bid for the rest
of that day and all of the next, so on a heavily shorted name new shorts cannot press it while old shorts can still cover (log 21 only
priced puts after the trigger). Names with SI / shares >= 15% at the last usable Polygon report, close >= $1, 20-session dollar
volume >= $1M, no split, 2020+. Day d groups: 'ssr' low <= 90% of the prior close; 'near' low 90-93% (no restriction, same kind of
selloff); 'all' every name-day (control). Entries: close of d, or open of d+1. Exit at the close of d+1 / d+3 / d+5, stop none / -15%
on daily bars (gap through fills at the open). Cost 0.5% round trip >= $5, 1.5% under. IS 2020-23, OOS 2024+; ssr minus near is the
Rule 201 effect; walk-forward over the grid by year; tails.
  deck-stack exec backend -- timeout 1h env THREADS=1 python -u -W ignore -m engine.experiments.squeeze_ssr"""
import itertools, numpy as np, pandas as pd
import engine.experiments.squeeze_entry as E
import engine.experiments.squeeze_fade as F
from engine.experiments.squeeze_siprint import stats
OUT = 'engine/reports/squeeze_ssr'
ENTRIES, HOLDS, STOPS = ('close', 'open'), (1, 3, 5), (0, .15)
K = ['grp', 'entry', 'hold', 'stop']

if __name__ == '__main__':
    Q = E.panels(); Q['DV20'] = E.dv20(Q); P = Q['P']; idx, cols, n = Q['idx'], Q['cols'], len(Q['idx'])
    C, O, Lo = Q['C'].values, Q['O'].values, Q['L'].values; SPL = E.splits(Q['C'])
    ft = {k: P['feats'][k].reindex(index=idx, columns=cols) for k in ('lsip', 'lsip_na')}
    sip = np.exp(ft['lsip']).where(ft['lsip_na'] == 0).values
    pc = np.vstack([np.full((1, C.shape[1]), np.nan), C[:-1]]); low = Lo / pc
    ok = (C >= 1) & (Q['DV20'].values >= 1e6) & np.asarray(idx >= '2020-01-01')[:, None] & (np.nan_to_num(sip) >= .15)
    grp = np.where(low <= .9, 1, np.where(low <= .93, 2, 3)); rng = np.random.default_rng(0)
    ii, jj = np.nonzero(ok & np.isfinite(low)); keep = (ii >= 1) & (ii + 6 < n); ii, jj = ii[keep], jj[keep]
    keep = np.array([not SPL[i - 1:i + 6, j].any() for i, j in zip(ii, jj)], bool); ii, jj = ii[keep], jj[keep]
    rows = []
    for i, j in zip(ii, jj):
        g = {1: 'ssr', 2: 'near', 3: 'all'}[grp[i, j]]
        if g == 'all' and rng.random() > .1: continue   # 10% sample of ordinary days is plenty for a control
        for en, st in itertools.product(ENTRIES, STOPS):
            px, s0 = (C[i, j], i + 1) if en == 'close' else (O[i + 1, j], i + 1)
            if not px > 0: continue
            cost, sp, out = (.005 if px >= 5 else .015), px * (1 - st) if st else 0, np.nan
            for d in range(s0, i + 6):
                o, l, c = O[d, j], Lo[d, j], C[d, j]
                if not np.isfinite(c): continue
                if en == 'open' and d == s0: o = np.inf   # bought at this open
                if o <= sp: out = o; break
                if l <= sp: out = sp; break
                out = c
                if d - i in HOLDS: rows.append((g, en, d - i, st, idx[i], cols[j], out / px - 1 - cost))
            else: continue
            rows += [(g, en, h, st, idx[i], cols[j], out / px - 1 - cost) for h in HOLDS if h >= d - i]   # stopped: same exit for longer holds
    R = pd.DataFrame(rows, columns=K + ['d', 't', 'r']).dropna(); R['oos'] = R.d >= F.IS_END; R['y'] = R.d.dt.year
    ev = R[(R.entry == 'close') & (R.hold == 1) & (R.stop == 0)].grp.value_counts().to_dict()
    out = [f'name-days on SI >= 15% names: {ev} (all = 10% sample)', '\nmedian IS | OOS (n), mean ex-top 5% IS | OOS, per config']
    tm = lambda s: s.sort_values().iloc[:max(1, int(len(s) * .95))].mean() if len(s) else np.nan
    G = R.groupby(K + ['oos']).r.agg(['size', 'median', tm]).unstack()
    for c, g in G.iterrows():
        out.append(f'  {c[0]:4s} buy {c[1]:5s} hold {c[2]} stop {c[3]:3.0%}  {g["median"][False]:+6.1%} | {g["median"][True]:+6.1%}  '
                   f'(n {g["size"][False]:.0f} | {g["size"][True]:.0f})  ex-top5% {g["<lambda_0>"][False]:+6.1%} | {g["<lambda_0>"][True]:+6.1%}')
    out.append('\nRule 201 effect: ssr minus near median, IS | OOS')
    M = G['median']
    for c in M.loc['ssr'].index: out.append(f'  buy {c[0]:5s} hold {c[1]} stop {c[2]:3.0%}  {M.loc[("ssr",) + c][False] - M.loc[("near",) + c][False]:+6.1%} | '
                                            f'{M.loc[("ssr",) + c][True] - M.loc[("near",) + c][True]:+6.1%}')
    out.append('\nwalk-forward: best ssr config (median, n >= 30) on earlier years, traded the next year')
    wf, picks = [], []
    for y in range(2021, int(R.y.max()) + 1):
        tr = R[(R.grp == 'ssr') & (R.y < y)].groupby(K).r.agg(['size', 'median']); tr = tr[tr['size'] >= 30]
        c = tr['median'].idxmax(); h = R[(R.y == y) & np.logical_and.reduce([R[k] == v for k, v in zip(K, c)])]
        wf.append(h); picks.append(f'{y}: buy {c[1]} hold {c[2]} stop {c[3]:.0%} -> {h.r.median():+.1%} (n {len(h)})')
    W = pd.concat(wf); out += ['  ' + '; '.join(picks), f'  next-year {stats(W.r)}', f'  ex-2021 {stats(W.r[W.y != 2021])}',
                               f'  ex-GME/AMC/BBBY {stats(W.r[~W.t.isin(["GME", "AMC", "BBBY"])])}']
    txt = '\n'.join(out); open(f'{OUT}.txt', 'w').write(txt + '\n'); print(txt)
