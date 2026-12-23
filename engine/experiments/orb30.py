"""30-minute opening-range breakout, hold to close (video 8wJQrfn_otM, Algo Vibes "I Tested Every Popular Day Trading
Strategy": the only survivor of 1,000 settings, NQ 2020-26, OOS 2024-26 positive; 89% of profit from longs; "v2" = longs only,
skip Mondays, chosen on 2020-23), 2026-12-23.
Box = 09:30-10:00 high/low. After 10:00 the first 5m close above the box -> long at the next bar open (below -> short), stop at
the other side of the box (filled at the stop or a gap-through open), else out at the 15:55 bar close. One trade a day,
1x notional, 1 bp a side. Columns: 2017-19 / IS 2020-23 / OOS 2024+; top10% = share of P&L from the best 10% of trades.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/orb30.py"""
import numpy as np
import pandas as pd
from engine.experiments.orb import bars5

COST = 1e-4
PER = (('17-19', '2017', '2020'), ('IS   ', '2020', '2024'), ('OOS  ', '2024', '2027'))


def trade(g):
    """(side, return) for one session, or None."""
    if len(g) < 70 or g.index[0].strftime('%H:%M') != '09:30':
        return None
    box, rest = g.iloc[:6], g.iloc[6:]
    hi, lo = box.high.max(), box.low.min()
    for i in range(len(rest) - 1):
        c = rest.close.iloc[i]
        if lo <= c <= hi:
            continue
        side, stop, entry = (1, lo, rest.open.iloc[i + 1]) if c > hi else (-1, hi, rest.open.iloc[i + 1])
        px = rest.close.iloc[-1]
        for _, b in rest.iloc[i + 1:].iterrows():
            if (b.low <= stop) if side == 1 else (b.high >= stop):
                px = min(b.open, stop) if side == 1 else max(b.open, stop)
                break
        return side, side * (px / entry - 1) - 2 * COST
    return None


def row(name, t):
    out = [f" {name}"]
    for pn, a, b in PER:
        x = t[(t.index >= a) & (t.index < b)].r
        if len(x) < 5:
            continue
        top = x.sort_values()[-max(1, len(x) // 10):].sum()
        out.append(f"  {pn} n {len(x):4d} win {(x > 0).mean():4.0%} mean {x.mean() * 1e4:+5.1f} bp t {x.mean() / x.std() * len(x) ** .5:+5.2f} "
                   f"PF {x[x > 0].sum() / -x[x < 0].sum():4.2f} top10% {top / x.sum() * 100 if x.sum() > 0 else np.nan:4.0f}%")
    return out


if __name__ == '__main__':
    out = [__doc__.split('\n')[0]]
    for tk in ('QQQ', 'SPY', 'IWM'):
        b = bars5(tk)
        T = []
        for d, g in b.groupby(b.index.date):
            x = trade(g)
            if x:
                T.append((pd.Timestamp(d), *x))
        t = pd.DataFrame(T, columns=['d', 'side', 'r']).set_index('d')
        mon = t.index.dayofweek == 0
        out.append(f"\n{tk}")
        out += row('both sides', t)
        out += row('long only', t[t.side == 1])
        out += row('short only', t[t.side == -1])
        out += row('long only, skip Monday (v2)', t[(t.side == 1) & ~mon])
        out += row('Monday longs', t[(t.side == 1) & mon])
        out += row('long only, cost 3bp a side', t[t.side == 1].assign(r=lambda z: z.r - 4e-4))
        out.append("  by year long bp/trade: " + ' '.join(f"{y} {v * 1e4:+.1f}" for y, v in t[t.side == 1].r.groupby(t[t.side == 1].index.year).mean().items()))
    open('engine/reports/orb30.txt', 'w').write('\n'.join(out) + '\n')
    print('\n'.join(out))
