"""New idea 93 (engine/reports/new_ideas_2026-12-26.md), 2026-12-26: IBIT opening premium / discount to bitcoin.
NAV proxy: ratio r = IBIT 15:55-bar close / BTC-USD 15:55-bar close on the prior session (both EODHD 5m, engine/.cache/eod5m).
At the open: premium = IBIT 09:30-bar close / (BTC 09:30-bar close * r) - 1  (known at 09:35).
Trade (long only): buy IBIT at the 09:40 price (next bar after the signal) when premium < -x, exit 10:00 / 11:00 / close. Also report the convergence part
(IBIT minus BTC over the same window) to show whether the discount closes. Cost: 2 bp round trip (IBIT spread ~1 cent on $40-60).
Halves: 2024 vs 2025+; ex top 10 days. Variants: x = 10, 20, 30 bp (3), plus premium deciles."""
import numpy as np, pandas as pd

def et(f):
    df = pd.read_parquet(f); df.index = df.index.tz_convert('America/New_York'); return df.close
I, B = et('engine/.cache/eod5m/IBIT.parquet'), et('engine/.cache/eod5m/BTC-USD.parquet')
print(f"IBIT {I.index[0]} .. {I.index[-1]}; BTC {B.index[0]} .. {B.index[-1]}")
rows = []
days = sorted(set(I.index.normalize()))
prev = None
for d in days:
    def at(s, hm):
        t = d + pd.Timedelta(hours=int(hm[:2]), minutes=int(hm[3:]))
        return s.get(t, np.nan)
    i930, ie, i10, i11, icl = at(I, '09:30'), at(I, '09:35'), at(I, '09:55'), at(I, '10:55'), at(I, '15:55')
    b930, be, b10, b11, bcl = at(B, '09:30'), at(B, '09:35'), at(B, '09:55'), at(B, '10:55'), at(B, '15:55')
    if prev is not None and all(np.isfinite([i930, b930, prev])):
        prem = i930 / (b930 * prev) - 1
        rows.append(dict(d=d.tz_localize(None), prem=prem, r10=i10 / ie - 1, r11=i11 / ie - 1, rcl=icl / ie - 1,
                         c10=(i10 / ie) / (b10 / be) - 1, c11=(i11 / ie) / (b11 / be) - 1, ccl=(icl / ie) / (bcl / be) - 1))
    prev = icl / bcl if np.isfinite(icl) and np.isfinite(bcl) else None
R = pd.DataFrame(rows).set_index('d').dropna(subset=['prem'])
R = R[R.prem.abs() < 0.05]  # bad prints
R['h'] = np.where(R.index < '2025-01-01', '2024', '2025+')
print(f"days {len(R)}; premium bp: median {R.prem.median()*1e4:+.1f} p10 {R.prem.quantile(.1)*1e4:+.1f} p90 {R.prem.quantile(.9)*1e4:+.1f}")
COST = 2e-4

def st(s, cost=0.0):
    s = (s.dropna() - cost) * 1e4
    if len(s) < 5: return f"n {len(s):4d}"
    x = s.drop(s.abs().nlargest(10).index) if len(s) > 40 else s
    return (f"n {len(s):4d} med {s.median():+6.1f} p10 {s.quantile(.1):+6.1f} p90 {s.quantile(.9):+6.1f} hit {(s > 0).mean():.0%} "
            f"mean {s.mean():+6.1f} | ex-top10 mean {x.mean():+6.1f}")

for x in (10, 20, 30):
    m = R.prem < -x / 1e4
    print(f"\n=== discount > {x} bp at 09:35 (buy IBIT 09:40; bp, net of {COST*1e4:.0f} bp for the trade, convergence gross)")
    for h in ('2024', '2025+'):
        S = R[m & (R.h == h)]; A = R[R.h == h]
        for k, lab in (('10', '-> 10:00'), ('11', '-> 11:00'), ('cl', '-> close')):
            print(f"  {h} {lab:9s} trade {st(S['r'+k], COST)}")
            print(f"  {h} {lab:9s} conv  {st(S['c'+k])}   | all days conv {st(A['c'+k])}")
print("\npremium deciles (all days), convergence to 10:00 / close, median bp, by half:")
R['dec'] = pd.qcut(R.prem, 10, labels=False)
for h in ('2024', '2025+'):
    g = R[R.h == h].groupby('dec').agg(prem=('prem', 'median'), c10=('c10', 'median'), ccl=('ccl', 'median'), n=('prem', 'size'))
    print(h); print((g[['prem', 'c10', 'ccl']] * 1e4).round(1).assign(n=g.n).to_string())
