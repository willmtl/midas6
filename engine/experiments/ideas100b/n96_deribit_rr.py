"""12-25 #96 Deribit 25-delta risk reversal extremes -> IBIT bull call vs bear put debit spread (2026-12-26).
Risk reversal (RR) of day D = amount-weighted IV of 20-40 day calls with delta 0.15-0.35 minus the same for puts with delta
-0.35..-0.15 (Black-Scholes delta from each print's IV and index price), Deribit 08-09 UTC trades only (2024-11-21 on), so
everything is out of sample: trailing 60-day rank terciles, halves H1 to 2025-11 / H2 2025-12+. RR of D is known before the
US close of D. BTC forward returns from the UTC close of D (btc_fwd). Spreads: every Friday, IBIT 15:50 quotes, expiry nearest
30 days (21-45), bull call = buy 0.50-delta call at the ask / sell 0.25-delta call at the bid; bear put = buy 0.50-delta put /
sell 0.25-delta put; held to expiry at intrinsic on the expiry close; return on debit. Rule: per RR tercile take the spread with
the better H1 median, test on H2.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/ideas100b/n96_deribit_rr.py"""
exec(open('engine/experiments/ideas100b/mixh.py').read())
exec(open('engine/experiments/ideas100b/xh.py').read())
sys.path.insert(0, 'engine/experiments/ideas100b')
import _lib as Lb
H2 = pd.Timestamp('2025-12-01')
d = pd.concat(pd.read_parquet(f) for f in sorted(_g.glob('engine/.cache/deribit/options_trades/btc_opt_trades_0800_*.parquet'))).drop_duplicates('trade_id')
p = d.instrument_name.str.split('-', expand=True)
d['exp'] = pd.to_datetime(p[1], format='%d%b%y') + pd.Timedelta(hours=8); d['K'] = p[2].astype(float); d['rt'] = p[3]
d['t'] = d.time.dt.tz_localize(None); d['day'] = d.t.dt.normalize(); d['dte'] = (d.exp - d.t).dt.total_seconds() / 86400
d = d[d.dte.between(20, 40) & (d.iv > 1)]
cp = np.where(d.rt == 'C', 1, -1)
d['delta'] = Lb.bs(d.index_price.values, d.K.values, d.dte.values / 365, d.iv.values / 100, 0., cp)[1]
def wiv(q): return (q.iv * q.amount).groupby(q.day).sum() / q.amount.groupby(q.day).sum()
c25 = wiv(d[(d.rt == 'C') & d.delta.between(.15, .35)]); p25 = wiv(d[(d.rt == 'P') & d.delta.between(-.35, -.15)])
rr = (c25 - p25).dropna()
print(f"RR days {len(rr)} ({rr.index.min():%Y-%m-%d}..{rr.index.max():%Y-%m-%d}); median {rr.median():+.2f} vol pts, p10 {rr.quantile(.1):+.2f}, p90 {rr.quantile(.9):+.2f}")
rk = rr.rolling(60, min_periods=30).rank(pct=True).dropna()
T = pd.Series(np.where(rk <= 1 / 3, 1, np.where(rk <= 2 / 3, 2, 3)), rk.index)
for h in (5, 20):
    y = btc_fwd(h).reindex(T.index); z = pd.DataFrame({'t': T, 'y': y}).dropna()
    print(f"  BTC next {h}d by RR tercile (T1 = puts richest, T3 = calls richest), bp")
    for hn, m in (('H1', z.index < H2), ('H2', z.index >= H2)):
        print(f"    {hn} " + " | ".join(f"T{k} n {len(g):3d} med {g.y.median()*1e4:7.1f} mean {g.y.mean()*1e4:7.1f} hit {(g.y > 0).mean():.0%}" for k, g in z[m].groupby('t')))
_ld = Lb.load; Lb.load = lambda tk, src, years=range(2020, 2027): _ld(tk, src, years).astype({'strike': float, 'bid': float, 'ask': float})
Lb._CL['IBIT'] = (Lb.close('IBIT')[0].astype(float), Lb.close('IBIT')[1])
ch = Lb.chain('IBIT', dmax=50, lo=.6, hi=1.4, wd=[4]); Q = Lb.byday(ch)
rows = []
for dd, g in Q.items():
    if dd not in T.index: continue
    ex = Lb.nearest_exp(g, dd, 30, 21, 45)
    if ex is None: continue
    S1 = Lb.settle('IBIT', dd, ex)
    if not np.isfinite(S1): continue
    r = {'d': dd, 't': T[dd]}
    for nm, rt in (('bull call', 'C'), ('bear put', 'P')):
        a, b = Lb.by_delta(g, ex, rt, .50), Lb.by_delta(g, ex, rt, .25)
        if a is None or b is None or a.name == b.name: continue
        Ka, Kb = a.name[0] if isinstance(a.name, tuple) else a.name, b.name[0] if isinstance(b.name, tuple) else b.name
        deb = a.ask - b.bid
        if deb <= 0: continue
        pay = max(S1 - Ka, 0) - max(S1 - Kb, 0) if rt == 'C' else max(Ka - S1, 0) - max(Kb - S1, 0)
        r[nm] = pay / deb - 1
    rows.append(r)
R = pd.DataFrame(rows).set_index('d').sort_index()
print(f"\nIBIT Fridays with an RR tercile and both spreads: {R[['bull call', 'bear put']].dropna().shape[0]} ({R.index.min():%Y-%m-%d}..{R.index.max():%Y-%m-%d})")
def st(x):
    x = x.dropna().sort_values()
    return f"n {len(x):3d} med {x.median()*100:+7.1f}% mean {x.mean()*100:+7.1f}% hit {(x > 0).mean():.0%} ex best 3 mean {x.iloc[:-3].mean()*100:+7.1f}%" if len(x) > 3 else f"n {len(x)}"
pick = {}
for k in (1, 2, 3):
    for nm in ('bull call', 'bear put'):
        for hn, m in (('H1', R.index < H2), ('H2', R.index >= H2)):
            print(f"  T{k} {nm:9s} {hn}: {st(R.loc[m & (R.t == k), nm])}")
    h1 = R[(R.index < H2) & (R.t == k)]
    pick[k] = 'bull call' if h1['bull call'].median() >= h1['bear put'].median() else 'bear put'
print('  H1 pick per tercile: ' + ', '.join(f"T{k} {v}" for k, v in pick.items()))
R['rule'] = [r[pick[int(r.t)]] for _, r in R.iterrows()]
for hn, m in (('H1 (in-sample pick)', R.index < H2), ('H2 (test)', R.index >= H2)):
    print(f"  rule {hn}: {st(R.loc[m, 'rule'])} | always bull call {st(R.loc[m, 'bull call'])} | always bear put {st(R.loc[m, 'bear put'])}")
