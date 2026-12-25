"""Max pain as a direction: does the price drift toward the max-pain strike by expiry? (pinning.py tested the pin only.)
Every ticker with cached open interest, weekly + monthly expirations, entry at each close Mon-Thu of expiry week (OI = OCC
count at that session's open, strikes within +/-10% of spot). Trade = shares toward max pain, entry close -> expiry close,
2 bp round trip, in % of spot. gap = (max pain - spot) / spot. Control for market drift: same-day long-only return split
by gap sign (if "toward" only works because max pain sits above spot in a bull market, the long side carries it).
Tails reported (no mean-only verdicts): median, win rate, trimmed mean (1% each side), share of P&L from top 5% trades.
Cached files only. Columns all | IS <= 2023 | OOS 2024+.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/max_pain_drift.py"""
import numpy as np, pandas as pd
from engine import data
from engine.data import ROOT



def cached(kind, tk):
    """Every cached year of open_interest, read from disk (same as pinning.py, which runs on import)."""
    out = []
    for y in range(2020, 2027):
        fs = sorted((ROOT / kind / tk).glob(f"{y}_*.parquet")) or sorted((ROOT / kind / tk).glob(f"{y}.parquet"))
        if fs:
            out.append(pd.read_parquet(fs[-1]))
    df = pd.concat(out, ignore_index=True)
    return df.astype({"date": "datetime64[ns]", "expiration": "datetime64[ns]", "strike": float})


COST = 0.02                                                     # % of spot, round trip


def stats(x):
    x = pd.Series(x, dtype=float).dropna()
    if len(x) < 20:
        return f"{len(x):6d}"
    lo, hi = x.quantile([0.01, 0.99])
    top = x[x >= x.quantile(0.95)].sum() / x.sum() * 100 if x.sum() > 0 else np.nan
    return (f"{len(x):6d} mean {x.mean():+.3f} t {x.mean() / x.std() * np.sqrt(len(x)):+4.1f} med {x.median():+.3f} "
            f"win {(x > 0).mean() * 100:3.0f}% trim {x[x.between(lo, hi)].mean():+.3f} top5% {top:5.0f}%")


rows = []
for tk in sorted(p.name for p in (ROOT / 'open_interest').iterdir()):
    try:
        oi = cached('open_interest', tk)
    except ValueError:
        continue
    S = data.bars(tk)['close']
    sp = data.splits(tk); splits = pd.to_datetime(sp['execution_date']) if len(sp) else pd.Series([], dtype='datetime64[ns]')
    sess = S.index
    exps = set(pd.Series(sess, index=sess).groupby(sess.to_period('W')).max().values)
    oi = oi[oi.expiration.isin(exps)]
    for (d, E), g in oi.groupby(['date', 'expiration']):
        if d not in S.index or E not in S.index or (E - d).days > 4 or E <= d or ((splits > d) & (splits <= E)).any():
            continue
        s0, sE = S[d], S[E]
        g = g[(g.strike - s0).abs() <= 0.10 * s0]
        c = g[g.right == 'C'].groupby('strike').open_interest.sum()
        p = g[g.right == 'P'].groupby('strike').open_interest.sum()
        ks = np.array(sorted(set(c.index) | set(p.index)))
        if len(ks) < 5 or c.sum() + p.sum() <= 0:
            continue
        c, p = c.reindex(ks, fill_value=0).values, p.reindex(ks, fill_value=0).values
        kmp = ks[int(np.argmin([(c * np.maximum(K - ks, 0)).sum() + (p * np.maximum(ks - K, 0)).sum() for K in ks]))]
        ret = (sE / s0 - 1) * 100
        gap = (kmp / s0 - 1) * 100
        rows.append(dict(tk=tk, d=d, E=E, dte=(E - d).days, monthly=15 <= E.day <= 21 and E.weekday() in (3, 4),
                         idx=tk in ('SPY', 'QQQ', 'IWM', 'GLD'), oos=d.year >= 2024, gap=gap, ret=ret,
                         toward=np.sign(gap) * ret - COST if gap != 0 else np.nan))
    print(tk, sum(1 for x in rows if x['tk'] == tk), flush=True)

r = pd.DataFrame(rows)
r.to_csv('/tmp/max_pain_drift.csv', index=False)
ag = r.gap.abs()
sets = [('all', r.index == r.index), ('index ETFs', r.idx), ('single names', ~r.idx), ('monthly', r.monthly),
        ('1 day to expiry', r.dte == 1), ('|gap| < 0.5%', ag < 0.5), ('|gap| 0.5-1.5%', ag.between(0.5, 1.5)),
        ('|gap| 1.5-3%', ag.between(1.5, 3, inclusive='right')), ('|gap| > 3%', ag > 3),
        ('index |gap| > 1%', r.idx & (ag > 1)), ('monthly |gap| > 1.5%', r.monthly & (ag > 1.5))]
for label, m in sets:
    s = r[m]
    print(f'\n{label}')
    print(f'  toward max pain  all {stats(s.toward)}\n                   IS  {stats(s[~s.oos].toward)}\n'
          f'                   OOS {stats(s[s.oos].toward)}')
    print(f'  long, mp above   {stats(s[s.gap > 0].ret)}\n  long, mp below   {stats(s[s.gap < 0].ret)}')
print('\nby year, toward max pain, |gap| > 1%')
for y, s in r[ag > 1].groupby(r.d.dt.year):
    print(f'  {y} {stats(s.toward)}')

# market-neutral: return minus the same entry/expiry mean across all tickers; no cost (signal content, not a trade)
r['ret_x'] = r.ret - r.groupby(['d', 'E']).ret.transform('mean')
r['toward_x'] = np.sign(r.gap) * r.ret_x
print('\nmarket-neutral, toward max pain (excess over same-week cross-section, no cost)')
for label, m in sets:
    s = r[m & (r.gap != 0)]
    print(f'  {label:22s} {stats(s.toward_x)}\n  {"":22s} IS {stats(s[~s.oos].toward_x)} | OOS {stats(s[s.oos].toward_x)}')
