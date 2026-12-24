# Sector ETF call spread when the swing slots are full: 4% day pullback10 trades run through the live slot rule
# (5 slots, a signal is skipped while 5 trades are open; swing_sleeve.py). An event = an entry day where >= 2 signals
# come from one GICS sector and >= 1 of them is skipped. On the event, buy one sector-ETF call spread at 15:50 on the
# entry day (long strike nearest spot at the ask, short nearest spot x (1 + w) at the bid), first expiration on or after
# the 21-session time stop; sold at 15:50 on that session (long at the bid, short at the ask).
# Compared per $1 of premium with: skipping (0), the same $1 in ETF shares, the spread's entry net delta in ETF shares
# (same 15:50 marks), and (reference) the skipped stocks' own trades.
# Fetch: `timeout 3h env THREADS=1 python -m engine.experiments.swing_wheel.swing_sector_spread fetch` (serial ThetaData).
# Output: engine/reports/swing_sector_spread.txt, rows in engine/reports/swing_sector_spread_rows.csv
import os, sys, numpy as np, pandas as pd
import engine.data as D
from engine.vol import implied_vol, bs_delta
from engine.experiments.swing_wheel.swing_cc_fetch import CAL, expirations
NY = "America/New_York"
def calls(t, d, e):   # 15:50 call quotes, index strike (as swing_target_upside.py, which runs on import)
    q = D.chain_5m(t, str(d.date()), str(e.date()))
    if q is None or not len(q): return None
    return q[(q.right == "C") & (q.timestamp == pd.Timestamp(d).tz_localize(NY) + pd.Timedelta("15h50min"))].set_index("strike")
def spot(t, d):
    b = D.bars_5m(t, str(d.date()))
    return b.open.iloc[-2] if len(b) >= 2 else np.nan   # 15:50 bar open
ETF = {'Information Technology': 'XLK', 'Financials': 'XLF', 'Health Care': 'XLV', 'Industrials': 'XLI', 'Consumer Discretionary': 'XLY',
       'Consumer Staples': 'XLP', 'Energy': 'XLE', 'Materials': 'XLB', 'Utilities': 'XLU', 'Real Estate': 'XLRE', 'Communication Services': 'XLC'}
T = pd.read_csv('engine/.cache/swing_entry.csv', parse_dates=['d_in', 'd_out'])
T = T[(T.entry == 'pullback10') & T.rule.str.contains('4%') & (T.t != 'FB_old')].sort_values('d_in').drop_duplicates(['t', 'd_in'])
T['sec'] = T.t.map(pd.read_csv('engine/experiments/swing_cluster/sectors.csv', index_col=0).sector)
busy, skip = [], []
for _, x in T.iterrows():   # live slot rule from 2016 so the 2020 slot state is right
    busy = [d for d in busy if d >= x.d_in]
    skip.append(len(busy) >= 5)
    if not skip[-1]: busy.append(x.d_out)
T['skip'] = skip
U = T[(T.d_in >= '2020-03-02') & T.sec.notna()]
E = U.groupby(['d_in', 'sec']).agg(n=('t', 'size'), sk=('skip', 'sum'),
                                   r_sk=('r', lambda s: s[U.loc[s.index, 'skip']].mean())).reset_index()
E = E[(E.n >= 2) & (E.sk >= 1)].copy(); E['etf'] = E.sec.map(ETF)
def plan():
    out = []
    for _, x in E.iterrows():
        d2 = CAL[min(CAL.get_loc(x.d_in) + 21, len(CAL) - 1)]
        ex = pd.to_datetime(expirations(x.etf).expiration).drop_duplicates().sort_values()
        e = ex[ex >= d2]
        if len(e): out.append((x, e.iloc[0], d2))
    return out
if __name__ == '__main__' and sys.argv[1:] == ['fetch']:
    P = plan(); print('events', len(E), 'planned', len(P), flush=True)
    for x, e, d2 in P:
        for d in (x.d_in, d2):
            try: calls(x.etf, d, e); spot(x.etf, d)
            except Exception as err: print('skip', x.etf, d.date(), err, flush=True)
    print('done'); sys.exit()
