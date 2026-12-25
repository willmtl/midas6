"""Buyback authorization lead (size >= 5%) by market cap bucket, from buyback_authsize_exec_rows.csv; net 10 bp vs SPY.
  deck-stack exec backend -- env PYTHONPATH=/app python -m engine.experiments.buyback_authsize_mcap"""
import pandas as pd
r = pd.read_csv('engine/reports/buyback_authsize_exec_rows.csv', parse_dates=['filed', 'day'])
r = r[(r.day - r.filed).dt.days <= 5]                     # drop 8 pre-2017 filings mapped to the first 1m-bar day
for e in ('open', 'e0931'):
    r[e] = ((r.close / r[e] - 1) - (r.spy_close / r['spy_' + e] - 1)) * 1e4 - 10
r['cap'] = pd.cut(r.mcap / 1e9, [1, 2, 5, 10, 50, 1e5], labels=['$1-2B', '$2-5B', '$5-10B', '$10-50B', '>$50B'])
def st(s):
    lo, hi = s.quantile([.05, .95]); top = s.drop(s.nlargest(5).index)
    return pd.Series(dict(n=len(s), median=s.median(), mean=s.mean(), t=s.mean() / s.std() * len(s) ** .5, trim=s[(s >= lo) & (s <= hi)].mean(),
                          no_top5=top.mean(), worst=s.min(), win=(s > 0).mean() * 100,
                          is_med=s[r.loc[s.index, 'day'] < '2021'].median(), oos_med=s[r.loc[s.index, 'day'] >= '2021'].median(),
                          oos_n=(r.loc[s.index, 'day'] >= '2021').sum(), dv_med_M=r.loc[s.index, 'dv'].median() / 1e6))
for e in ('open', 'e0931'):
    print(f'\nentry {e}, exit official close, net 10 bp vs SPY, bp:')
    print(r.groupby('cap', observed=True)[e].apply(st).unstack().round(1).to_string())
    print('all', st(r[e]).round(1).to_dict())
