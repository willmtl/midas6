"""Short-squeeze long entries intraday, for log 196's setups (first day in the universe, early +15/25% in 3 sessions, second leg) on the
squeeze alarms (IS top-0.5% / top-2% cut) and hard-to-borrow names (fee >= 20%); the all-high-SI universe is skipped (29k events).
Entry on day e = trigger day + 1, Polygon 5-minute bars (raw):
  open - the open (log 196's entry, the baseline); PH - first bar trading above the trigger day's high, fill max(level, bar open);
  ORB - after 10:00, first bar above the 09:30-10:00 high; dip - first bar trading 5% under the open, fill min(level, bar open).
  Entries after 15:30 skipped.
Exits: stop at the day's low up to the entry bar ('daylow') or entry x (1 - 15/25%), target none / +30% / +60%, checked from the next
bar (stop first), then on daily bars (gaps fill at the open); else the close of session T (T = 1: same-day close).
Costs 0.5% round trip at >= $5, 1.5% under (as log 189). Grid fit on IS 2020-23 by median (n >= 30), judged on OOS 2024+.
  deck-stack exec backend -- timeout 3h env THREADS=1 python -u -W ignore -m engine.experiments.squeeze_entry4"""
import itertools, json, os, sys, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
import engine.experiments.squeeze_entry as E
import engine.experiments.squeeze_entry2 as E2
import engine.experiments.squeeze_entry3 as E3
import engine.experiments.squeeze_fade as F
OUT = 'engine/reports/squeeze_entry4'
RULES, STOPS, TARGETS, TIMES = ('open', 'PH', 'ORB', 'dip'), ('daylow', .15, .25), (0, .3, .6), (1, 5, 10, 20)
K = ['univ', 'trig', 'g', 'rule', 'stop', 'target', 'time']
PAPER = F.D.ROOT / 'paper' / 'squeeze_dip.jsonl'

def paper():
    """Forward test of log 198's lone survivor (run by squeeze_fade paper, weekdays): log each new top-0.5% alarm name up >= 25% in
    3 sessions (last 5 sessions) to an append-only ledger. The trade (buy 5% under the next open, stop -25%, target +30%, 10 sessions)
    is scored later from 5-minute bars by this backtest; the ledger only fixes the signals before the outcome is known."""
    rows = [json.loads(l) for l in PAPER.read_text().splitlines()] if PAPER.exists() else []
    seen = {(r['date'], r['ticker']) for r in rows}
    Q = E.panels(); Q['DV20'] = E.dv20(Q); FE, _ = F.borrow(Q['idx'], Q['cols']); idx, last = Q['idx'], len(Q['idx']) - 1
    T = E3.events(Q, FE); T = T[(T.univ == 'q0.5%') & (T.trig == 'early') & (T.g == .25) & (T.i >= last - 4)]
    new = [dict(date=str(idx[x.i].date()), recorded=str(pd.Timestamp.now('UTC')), ticker=Q['cols'][x.j], close=float(Q['C'].iat[x.i, x.j]))
           for x in T.itertuples()]
    new = [r for r in new if (r['date'], r['ticker']) not in seen]
    PAPER.parent.mkdir(parents=True, exist_ok=True)
    with PAPER.open('a') as f: f.writelines(json.dumps(r) + '\n' for r in new)
    print(f'{len(new)} new dip signals, ledger {len(rows) + len(new)}')
    for r in new: print(r)

if __name__ == '__main__' and sys.argv[1:] == ['paper']: paper(); sys.exit()

def entries(T, Q, B):
    """One row per (event, rule): entry price, same-day low so far, and the later bars' low / high / close."""
    Hi, out = Q['H'].values, []
    for x, b in zip(T.itertuples(), B):
        if b is None or len(b) < 10: continue
        tm = (b.index.hour * 60 + b.index.minute).values; o, h, l = (b[k].values.astype(float) for k in ('open', 'high', 'low'))
        orh = h[tm < 600].max() if (tm < 600).any() else np.nan
        for rule in RULES:
            if rule == 'open': k, px = 0, o[0]
            else:
                lev = {'PH': Hi[x.i, x.j], 'ORB': orh, 'dip': o[0] * .95}[rule]
                if not np.isfinite(lev): continue
                ks = np.nonzero(((h > lev) if rule != 'dip' else (l <= lev)) & (tm >= (600 if rule == 'ORB' else 570)) & (tm < 930))[0]
                if not len(ks): continue
                k = ks[0]; px = max(lev, o[k]) if rule != 'dip' else min(lev, o[k])
            if not px > 0: continue
            out.append((x.Index, rule, px, l[:k + 1].min(), l[k + 1:].min() if k + 1 < len(b) else np.inf,
                        h[k + 1:].max() if k + 1 < len(b) else -np.inf, b.close.iloc[-1]))
    return pd.DataFrame(out, columns=['ev', 'rule', 'px', 'daylow', 'lo_after', 'hi_after', 'c0'])

