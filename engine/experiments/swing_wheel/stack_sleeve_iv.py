# Implied volatility as the tie-break for the 4%-day top-100 swing sleeve when more signals than free slots land on one day
# (user, 2026-12-24, from the Barchart IV screeners: "do it"). Trades = current sleeve file (swing_entry.csv, pullback10).
# IV = ATM ~30 DTE IV at the last month-end at least 3 days before entry (backend/_iv_month copied to engine/.cache/iv_month, top 200 by dollar volume).
# Scores: IV level, IV rank vs the name's own last 12 month-ends, high and low first; random same-day order as the baseline.
# shortcut: IV is up to a month stale (month-end cache only); upgrade to daily IV if a score separates.
src = open('engine/experiments/swing_wheel/stack_sleeve500.py').read()
exec(src[:src.index('V = {')])
import glob, os
iv = pd.concat(pd.read_parquet(f) for f in sorted(glob.glob('engine/.cache/iv_month/*.parquet')) if os.path.getsize(f) > 100)[['ticker', 'date', 'atm_iv']].dropna()
iv['date'] = pd.to_datetime(iv.date)
iv = iv.sort_values('date')
iv['ivr'] = iv.groupby('ticker').atm_iv.transform(lambda s: s.rolling(12, min_periods=6).apply(lambda w: (w[:-1] < w[-1]).mean(), raw=True))
iv['avail'] = iv.date + pd.Timedelta(days=3)
cur = T[T.entry == 'pullback10'].copy()
cur['k'] = range(len(cur))
cur = pd.merge_asof(cur.sort_values('d_in'), iv.rename(columns={'ticker': 't'})[['t', 'avail', 'atm_iv', 'ivr']],
                    left_on='d_in', right_on='avail', by='t', direction='backward', tolerance=pd.Timedelta(days=40))
cur = cur[cur.d_in.isin(sess)]
print(f"trades {len(cur)}, with IV {cur.atm_iv.notna().mean():.0%}, same-day groups > 1: {(cur.groupby('d_in').size() > 1).sum()}")

IS, OOS = cur.d_in < '2024', cur.d_in >= '2024'
print("\nPer trade by IV tercile within the month (n, mean %, share <= -10%, share >= +20%), IS 2020-23 | OOS 2024+")
for sc in ('atm_iv', 'ivr'):
    q = cur.groupby(cur.d_in.dt.to_period('Y'))[sc].transform(lambda s: pd.qcut(s.rank(method='first'), 3, labels=False) if s.notna().sum() >= 3 else np.nan)
    for b in (0, 1, 2):
        row = []
        for m in (IS, OOS):
            r = cur.r[m & (q == b)]
            row.append(f"{len(r):4d} {r.mean() * 100:6.2f} {(r <= -.1).mean():5.0%} {(r >= .2).mean():5.0%}")
        print(f"  {sc:6s} tercile {b} (0 = low): {' | '.join(row)}")

def taken(g, S=5):   # same slot rule as sleeve(): which trades get a slot
    busy, out = [], set()
    for _, x in g.iterrows():
        busy = [d for d in busy if d >= x.d_in]
        if len(busy) < S: busy.append(x.d_out); out.add(x.k)
    return out

def run_order(key):
    g = cur.assign(_s=key).sort_values(['d_in', '_s'], na_position='last')
    return (*sleeve(g, 5), taken(g))

rng = np.random.default_rng(0)
ORD = {'file order (current)': cur.k, 'high IV first': -cur.atm_iv, 'low IV first': cur.atm_iv,
       'high IV rank first': -cur.ivr, 'low IV rank first': cur.ivr}
ORD.update({f'random order {i}': pd.Series(rng.random(len(cur)), cur.index) for i in range(5)})
SL = {k: run_order(v) for k, v in ORD.items()}
base = SL['file order (current)'][2]
print(f"\n{'':52s} full 2020-03..        | IS 2020-23            | OOS 2024+")
for nm, src_ in (('A+3D c3 a1.0 m1 cal vix>13', G),):
    sr = src_[nm].pct_change().fillna(0).reindex(sess).fillna(0)
    print(f"{nm[5:] + ' alone':52s} {st(eq(sr))}")
    for k, (R_, N_, tk) in SL.items():
        a, b = cur.r[cur.k.isin(tk - base)], cur.r[cur.k.isin(base - tk)]
        print(f"{'  + sleeve, ' + k:52s} {st(eq((1 - .3 * N_) * sr + .3 * R_))}  trades {len(tk)}, swapped vs file {len(a)}: in {a.mean() * 100:+.1f}% / out {b.mean() * 100:+.1f}%")
