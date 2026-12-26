"""New idea 92 (engine/reports/new_ideas_2026-12-26.md), 2026-12-26: top-20 intraday breadth divergence.
At 15:00 ET: share of the point-in-time top-20 Nasdaq megacaps (engine/.cache/top100_pit.json, restricted to names with
EODHD 5m bars, engine/.cache/eod5m) trading above the prior close, vs QQQ's own move since the prior close.
Narrow rally (QQQ up, breadth low) -> late weakness?  Hidden strength (QQQ down, breadth high) -> late bounce?
Outcome: QQQ 15:30 -> close (trade after a 30 min decision lag) and 15:00 -> close. Only data known at 15:00 is used.
Halves: IS 2020-10..2023 vs OOS 2024+; ex top 10 days by absolute outcome. Variants: thresholds 50% and 35/65% (2)."""
import glob, json, os
import numpy as np, pandas as pd

def kpts(df):
    """per ET day: close of 14:55 bar (15:00), 15:25 bar (15:30), 15:55 bar (close)."""
    df = df.copy(); df.index = df.index.tz_convert('America/New_York')
    df = df[(df.index.time >= pd.Timestamp('09:30').time()) & (df.index.time < pd.Timestamp('16:00').time())]
    d = df.index.normalize().tz_localize(None); t = df.index.strftime('%H:%M')
    out = pd.DataFrame({'d': d, 't': t, 'c': df.close.values})
    p = out[out.t.isin(['14:55', '15:25'])].pivot_table(index='d', columns='t', values='c', aggfunc='last')
    cl = out.groupby('d').c.last()
    last_t = out.groupby('d').t.last()
    p['close'] = cl.where(last_t == '15:55')  # drop half days / truncated days
    return p.rename(columns={'14:55': 'c15', '15:25': 'c1530'})

CP = 'engine/.cache/studies/ideas100b_qqq_kpts.parquet'
if os.path.exists(CP): Q = pd.read_parquet(CP)
else:
    Q = kpts(pd.concat(pd.read_parquet(f) for f in sorted(glob.glob('engine/.cache/bars5m/QQQ/20*.parquet'))))
    Q.to_parquet(CP)
Q['pc'] = Q.close.shift(1)
Q = Q.dropna()
names = sorted(os.path.basename(f)[:-8] for f in glob.glob('engine/.cache/eod5m/*.parquet'))
names = [n for n in names if n not in ('IBIT', 'BTC-USD')]
K = {}
for n in names:
    k = kpts(pd.read_parquet(f'engine/.cache/eod5m/{n}.parquet')); k['pc'] = k.close.shift(1); K[n] = k
print(f"5m names: {len(names)}")
PIT = json.load(open('engine/.cache/top100_pit.json')); pk = sorted(PIT)
rows = []
for d in Q.index:
    if d < pd.Timestamp('2020-10-13'): continue
    ds = d.strftime('%Y-%m-%d'); j = np.searchsorted(pk, ds, side='right') - 1
    if j < 0: continue
    top = [t for t in PIT[pk[j]] if t in K][:20]
    ups = [K[t].at[d, 'c15'] > K[t].at[d, 'pc'] for t in top if d in K[t].index and np.isfinite(K[t].at[d, 'pc'])]
    if len(ups) < 15: continue
    q = Q.loc[d]
    rows.append(dict(d=d, n=len(ups), br=np.mean(ups), q15=q.c15 / q.pc - 1,
                     y1530=q.close / q.c1530 - 1, y15=q.close / q.c15 - 1))
R = pd.DataFrame(rows).set_index('d')
R['h'] = np.where(R.index < '2024-01-01', 'IS 2020-23', 'OOS 2024+')
print(f"days {len(R)} ({R.index[0].date()} .. {R.index[-1].date()}), names per day median {R.n.median():.0f}")
print(f"corr(breadth, QQQ to 15:00) {R.br.corr(R.q15):+.2f}")

def st(s):
    s = s.dropna() * 1e4
    if len(s) < 5: return f"n {len(s):4d}"
    x = s.drop(s.abs().nlargest(10).index) if len(s) > 40 else s
    return (f"n {len(s):4d} med {s.median():+6.1f} p10 {s.quantile(.1):+6.1f} p90 {s.quantile(.9):+6.1f} "
            f"hit {(s > 0).mean():.0%} mean {s.mean():+6.1f} | ex-top10 mean {x.mean():+6.1f} med {x.median():+6.1f}")

for lo, hi in ((0.5, 0.5), (0.35, 0.65)):
    print(f"\n=== thresholds: narrow rally = QQQ up & breadth < {lo:.0%}; hidden strength = QQQ down & breadth > {hi:.0%} (bp)")
    cells = {'narrow rally': (R.q15 > 0) & (R.br < lo), 'broad rally': (R.q15 > 0) & (R.br >= lo),
             'hidden strength': (R.q15 < 0) & (R.br > hi), 'broad selloff': (R.q15 < 0) & (R.br <= hi), 'all days': R.q15.notna()}
    for y in ('y1530', 'y15'):
        print(f" outcome {'15:30->close' if y == 'y1530' else '15:00->close'}")
        for c, m in cells.items():
            for h in ('IS 2020-23', 'OOS 2024+'):
                print(f"  {c:16s} {h}: " + st(R.loc[m & (R.h == h), y]))
