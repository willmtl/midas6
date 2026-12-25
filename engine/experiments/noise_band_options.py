"""Noise-band momentum with options instead of a share short (user does not short, 2026-12-25).
Paper rule (hourly, skip day after a big prior-day move as in noise_band_positive.py); each short trade replaced by buying
a 0DTE QQQ put near delta -0.5 (also: each long trade by a delta 0.5 call, for reference). Cached 0DTE chain5m days only
(628 QQQ days, mostly 2022-11+ when daily expiries started). Fill at the first 5-minute mark at or after the share fill,
exit at the share exit mark (15:55 at the close). Option size = same delta notional as the share trade, so the return is
in bp of the share notional: (exit - entry) / (|delta| x S). Fills: buy at ask / sell at bid, at 0.68 of the spread
(calendar_fill_prints.md), and at mid; plus $0.0065/contract. Share trade on the same marks for comparison (0.3 bp a side).
  deck-stack exec backend -- env PYTHONPATH=/app timeout 1h python -W ignore engine/experiments/_run_cached.py engine/experiments/noise_band_options.py"""
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.intraday import frame as chain
from engine.experiments.noise_band_perfect import frame, run
from engine.experiments.short_leg_carry import close_px, greeks, quotes
from engine.experiments.vwap_fade import bars1

F = frame(bars1('QQQ'))
log = []
pr = run(F, freq=60, cost=.3e-4, log=log)
days = pd.to_datetime(F['C'].index)
c = data.bars('QQQ').close
c.index = pd.to_datetime(c.index).normalize()
lr = np.log(c).diff()
z = (lr.abs() / lr.rolling(60).std()).shift()
big = (z > z[:'2023'].quantile(.8)).reindex(days).fillna(False).values

trades = []                                                     # (day, side, entry minute, exit minute)
for i in sorted({i for i, _, _ in log}):
    if big[i]:
        continue
    pos, start = 0, None
    for _, k, s in sorted((x for x in log if x[0] == i), key=lambda x: (x[1], x[2] * -pos if False else 0)):
        new = pos + s
        if pos != 0 and new != pos:
            trades.append((days[i], pos, start, k)); start = None
        if new != 0 and new != pos:
            start = k
        pos = new
mark = lambda k: (pd.Timestamp('09:30') + pd.Timedelta(minutes=int(np.ceil(min(max(k, 5), 385) / 5) * 5))).strftime('%H:%M')
sets = set((f.stem.split('_')[0]) for f in (data.ROOT / 'chain5m' / 'QQQ').glob('*.parquet') if f.stem.split('_')[0] == f.stem.split('_')[1])
rows = []
for d, side, a, b in trades:
    ds = d.strftime('%Y%m%d')
    if ds not in sets:
        continue
    try:
        g = chain('QQQ', d, d)
    except Exception:                                           # noqa: BLE001  bad cached file
        continue
    ta, tb = mark(a), mark(b)
    x0 = greeks(g, ta)
    if x0 is None or ta >= tb:
        continue
    k = 'P' if side < 0 else 'C'
    ks = (x0[k + 'd'] - .5 * side).abs().idxmin()
    S0, dl = x0.S.iloc[0], abs(x0.at[ks, k + 'd'])
    x1 = quotes('QQQ', d, d, tb)
    S1 = g[g.t == tb].S.iloc[0] if (g.t == tb).any() else np.nan
    if x1 is None or np.isnan(S1) or dl < .2:
        continue
    b0, a0 = x0.at[ks, k + 'b'], x0.at[ks, k + 'a']
    b1, a1 = close_px(x1, ks, k, S1)
    n = dl * S0                                                 # share notional per option-delta
    fee = 2 * .0065 / 100 / n
    m0, m1, h0, h1 = (b0 + a0) / 2, (b1 + a1) / 2, (a0 - b0) / 2, (a1 - b1) / 2
    rows.append(dict(d=d, side=side, ta=ta, tb=tb, dl=dl, sprd=(a0 - b0) / m0,
                     share=side * (S1 / S0 - 1) - 2 * .3e-4,
                     opt_quote=(b1 - a0) / n - fee, opt_068=(m1 - .68 * h1 - m0 - .68 * h0) / n - fee, opt_mid=(m1 - m0) / n - fee))
t = pd.DataFrame(rows).set_index('d')
t.to_csv('engine/reports/noise_band_options_trades.csv')
out = [__doc__.split('\n')[0], '', f"trades {len(t)} on {t.index.nunique()} days, {t.index.min().date()} to {t.index.max().date()}; "
       f"median option spread {t.sprd.median():.1%} of mid, median delta {t.dl.median():.2f}", '']
for nm, sl in (('all', slice(None)), ('2020-23', slice(None, '2023')), ('2024+', slice('2024', None))):
    for side, lab in ((-1, 'short side (puts)'), (1, 'long side (calls)')):
        x = t[sl][t[sl].side == side]
        if len(x) < 5:
            continue
        cells = []
        for col in ('share', 'opt_quote', 'opt_068', 'opt_mid'):
            y = x[col]
            cells.append(f"{col} mean {y.mean()*1e4:+5.1f} med {y.median()*1e4:+5.1f} w/o top5 {y.drop(y.nlargest(5).index).sum():+.1%}")
        out.append(f"{nm:<8} {lab:<18} n {len(x):3d} | " + ' | '.join(cells))
d = t.groupby([t.index, 'side'])[['share', 'opt_068']].sum().unstack('side').fillna(0)
mix = d[('share', 1)] + d[('opt_068', -1)]                     # long shares + puts for the short side
both = d[('share', 1)] + d[('share', -1)]
sh = lambda x: x.mean() / x.std() * 252 ** .5
out.append(f"\nper trade-day, same days: shares both sides sum {both.sum():+.1%} Sharpe/trade-day {sh(both):+.2f} | "
           f"long shares + puts at 0.68 sum {mix.sum():+.1%} Sharpe {sh(mix):+.2f} | long shares only sum {d[('share', 1)].sum():+.1%}")
print('\n'.join(out))
