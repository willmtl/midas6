"""Short-squeeze way in with convexity: buy calls on the alarm day itself, before any confirmation (log 187 tried call spreads on 101
alarms; log 191 bought options only after confirmation). Same 1,993 first-day top-2% alarm events as squeeze_combo, chains from its
cache (W.eod_chain, DTE <= 75, sessions d-5..d+11, closing quotes). Buy the call nearest delta 0.5 / 0.25 (IV from the mid), 30-60 DTE,
at the ask on d; sell at the bid on d+5 / d+10, or earlier at the bid once it reaches +100% / +300% of the cost. A missing quote on
a day is skipped; no quote at all after entry = worthless. Per trade return on premium. IS 2020-23, OOS 2024+; walk-forward by year
on mean ex-top 5% (a lottery pays in the tail, so the median says little); ex-GME/AMC/BBBY, ex-2021, share of profit from the top 5.
  deck-stack exec backend -- timeout 1h env THREADS=1 python -u -W ignore -m engine.experiments.squeeze_calls"""
import itertools, numpy as np, pandas as pd
import engine.vol as V
import engine.experiments.short_squeeze_warn as W
import engine.experiments.squeeze_entry as E
import engine.experiments.squeeze_entry3 as E3
import engine.experiments.squeeze_fade as F
OUT = 'engine/reports/squeeze_calls'
DELTAS, HOLDS, TPS = (.5, .25), (5, 10), (1, 3, 0)
K = ['delta', 'hold', 'tp']

def stats(r, t, d):
    if not len(r): return 'n 0'
    s = r.sort_values(); top = s.iloc[:max(1, int(len(s) * .95))]; win = r[r > 0].sum()
    return (f'n {len(r):4d} median {r.median():+6.0%} win {(r > 0).mean():4.0%} mean {r.mean():+6.1%} ex-top5% {top.mean():+6.1%} '
            f'top-5 share of gains {r.nlargest(5).clip(lower=0).sum() / win if win else 0:4.0%} best {r.max():+6.0%} | ex-GME/AMC/BBBY mean '
            f'{r[~t.isin(["GME", "AMC", "BBBY"])].mean():+6.1%} ex-2021 mean {r[d.dt.year != 2021].mean():+6.1%}')

def trades(q, d, days, spot):
    a = q[(q.date == d) & (q.right == 'C') & (q.ask > 0) & (q.bid >= 0)].copy()
    a = a[((a.expiration - d).dt.days >= 30) & ((a.expiration - d).dt.days <= 60)]
    if not len(a): return []
    a = a[a.expiration == a.expiration.min()]; T = (a.expiration - d).dt.days / 365
    a['dl'] = [V.bs_delta(spot, k, tt, V.implied_vol((b + s) / 2, spot, k, tt, 'C') or np.nan, 'C') for k, tt, b, s in zip(a.strike, T, a.bid, a.ask)]
    out = []
    for dl in DELTAS:
        c = a.dropna(subset=['dl'])
        if not len(c): continue
        c = c.loc[(c.dl - dl).abs().idxmin()]; px = c.ask
        qq = q[(q.right == 'C') & (q.expiration == c.expiration) & (q.strike == c.strike)].set_index('date'); path = qq.bid
        mid = ((qq.bid + qq.ask) / 2).reindex(days[1:]).ffill(); m0 = (c.bid + c.ask) / 2   # diagnostic: spread-free return
        for h, tp in itertools.product(HOLDS, TPS):
            ex = 0.
            for day in days[1:h + 1]:
                if day not in path.index or not np.isfinite(path[day]): continue
                ex = path[day]
                if tp and ex >= px * (1 + tp): break
            out.append((dl, h, tp, ex / px - 1, (c.ask - c.bid) / m0, mid.iloc[h - 1] / m0 - 1 if np.isfinite(mid.iloc[h - 1]) else np.nan,
                        not path.reindex(days[1:h + 1]).notna().any()))
    return out

if __name__ == '__main__':
    Q = E.panels(); Q['DV20'] = E.dv20(Q); idx, cols, n = Q['idx'], Q['cols'], len(Q['idx']); C = Q['C']
    FE, _ = F.borrow(idx, cols)
    T = E3.events(Q, FE); T = T[(T.univ == 'q2%') & (T.trig == 'first') & (T.i >= 5) & (T.i + 12 < n)].reset_index(drop=True)
    rows = []
    for k, x in enumerate(T.itertuples()):
        i, t = x.i, cols[x.j]
        try:
            q = W.eod_chain(t, idx[i - 5], idx[i + 11])
            for r in trades(q, idx[i], idx[i:i + 11], C.iat[i, x.j]): rows.append((t, idx[i], float(Q['SP'].iat[i, x.j])) + r)
        except Exception as e: F.say('chain fail', t, idx[i].date(), e)
        if k % 200 == 0: F.say(k, len(T))
    R = pd.DataFrame(rows, columns=['t', 'd', 'score'] + K + ['r', 'spr', 'midr', 'noq']); R['oos'] = R.d >= F.IS_END; R['y'] = R.d.dt.year
    out = [f'events {len(T)}, with a 30-60 DTE call {R.drop_duplicates(["t", "d"]).shape[0]}', '\nper config, IS | OOS']
    for c, g in R.groupby(K):
        out.append(f'  delta {c[0]:.2f} hold {c[1]:2d} take {f"+{c[2]:.0%}" if c[2] else "none":5s}')
        for nm, z in (('IS', g[~g.oos]), ('OOS', g[g.oos])): out.append(f'    {nm:3s} ' + stats(z.r, z.t, z.d))
    out.append('\nspread and quotes (entry spread / mid, mid-to-mid return to the hold day, no exit quote at all -> counted -100%)')
    for c, g in R[R.tp == 0].groupby(['delta', 'hold']):
        out.append(f'  delta {c[0]:.2f} hold {c[1]:2d}: spread median {g.spr.median():.0%}, mid-to-mid median {g.midr.median():+.0%} mean '
                   f'{g.midr.mean():+.1%} (IS {g.midr[~g.oos].mean():+.1%}, OOS {g.midr[g.oos].mean():+.1%}), no exit quote {g.noq.mean():.0%}')
    wf, picks = [], []
    for y in range(2021, int(R.y.max()) + 1):
        tr = R[R.y < y].groupby(K).r.apply(lambda s: s.sort_values().iloc[:max(1, int(len(s) * .95))].mean())
        c = tr.idxmax(); h = R[(R.y == y) & (R.delta == c[0]) & (R.hold == c[1]) & (R.tp == c[2])]; wf.append(h)
        picks.append(f'{y}: delta {c[0]} hold {c[1]} take {c[2]} -> mean {h.r.mean():+.1%} (n {len(h)})')
    h = pd.concat(wf); out += ['\nwalk-forward (pick by mean ex-top 5% on earlier years): ' + '; '.join(picks), '  next-year ' + stats(h.r, h.t, h.d)]
    txt = '\n'.join(out); open(f'{OUT}.txt', 'w').write(txt + '\n'); print(txt)
