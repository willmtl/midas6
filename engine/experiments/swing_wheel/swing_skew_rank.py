# Idea: rank competing 4% day entries by put skew. For every pullback10 4% day trade, the signal session's 15:50 NBBO
# chain (expiration nearest 30 calendar days, 14-60) gives ATM IV and 25-delta put IV; skew = IV25p - IVatm, rel = skew / IVatm.
# Part 1: skew quintile vs trade return over all trades (IS 2020-23 / OOS 2024+, tails). Part 2: the sleeve's S-slot rule
# (first come, skip when full) replayed with same-day ties broken by low skew first / high skew first / file order / random.
# Fetch: `timeout 3h env THREADS=1 python -m engine.experiments.swing_wheel.swing_skew_rank fetch` (serial ThetaData).
# Output: engine/reports/swing_skew_rank.txt, rows engine/reports/swing_skew_rank_rows.csv
import os, sys, numpy as np, pandas as pd
import engine.data as D
from engine.vol import implied_vol, bs_delta
from engine.experiments.swing_wheel.swing_cc_fetch import CAL, expirations
NY = 'America/New_York'
T = pd.read_csv('engine/.cache/swing_entry.csv', parse_dates=['d_in', 'd_out'])
T = T[(T.entry == 'pullback10') & T.rule.str.contains('4%') & (T.t != 'FB_old') & (T.d_in > CAL[0])].sort_values('d_in')
T['sig'] = [CAL[CAL.get_loc(d) - 1] for d in T.d_in]
def exp_for(t, d):
    ex = pd.DatetimeIndex(pd.to_datetime(expirations(t).expiration).drop_duplicates())
    ex = ex[(ex >= d + pd.Timedelta(days=14)) & (ex <= d + pd.Timedelta(days=60))]
    return None if not len(ex) else ex[np.abs((ex - d).days.values - 30).argmin()]
def skew(t, d):
    e = exp_for(t, d)
    if e is None: return None
    q = D.chain_5m(t, str(d.date()), str(e.date()))
    b = D.bars_5m(t, str(d.date()))
    if q is None or not len(q) or len(b) < 2: return None
    s = b.open.iloc[-2]                                   # 15:50 bar open
    q = q[(q.timestamp == pd.Timestamp(d).tz_localize(NY) + pd.Timedelta('15h50min')) & (q.bid > 0) & (q.ask > q.bid)].copy()
    T_ = (e - d).days / 365; q['mid'] = (q.bid + q.ask) / 2
    q['iv'] = implied_vol(q.mid.values, s, q.strike.values, T_, q.right.values)
    q = q.dropna(subset=['iv'])
    c, p = q[q.right == 'C'], q[(q.right == 'P') & (q.strike <= s)]
    if not len(c) or len(p) < 2: return None
    ka = c.strike.values[np.abs(c.strike.values - s).argmin()]
    atm = np.nanmean([c[c.strike == ka].iv.mean(), q[(q.right == 'P') & (q.strike == ka)].iv.mean()])
    p = p.assign(dl=bs_delta(s, p.strike.values, T_, p.iv.values, 'P')).sort_values('dl')
    if not (p.dl.min() <= -.25 <= p.dl.max()): return None
    iv25 = np.interp(-.25, p.dl.values, p.iv.values)
    return dict(atm=atm, iv25=iv25, dte=(e - d).days)
if __name__ == '__main__' and sys.argv[1:] == ['fetch']:
    for n, x in enumerate(T.itertuples()):
        try: skew(x.t, x.sig)
        except Exception as err: print('skip', x.t, x.sig.date(), err, flush=True)
        if n % 20 == 0: print(n, x.t, x.sig.date(), flush=True)
    print('done'); sys.exit()
rows = []
for i, x in T.iterrows():
    try: k = skew(x.t, x.sig)
    except Exception as err: print('skip', x.t, x.sig.date(), err, file=sys.stderr); k = None
    if k: rows.append(dict(i=i, t=x.t, sig=x.sig, d_in=x.d_in, d_out=x.d_out, r=x.r, path=x.path, **k))
R = pd.DataFrame(rows); R['skew'] = R.iv25 - R.atm; R['rel'] = R['skew'] / R.atm; R['oos'] = R.d_in >= '2024-01-01'
R.drop(columns='path').to_csv('engine/reports/swing_skew_rank_rows.csv.tmp', index=False)
os.replace('engine/reports/swing_skew_rank_rows.csv.tmp', 'engine/reports/swing_skew_rank_rows.csv')
out = [f'pullback10 4% day trades {len(T)} ({T.d_in.min().date()}..), with a skew reading {len(R)} (IS {(~R.oos).sum()}, OOS {R.oos.sum()})',
       f'skew (IV25p - ATM) median {R['skew'].median():.3f}, rel median {R.rel.median():.2f}; trade r median {R.r.median():+.3f}']
