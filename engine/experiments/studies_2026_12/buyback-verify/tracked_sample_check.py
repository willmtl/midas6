"""What can be verified from git alone (no engine/.cache): the buyback day-trade sample, per trade.
Same filter and cost as n355_365.py: size >= 5%, mcap >= $1B, open -> close vs SPY, net 10 bp.
Reproduces the size/gap splits; CI = bootstrap resampling filing days (all trades of a day together).
NOT covered: ideas 355 / 365 (need stock and sector ETF bars), main-strategy CAGR / Sharpe, placebo, 4% rule sizing.
Run from the repo root: python engine/experiments/buyback_verify/tracked_sample_check.py"""
import numpy as np, pandas as pd
E = pd.read_csv('engine/reports/buyback_authsize_rows.csv', parse_dates=['filed', 'fd'])
S = E[(E.sz >= .05) & (E.mcap >= 1e9)].dropna(subset=['oc']).reset_index(drop=True)
S['x'] = S.oc - .001
print(f"sample {len(S)} events {S.filed.min().date()}..{S.filed.max().date()}; IS<=2020 {(S.filed < '2021').sum()}, OOS 2021+ {(S.filed >= '2021').sum()}")
print(f"panel date fd before filing for all rows: {(S.fd < S.filed).all()}; age days median {(S.filed - S.fd).dt.days.median():.0f}, max {(S.filed - S.fd).dt.days.max()}")
def line(lbl, g, B=10000):
    x = g.x.values
    if len(x) < 6:
        print(f"  {lbl:34s} n {len(x)}"); return
    a = g.groupby('filed').x.agg(['sum', 'count']).values
    i = np.random.default_rng(0).integers(0, len(a), (B, len(a)))
    b = a[i, 0].sum(1) / a[i, 1].sum(1)
    lo, hi = np.percentile(b, [2.5, 97.5])
    print(f"  {lbl:34s} n {len(x):3d} days {len(a):3d} mean {100*x.mean():+.2f}% med {100*np.median(x):+.2f}% win {100*(x>0).mean():.0f}% "
          f"w/o best 5 {100*np.sort(x)[:-5].mean():+.2f}%  95% CI [{100*lo:+.2f}, {100*hi:+.2f}]")
for nm, per in (("report split: IS <=2020", S.filed < '2021'), ("report split: OOS 2021+", S.filed >= '2021'),
                ("brief split: IS 2020-2023", S.filed.between('2020-01-01', '2023-12-31')), ("brief split: OOS 2024+", S.filed >= '2024')):
    g = S[per]; print(nm)
    line("all", g); line("size >= 10%", g[g.sz >= .10]); line("size 5-10%", g[g.sz < .10])
    line("gap > 4%", g[g.gap > .04]); line("gap <= 4%", g[g.gap <= .04]); line("gap <= 0", g[g.gap <= 0]); line("gap > 0", g[g.gap > 0])
S['age'] = (S.filed - S.fd).dt.days
print("stale market cap: rows older than 200 days", int((S.age > 200).sum()), "| over 1 year", int((S.age > 365).sum()), "| over 3 years", int((S.age > 1095).sum()))
for nm, per in (("IS <=2020", S.filed < '2021'), ("OOS 2021+", S.filed >= '2021'), ("2020-2023", S.filed.between('2020-01-01', '2023-12-31')), ("2024+", S.filed >= '2024')):
    print(nm); line("panel row <= 200 days", S[per & (S.age <= 200)]); line("panel row > 200 days", S[per & (S.age > 200)])
