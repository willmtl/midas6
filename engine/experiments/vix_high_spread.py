"""Robustness check of the VIX>30 lead from intraday_short_cond.py (0DTE spread sold midday after a prior VIX close
above 30, held to the close). Reads the per-trade pickles that script saved; no new data.
Checks: VIX threshold sweep (monotone or a lucky cut?), entry time, tails (top 5 days removed, worst), by year,
month-clustered t (crash days come in runs), day overlap across SPY / QQQ / SPXW (same days, not independent tests).
  deck-stack exec backend -- env PYTHONPATH=/app python -m engine.experiments.vix_high_spread"""
import numpy as np
import pandas as pd
from engine import data

STRUCTS = ('put spread', 'trend spread', 'condor', 'call spread', 'fade spread', 'iron fly')


def row(s):
    """n, mean, day t, month-clustered t, win %, worst, mean without the 5 best days, in-sample / out-of-sample mean."""
    s = s.dropna()
    if len(s) < 10:
        return None
    m = s.groupby(s.index.to_period('M')).sum()                  # month clusters: t of monthly sums vs zero
    top = s.drop(s.nlargest(5).index)
    return dict(n=len(s), mean=s.mean(), t=s.mean() / s.std() * len(s) ** .5, t_month=m.mean() / m.std() * len(m) ** .5,
                months=len(m), win=(s > 0).mean() * 100, worst=s.min(), no_top5=top.mean(),
                is_m=s[s.index < '2024'].mean(), oos_m=s[s.index >= '2024'].mean(), oos_n=int((s.index >= '2024').sum()))


def main():
    pd.set_option('display.width', 250, 'display.max_rows', 500)
    df = {tk: pd.read_pickle(data.ROOT / f'intraday_short_cond_{tk}.pkl') for tk in ('SPY', 'QQQ', 'SPXW')}
    out = []
    for tk, g in df.items():
        for te, h in g.groupby('te'):
            h = h.set_index('d')
            for lo, hi in ((0, 20), (20, 25), (25, 30), (30, 99), (25, 99), (28, 99), (35, 99)):
                m = (h.vix > lo) & (h.vix <= hi)
                for st in STRUCTS:
                    for k in ('exe', 'settle'):
                        r = row(h.loc[m, f'{st} {k}'])
                        if r:
                            out.append(dict(tk=tk, te=te, vix=f'{lo}-{hi}', struct=st, kind=k) | r)
    res = pd.DataFrame(out).round(1)
    res.to_csv(data.ROOT / 'vix_high_spread.csv', index=False)
    print('VIX sweep, 12:30, put spread and trend spread:')
    print(res[(res.te == '12:30') & res.struct.isin(['put spread', 'trend spread'])].to_string(index=False))
    print('\nVIX>30, all entries and structures, settle (exe in brackets):')
    v = res[res.vix == '30-99'].pivot_table(index=['tk', 'struct'], columns=['te', 'kind'], values='mean')
    print(v.to_string())
    print('\nVIX>30 month-clustered t, settle:')
    print(res[(res.vix == '30-99') & (res.kind == 'settle')].pivot_table(index=['tk', 'struct'], columns='te', values='t_month').to_string())
    h = df['SPY'].set_index('d')
    d30 = h[(h.te == '12:30') & (h.vix > 30)]
    print('\nSPY VIX>30 days by year:', d30.index.year.value_counts().sort_index().to_dict())
    print('VIX>30 day overlap, SPY vs SPXW:', len(set(d30.index) & set(df['SPXW'][(df['SPXW'].vix > 30)].d)),
          'of', len(d30), 'SPY,', df['SPXW'][(df['SPXW'].te == '12:30') & (df['SPXW'].vix > 30)].d.nunique(), 'SPXW')
    print('\nSPY 12:30 put spread VIX>30, per day (settle, exe, VIX, morning trend):')
    print(d30[['put spread settle', 'put spread exe', 'vix', 'trend']].round(2).to_string())


if __name__ == '__main__':
    main()
