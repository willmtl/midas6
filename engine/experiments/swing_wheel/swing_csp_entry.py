# Enter the 4% day swing with a cash-secured put. Every 4% day signal (k0 rows of swing_entry.csv, 2020-03+), signal session s:
#   shares  buy at the open of s+1, +20% target / 21-session time stop (the swing rule; backend/exits.py bracket semantics)
#   limit   buy limit at 0.97 x the signal close for 10 sessions (fill at min(open, limit)), then the same bracket from the fill
#   pb10    the live pullback10 trade (first close 3% below the signal close, next open), r from swing_entry.csv; 0 if none
#   csp     sell at the bid at 15:50 on s the put nearest m x spot (m = 0.97, 1.00), first expiration >= 10 sessions out;
#           held to expiration (no early assignment): close < K -> assigned at K, then the same bracket from K (target 1.2 K)
# Return per $ of cash budget (strike for the put, entry price for shares); cash yield ignored in all arms; $0.65/contract.
# Fetch: `timeout 3h env THREADS=1 python -m engine.experiments.swing_wheel.swing_csp_entry fetch` (serial ThetaData).
# Output: engine/reports/swing_csp_entry.txt, rows engine/reports/swing_csp_entry_rows.csv
import os, sys, numpy as np, pandas as pd
import engine.data as D
from engine.experiments.swing_wheel.swing_cc_fetch import expirations
NY, TP, H = 'America/New_York', .20, 21
T = pd.read_csv('engine/.cache/swing_entry.csv', parse_dates=['d_in', 'd_out'])
T = T[T.rule.str.contains('4%') & (T.d_in >= '2020-03-02') & (T.t != 'FB_old')]
K0, PB = T[T.entry == 'k0'], T[T.entry == 'pullback10'].set_index(['t', 'rule', 'dd'])
def brk(o, h, c, e, j):   # entry price e, first held session j (its high counts), exit at target or close of session j+H-1
    hh = h[j:j + H]; up = np.flatnonzero(hh >= e * (1 + TP))
    if up.size: return max(TP, o[j + up[0]] / e - 1), j + up[0]
    k = min(j + H - 1, len(c) - 1); return c[k] / e - 1, k
def sig(x):
    b = D.bars(x.t); s = b.index.get_loc(b.index[b.index < x.d_in][-1]); return b, s
def put_chain(t, d, e):
    q = D.chain_5m(t, str(d.date()), str(e.date()))
    if q is None or not len(q): return None
    return q[(q.right == 'P') & (q.timestamp == pd.Timestamp(d).tz_localize(NY) + pd.Timedelta('15h50min'))].set_index('strike')
def expiry(t, b, s):
    ex = pd.to_datetime(expirations(t).expiration).drop_duplicates().sort_values()
    e = ex[ex >= b.index[min(s + 10, len(b) - 1)]]
    return e.iloc[0] if len(e) else None
def spot(t, d):
    m = D.bars_5m(t, str(d.date())); return m.open.iloc[-2] if len(m) >= 2 else np.nan   # 15:50 bar open
if __name__ == '__main__' and sys.argv[1:] == ['fetch']:
    for n, x in enumerate(K0.itertuples()):
        try:
            b, s = sig(x); e = expiry(x.t, b, s)
            if e is not None: put_chain(x.t, b.index[s], e); spot(x.t, b.index[s])
        except Exception as err: print('skip', x.t, x.d_in.date(), err, flush=True)
        if n % 20 == 0: print(n, x.t, x.d_in.date(), flush=True)
    print('done'); sys.exit()