def simulate(T, X, Q):
    C, O, Hi, Lo, n = Q['C'].values, Q['O'].values, Q['H'].values, Q['L'].values, len(Q['idx'])
    rows = []
    for x in X.itertuples():
        ev = T.loc[x.ev]; e = ev.i + 1
        for s, tg, tm in itertools.product(STOPS, TARGETS, TIMES):
            st = min(x.daylow if s == 'daylow' else x.px * (1 - s), x.px * .999); up = x.px * (1 + tg)
            if x.lo_after <= st: out = st
            elif tg and x.hi_after >= up: out = up
            else:
                out = x.c0
                for d in range(e + 1, min(e + tm, n)):
                    o, h, l, c = O[d, ev.j], Hi[d, ev.j], Lo[d, ev.j], C[d, ev.j]
                    if not np.isfinite(c): continue
                    if o <= st: out = o; break
                    if l <= st: out = st; break
                    if tg and o >= up: out = o; break
                    if tg and h >= up: out = up; break
                    out = c
            rows.append((ev.univ, ev.trig, ev.g, x.rule, str(s), tg, tm, ev.d, ev.t, x.px, out / x.px - 1 - (.005 if x.px >= 5 else .015)))
    return pd.DataFrame(rows, columns=K + ['d', 't', 'entry', 'r'])

if __name__ == '__main__':
    Q = E.panels(); Q['DV20'] = E.dv20(Q); FE, _ = F.borrow(Q['idx'], Q['cols']); SPL = E.splits(Q['C']); idx, n = Q['idx'], len(Q['idx'])
    T = E3.events(Q, FE); T = T[(T.univ != 'hiSI') & (T.i + 1 + F.H <= n)]
    T = T[[not SPL[max(i - 1, 0):i + 1 + F.H, j].any() for i, j in zip(T.i, T.j)]].reset_index(drop=True)
    T['d'] = idx[T.i]; T['t'] = Q['cols'][T.j]
    F.say('events', len(T), 'name-days', len(set(zip(T.i, T.j))))
    with ThreadPoolExecutor(8) as ex: B = list(ex.map(lambda r: E2.fetch_5m(r[0], idx[r[1] + 1]), zip(T.t, T.i)))
    F.say('fetched', sum(b is not None and len(b) > 0 for b in B))
    X = entries(T, Q, B); R = simulate(T, X, Q); R['oos'] = R.d >= F.IS_END
    tmp = f'{OUT}_rows.csv.tmp'; R.to_csv(tmp, index=False); os.replace(tmp, f'{OUT}_rows.csv')
    G = R.groupby(K).apply(lambda g: pd.Series(dict(n_is=(~g.oos).sum(), med_is=g.r[~g.oos].median(),
                                                    n_oos=g.oos.sum(), med_oos=g.r[g.oos].median()))).reset_index()
    fit = G[G.n_is >= 30].sort_values('med_is', ascending=False)
    lab = lambda c: (f'{c.univ} {c.trig}{f" +{c.g:.0%}" if c.g else ""} {c.rule}, stop {c.stop if c.stop == "daylow" else f"-{float(c.stop):.0%}"}, '
                     f'target {f"+{c.target:.0%}" if c.target else "none"}, time {int(c.time)}')
    out = [f'events {len(T)}, entries {len(X)} ({X.rule.value_counts().to_dict()}), configs {len(G)} ({len(fit)} with IS n >= 30)',
           f'positive median: IS {(fit.med_is > 0).mean():.0%}, OOS {(fit.med_oos > 0).mean():.0%}, both {((fit.med_is > 0) & (fit.med_oos > 0)).sum()}']
    for rule, f in fit.groupby('rule'):
        out.append(f'  {rule:5s} positive median IS {(f.med_is > 0).mean():.0%} OOS {(f.med_oos > 0).mean():.0%} both {((f.med_is > 0) & (f.med_oos > 0)).sum()}')
    def block(title, c):
        g = R[np.logical_and.reduce([R[k] == c[k] for k in K])]
        out.append(f'\n== {title}: {lab(c)}')
        for nm, h in (('IS', g[~g.oos]), ('OOS', g[g.oos])): out.append('  ' + F.line(nm, F.stats(h.assign(fee=np.nan))))
    block('IS-best', fit.iloc[0])
    for rule, f in fit.groupby('rule'): block(f'IS-best {rule}', f.iloc[0])
    both = fit[(fit.med_is > 0) & (fit.med_oos > 0)]
    out.append('\n== positive median in both halves')
    for c in both.head(25).itertuples(): out.append(f'  {lab(c):70s} IS n {int(c.n_is):4d} {c.med_is:+6.1%} | OOS n {int(c.n_oos):4d} {c.med_oos:+6.1%}')
    txt = '\n'.join(out); open(f'{OUT}.txt', 'w').write(txt + '\n'); print(txt)
