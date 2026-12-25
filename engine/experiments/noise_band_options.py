"""Noise-band momentum with options instead of a share short (user does not short, 2026-12-25).
Paper rule (hourly, skip day after a big prior-day move as in noise_band_positive.py); each short trade replaced by buying
a QQQ put (also: each long trade by a call, for reference) at delta 0.3-0.8 (0.5 = at the money), expiry 0DTE / 1-3 / 5-9 days,
nearest cached chain5m expiry in the bucket (user follow-up: other deltas and expiries). Fill at the first 5-minute mark at or after the share fill,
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
EXP = {}                                                        # day -> cached expiries
for f in (data.ROOT / 'chain5m' / 'QQQ').glob('*.parquet'):
    x, e = (pd.Timestamp(v) for v in f.stem.split('_'))
    EXP.setdefault(x, []).append(e)
BUCKETS = {'0DTE': (0, 0), '1-3 DTE': (1, 3), '5-9 DTE': (5, 9)}
DELTAS = (.3, .4, .5, .6, .7, .8)
rows = []
for d, side, a, b in trades:
    ta, tb = mark(a), mark(b)
    if ta >= tb:
        continue
    for bk, (lo, hi) in BUCKETS.items():
        es = sorted(e for e in EXP.get(d, []) if lo <= (e - d).days <= hi)
        if not es:
            continue
        e = es[0]
        try:
            g = chain('QQQ', d, e)
        except Exception:                                       # noqa: BLE001  bad cached file
            continue
        if g is None:
            continue
        x0 = greeks(g, ta)
        x1 = quotes('QQQ', d, e, tb)
        S1 = g[g.t == tb].S.iloc[0] if (g.t == tb).any() else np.nan
        if x0 is None or x1 is None or np.isnan(S1):
            continue
        k = 'P' if side < 0 else 'C'
        S0 = x0.S.iloc[0]
        for tgt in DELTAS:
            ks = (x0[k + 'd'] - tgt * side).abs().idxmin()
            dl = abs(x0.at[ks, k + 'd'])
            if abs(dl - tgt) > .07:                             # no strike near the target delta
                continue
            b0, a0 = x0.at[ks, k + 'b'], x0.at[ks, k + 'a']
            b1, a1 = close_px(x1, ks, k, S1)
            n = dl * S0                                         # share notional per option-delta
            fee = 2 * .0065 / 100 / n
            m0, h0, m1, h1 = (a0 + b0) / 2, (a0 - b0) / 2, (a1 + b1) / 2, (a1 - b1) / 2
            rows.append(dict(d=d, side=side, bk=bk, tgt=tgt, ta=ta, tb=tb, dl=dl, sprd=(a0 - b0) / m0,
                             share=side * (S1 / S0 - 1) - 2 * .3e-4,
                             opt_quote=(b1 - a0) / n - fee, opt_068=(m1 - .68 * h1 - m0 - .68 * h0) / n - fee, opt_mid=(m1 - m0) / n - fee))
t = pd.DataFrame(rows).set_index('d')
t.to_csv('engine/reports/noise_band_options_trades.csv')
w5 = lambda x: x.drop(x.nlargest(5).index).sum()
out = [__doc__.split('\n')[0], '', 'per trade, bp of the share notional; fills at 0.68 of the spread; "w/o top5" = sum without the 5 best trades', '']
for side, lab in ((-1, 'short side: buy puts'), (1, 'long side: buy calls')):
    out.append(lab)
    for bk in BUCKETS:
        for tgt in DELTAS:
            x = t[(t.side == side) & (t.bk == bk) & (t.tgt == tgt)]
            if len(x) < 20:
                continue
            o = x[x.index >= '2024']
            out.append(f"  {bk:<8} delta {tgt:.1f} n {len(x):4d} (2024+ {len(o):3d}) spread {x.sprd.median():5.1%} | shares med {x.share.median()*1e4:+6.1f} "
                       f"w/o top5 {w5(x.share):+6.1%} | option med {x.opt_068.median()*1e4:+6.1f} mean {x.opt_068.mean()*1e4:+6.1f} w/o top5 {w5(x.opt_068):+6.1%}"
                       f" at mid {w5(x.opt_mid):+6.1%} | 2024+ option w/o top5 {w5(o.opt_068) if len(o) > 5 else np.nan:+6.1%} vs shares {w5(o.share) if len(o) > 5 else np.nan:+6.1%}")
print('\n'.join(out))