rows = []
for x in K0.itertuples():
    try:
        b, s = sig(x); d = b.index[s]
        o, h, l, c = (b[f'adj_{k}'].values if k != 'close' else b.adj_close.values for k in ('open', 'high', 'low', 'close'))
        if s + 10 + 2 * H >= len(c): continue
        r0, _ = brk(o, h, c, o[s + 1], s + 1)
        L = .97 * c[s]; f = next((j for j in range(s + 1, s + 11) if l[j] <= L), None)
        if f is not None:   # fill at min(open, limit) on day f; target checks and the time stop count from f+1
            rl = brk(o, h, c, min(o[f], L), f + 1)[0]
        key = (x.t, x.rule, x.dd); rp = PB.loc[key].r if key in PB.index else None
        rp = float(rp.iloc[0]) if isinstance(rp, pd.Series) else rp
        row = dict(t=x.t, d=d, r_k0=x.r, shares=r0, limit=rl if f is not None else 0.0, lim_fill=f is not None,
                   pb10=rp if rp is not None else 0.0, pb_fill=rp is not None)
        e = expiry(x.t, b, s); q = put_chain(x.t, d, e) if e is not None else None; sp = spot(x.t, d)
        if q is not None and len(q) and np.isfinite(sp):
            raw = b.close.values; adj = b.adj_close.values / raw   # adj factor per session (splits/dividends)
            xi = b.index.get_loc(b.index[b.index <= e][-1]); row['dte'] = (e - d).days
            for m in (.97, 1.00):
                qq = q[q.bid > 0]
                if not len(qq): continue
                k = qq.index[np.abs(qq.index - sp * m).argmin()]; prem = (qq.bid[k] - .0065) / k
                if raw[xi] < k:   # assigned at K at the expiration close; bracket from K (adj units) starting next session
                    ka = k * adj[xi]; rs, _ = brk(o, h, c, ka, xi + 1)
                    row[f"csp{m:.2f}"] = prem + rs
                else: rs = None; row[f'csp{m:.2f}'] = prem
                row[f'asg{m:.2f}'] = rs is not None; row[f'prem{m:.2f}'] = prem; row[f'stk{m:.2f}'] = rs
                row[f'k{m:.2f}'] = k / sp - 1
        rows.append(row)
    except Exception as err: print('skip', x.t, x.d_in.date(), err, file=sys.stderr, flush=True)
R = pd.DataFrame(rows); R['oos'] = R.d >= '2024-01-01'
R.to_csv('engine/reports/swing_csp_entry_rows.csv.tmp', index=False)
os.replace('engine/reports/swing_csp_entry_rows.csv.tmp', 'engine/reports/swing_csp_entry_rows.csv')
P = R.dropna(subset=['csp0.97']).copy()
out = [f'4% day signals {len(R)} (2020-03+), with a put quote {len(P)}; check: my shares bracket vs swing_entry r corr {R.shares.corr(R.r_k0):.3f}',
       'return per $ of cash budget, summed over signals (pt); no position = 0; cash yield ignored in every arm']
def line(n, v, g):
    v = v * 100; top = v.nlargest(max(1, len(v) // 20)).sum()
    return (f'{n:9s} sum {v.sum():+7.1f} | IS {v[~g.oos].sum():+7.1f} OOS {v[g.oos].sum():+7.1f} | median {v.median():+5.2f} '
            f'win {(v > 0).mean():4.0%} | top5% {top:+6.1f} ex-top5% {v.sum() - top:+7.1f} | worst {v.min():+6.1f} best {v.max():+6.1f}')
out.append('\n== signals with a put quote (same set for every arm)')
for n in ('shares', 'limit', 'pb10', 'csp0.97', 'csp1.00'): out.append(line(n, P[n], P))
big = P.shares >= .15
out.append(f'\nbig rallies (shares arm >= +15%): {big.sum()}; missed (no position): limit {(big & ~P.lim_fill).sum()}, '
           f'pb10 {(big & ~P.pb_fill).sum()}, csp0.97 {(big & ~P["asg0.97"].astype(bool)).sum()}, csp1.00 {(big & ~P["asg1.00"].astype(bool)).sum()}')
for m in ('0.97', '1.00'):
    a = P[P[f'asg{m}'].astype(bool)]; u = P[~P[f'asg{m}'].astype(bool)]
    out.append(f'csp{m}: strike {P[f"k{m}"].median():+.1%} of spot, dte median {P.dte.median():.0f}d, premium median {P[f"prem{m}"].median():.2%}; '
               f'assigned {len(a)} ({len(a) / len(P):.0%}): stock leg median {a[f"stk{m}"].median():+.1%}, sum {a[f"stk{m}"].sum() * 100:+.1f}, '
               f'<= -10% {(a[f"stk{m}"] <= -.10).sum()}, worst {a[f"stk{m}"].min():+.1%} | unassigned {len(u)}: premium sum {u[f"prem{m}"].sum() * 100:+.1f}, '
               f'shares arm on those {u.shares.sum() * 100:+.1f}')
    for o_ in (False, True):
        g = P[P.oos == o_]; ex = (g[f'csp{m}'] - g.shares) * 100
        out.append(f'   {"OOS" if o_ else "IS "} csp{m} - shares sum {ex.sum():+.1f} median {ex.median():+.2f} | csp{m} - limit {(g[f"csp{m}"] - g.limit).sum() * 100:+.1f}')
print('\n'.join(out)); open('engine/reports/swing_csp_entry.txt', 'w').write('\n'.join(out) + '\n')
