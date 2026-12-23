# List 11 #4: Treasury buybacks. Does unusually strong take-up (offers / max redeemed: offer-to-cover) of an off-the-run
# nominal coupon buyback lead a lasting IEF/TLT move? Ops: FiscalData buybacks_operations (restarted 2024-04; curl'd to
# engine/.cache/treasury/buybacks_operations.json). Long buckets (10Y+) -> TLT, 5Y..10Y -> IEF; shorter/TIPS skipped.
# Strong = cover ratio in the top third of earlier ops of the same bucket (past only, >= 4 earlier; first ops skipped).
# Results come out minutes after the op (13:00-14:30 ET): enter at the op-day close (adjusted), hold 1 / 5 / 10 sessions.
# Control: ordinary buyback days (same buckets, not strong) and every session (unconditional drift).
# No IS window: buybacks ran 2000-02 then restarted 2024-04, so every event is OOS; options only if the share effect holds.
# Output: engine/reports/treasury_buyback.txt
import json, numpy as np, pandas as pd
import engine.data as D
O = pd.DataFrame(json.load(open('engine/.cache/treasury/buybacks_operations.json'))['data'])
O = O[O.security_type == 'Nominal Coupons'].copy()
for c in ('total_par_amt_offered', 'max_par_amt_redeemed', 'total_par_amt_accepted'): O[c] = pd.to_numeric(O[c], errors='coerce')
O['d'] = pd.to_datetime(O.operation_date); O['cover'] = O.total_par_amt_offered / O.max_par_amt_redeemed
etf = {'10Y to 20Y': 'TLT', '20Y to 30Y': 'TLT', '10Y to 30Y': 'TLT', '7Y to 10Y': 'IEF', '5Y to 7Y': 'IEF'}
O['tk'] = O.maturity_bucket.map(etf); O = O.dropna(subset=['tk', 'cover']).sort_values('d')
O['strong'] = O.groupby('maturity_bucket').cover.transform(
    lambda s: pd.Series([np.nan if i < 4 else float(s.iloc[i] >= s.iloc[:i].quantile(2 / 3)) for i in range(len(s))], index=s.index))
O = O.dropna(subset=['strong'])
H = (1, 5, 10)
px = {t: D.bars(t)['adj_close'] for t in ('TLT', 'IEF')}
for t in px: px[t].index = pd.to_datetime(px[t].index).tz_localize(None).normalize()
for h in H:
    O[f'r{h}'] = [px[t].shift(-h).get(d, np.nan) / px[t].get(d, np.nan) - 1 for t, d in zip(O.tk, O.d)]
out = [f"nominal coupon buyback ops with a TLT/IEF bucket and >= 4 earlier same-bucket ops: {len(O)} ({O.d.min():%Y-%m-%d}..{O.d.max():%Y-%m-%d}), "
       f"strong {int(O.strong.sum())}; cover ratio median {O.cover.median():.2f} (strong {O.cover[O.strong == 1].median():.2f})"]
for t, g in O.groupby('tk'):
    base = {h: (px[t].shift(-h) / px[t] - 1)['2024-04':].dropna() for h in H}
    for h in H:
        s, o = g[g.strong == 1][f'r{h}'].dropna() * 100, g[g.strong == 0][f'r{h}'].dropna() * 100
        if not len(s): continue
        ex = s.drop(s.abs().nlargest(max(1, len(s) // 10)).index)
        out.append(f"  {t} +{h:2d}d strong n {len(s):2d} median {s.median():+.2f}% up {(s > 0).mean():.0%} sum {s.sum():+.2f} (ex-top10% |r| {ex.sum():+.2f}) | "
                   f"ordinary n {len(o):2d} median {o.median():+.2f}% up {(o > 0).mean():.0%} | all sessions median {base[h].median() * 100:+.2f}% up {(base[h] > 0).mean():.0%} "
                   f"| strong-ordinary median {s.median() - o.median():+.2f}; by year strong sum {s.groupby(g.loc[s.index, 'd'].dt.year).sum().round(2).to_dict()}")
# cover ratio vs next-5d return (rank correlation), each ETF
for t, g in O.groupby('tk'):
    out.append(f"  {t} rank corr(cover, r5) {g.cover.rank().corr(g.r5.rank()):+.2f} n {g.r5.notna().sum()}")
print('\n'.join(out)); open('engine/reports/treasury_buyback.txt', 'w').write('\n'.join(out) + '\n')
O.drop(columns=[c for c in O.columns if c.endswith(('_pdf', '_xml'))]).to_csv('engine/reports/treasury_buyback_rows.csv', index=False)