if __name__ == '__main__':
    rows = []
    for x, e, d2 in plan():
        q0, q1, s0, s1 = calls(x.etf, x.d_in, e), calls(x.etf, d2, e), spot(x.etf, x.d_in), spot(x.etf, d2)
        if q0 is None or q1 is None or not np.isfinite(s0 * s1): print('missing', x.etf, x.d_in.date(), file=sys.stderr); continue
        q0 = q0[q0.ask > 0]; kl = q0.index[np.abs(q0.index - s0).argmin()]; T0 = (e - x.d_in).days / 365
        dl = lambda k: float(bs_delta(s0, k, T0, implied_vol((q0.bid[k] + q0.ask[k]) / 2, s0, k, T0, 'C'), 'C'))
        sret = s1 / s0 - 1   # raw 5m marks; shortcut: ETF dividends inside the 21 sessions ignored (< 0.5%)
        for w in (.05, .10):
            qs = q0[(q0.index > kl) & (q0.bid > 0)]
            if not len(qs): continue
            ks = qs.index[np.abs(qs.index - s0 * (1 + w)).argmin()]
            debit, nd = q0.ask[kl] - q0.bid[ks], dl(kl) - dl(ks)
            if not debit > 0 or kl not in q1.index or ks not in q1.index: continue
            rows.append(dict(d_in=x.d_in, sec=x.sec, etf=x.etf, n=x.n, sk=x.sk, w=w, debit=debit / s0, nd=nd, sret=sret,
                             opt=(q1.bid[kl] - q1.ask[ks]) / debit - 1, etf_b=sret, etf_d=nd * s0 * sret / debit, stk=x.r_sk))
    R = pd.DataFrame(rows); R['oos'] = R.d_in >= '2024-01-01'
    R.to_csv('engine/reports/swing_sector_spread_rows.csv.tmp', index=False)
    os.replace('engine/reports/swing_sector_spread_rows.csv.tmp', 'engine/reports/swing_sector_spread_rows.csv')
    out = [f'trades 2020-03+ {len(U)}, skipped by the 5-slot rule {U.skip.sum()}; events (>= 2 same-sector signals, >= 1 skipped) {len(E)} '
           f'on {E.d_in.nunique()} entry days; priced {R.d_in.nunique() if len(R) else 0} days',
           'Return per $1 of premium. opt = ETF call spread; etf_b = $1 in ETF shares; etf_d = entry net delta in ETF shares per $1 debit; '
           'stk = mean of the skipped stocks\' own trades (+20% / 21d, reference); skip = 0']
    for w, g in R.groupby('w'):
        out.append(f'\n== spread ATM/+{w:.0%}  n {len(g)} events on {g.d_in.nunique()} days, debit avg {g.debit.mean() * 100:.2f}% of spot, net delta {g.nd.mean():.2f}')
        for c in ('opt', 'etf_b', 'etf_d', 'stk'):
            v = g[c]; top = v.nlargest(max(1, len(v) // 10))
            out.append(f'  {c:6s} sum {v.sum():+7.2f} | IS {v[~g.oos].sum():+7.2f} (n{(~g.oos).sum()}) OOS {v[g.oos].sum():+7.2f} (n{g.oos.sum()}) | '
                       f'median {v.median():+.3f} win {(v > 0).mean():.0%} | top10% {top.sum():+.2f} ex-top10% {v.sum() - top.sum():+.2f} | worst {v.min():+.2f}')
        ex = g.opt - g.etf_d
        out.append(f'  opt - etf_d sum {ex.sum():+.2f} IS {ex[~g.oos].sum():+.2f} OOS {ex[g.oos].sum():+.2f} median {ex.median():+.3f}')
        by = g.groupby(g.d_in.dt.year).opt.agg(['size', 'sum', 'median'])
        out.append('  opt by year: ' + ', '.join(f'{y} n{int(r["size"])} {r["sum"]:+.2f}' for y, r in by.iterrows()))
    print('\n'.join(out))
    open('engine/reports/swing_sector_spread.txt', 'w').write('\n'.join(out) + '\n')