for col in ('skew', 'rel'):
    out.append(f'\n== {col} quintile (pooled; q5 = most expensive puts) vs trade return')
    R['q'] = pd.qcut(R[col].rank(method='first'), 5, labels=False) + 1
    for q, g in R.groupby('q'):
        top = g.r.nlargest(max(1, len(g) // 10)).sum()
        out.append(f'  q{q} n {len(g):3d} {col} {g[col].median():+.3f} | median {g.r.median():+.3f} mean {g.r.mean():+.3f} win {(g.r > 0).mean():.0%} '
                   f'| IS mean {g[~g.oos].r.mean():+.3f} (n{(~g.oos).sum()}) OOS {g[g.oos].r.mean():+.3f} (n{g.oos.sum()}) | ex-top10% mean {(g.r.sum() - top) / max(1, len(g) - len(g) // 10):+.3f} worst {g.r.min():+.3f}')
    for o, g in R.groupby('oos'):
        out.append(f'  spearman {col} vs r {"OOS" if o else "IS "}: {g[col].rank().corr(g.r.rank()):+.3f} (n{len(g)})')
# slot replay: only ties on the same entry day can be ranked
def replay(g, S, key):
    busy, took = [], []
    for d, day in g.groupby('d_in', sort=True):
        busy = [x for x in busy if x >= d]
        for _, x in key(day).iterrows():
            if len(busy) >= S: break
            busy.append(x.d_out); took.append(x)
    return pd.DataFrame(took)
cnt = R.groupby('d_in').size()
out.append(f'\n== slot replay (same-day ties ranked; first come across days). Days with 2+ signals: {(cnt > 1).sum()}, signals on them {cnt[cnt > 1].sum()}')
rng = np.random.default_rng(0)
for S in (3, 5, 10):
    base = replay(R, S, lambda d: d)
    res = {'file order': base, 'low skew first': replay(R, S, lambda d: d.sort_values('rel')), 'high skew first': replay(R, S, lambda d: d.sort_values('rel', ascending=False))}
    rand = [replay(R, S, lambda d: d.sample(frac=1, random_state=int(rng.integers(1e9)))).r.sum() / S for _ in range(200)]
    out.append(f' S={S}: random tie-break sum {np.mean(rand) * 100:+.1f} pt (p5 {np.percentile(rand, 5) * 100:+.1f}, p95 {np.percentile(rand, 95) * 100:+.1f})')
    for k, g in res.items():
        out.append(f'  {k:16s} n {len(g):3d} sum {g.r.sum() / S * 100:+6.1f} pt of sleeve | IS {g[~g.oos].r.sum() / S * 100:+6.1f} OOS {g[g.oos].r.sum() / S * 100:+6.1f} '
                   f'| median {g.r.median():+.3f} worst {g.r.min():+.3f}')
# raw skew level moves with the regime (2020 crash); rank within a day and against the name's own history instead
g = R.groupby('d_in').filter(lambda x: len(x) > 1).copy()
for c in ('rel', 'r'): g[c + '_d'] = g[c] - g.groupby('d_in')[c].transform('mean')
out.append(f'\n== within-day (days with 2+ signals): rank corr rel vs r demeaned by day: all {g.rel_d.rank().corr(g.r_d.rank()):+.3f} (n{len(g)}, {g.d_in.nunique()} days)'
           + ''.join(f', {"OOS" if o else "IS"} {x.rel_d.rank().corr(x.r_d.rank()):+.3f} (n{len(x)})' for o, x in g.groupby('oos')))
R['own'] = R['rel'] - R.groupby('t')['rel'].transform(lambda s: s.expanding().median().shift())
x = R.dropna(subset=['own'])
out.append(f'== vs own history (rel minus the name\'s prior median): rank corr {x.own.rank().corr(x.r.rank()):+.3f} (n{len(x)})')
for h, y in x.groupby(x.own > 0):
    out.append(f'  {"above" if h else "below"} own median: n {len(y)} median {y.r.median():+.3f} mean {y.r.mean():+.3f} win {(y.r > 0).mean():.0%} worst {y.r.min():+.3f} | IS {y[~y.oos].r.median():+.3f} OOS {y[y.oos].r.median():+.3f}')
out.append('== by year: ' + ', '.join(f'{yr} n{len(y)} rel {y.rel.median():.2f} r {y.r.median():+.3f}' for yr, y in R.groupby(R.d_in.dt.year)))
print('\n'.join(out)); open('engine/reports/swing_skew_rank.txt', 'w').write('\n'.join(out) + '\n')
