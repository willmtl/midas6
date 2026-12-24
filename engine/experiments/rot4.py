"""Simple rotation momentum (YouTube short mZeD3V_NKVw, Quantified Strategies: SPY / TLT / EFA / EEM, "100k in 2002 -> 1.4M,
13.1%/yr, slowed over the last 6 years"), 2026-12-23. Rules not stated in the short; standard version: at each month-end hold
the one ETF with the best L-month total return (L = 3 main, 1/6/12 sensitivity) for the next month, 5 bp per switch.
Daily adjusted closes; periods 2003-19 / IS 2020-23 / OOS 2024+.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/rot4.py"""
import pandas as pd
from engine import data
from engine.experiments.zscore5 import st

TK = ('SPY', 'TLT', 'EFA', 'EEM')
PER = (('all  ', '2003', '2027'), ('03-19', '2003', '2020'), ('IS   ', '2020', '2024'), ('OOS  ', '2024', '2027'))

if __name__ == '__main__':
    c = pd.DataFrame({t: data.bars(t, '2002-01-01').adj_close for t in TK}).dropna()
    r = c.pct_change().fillna(0)
    me = c.resample('ME').last()
    out = [__doc__.split('\n')[0]]
    rows = {'SPY buy & hold': r.SPY, 'equal weight 4 (monthly)': r.mean(axis=1)}
    for L in (3, 1, 6, 12):
        m = me.pct_change(L).dropna()
        pick = m.idxmax(axis=1)
        hold = pick.reindex(r.index, method='ffill').shift(1)  # month-end signal, held from the next day
        x = pd.Series([r.at[d, h] if isinstance(h, str) else 0. for d, h in zip(r.index, hold)], r.index)
        rows[f'best {L}m'] = x - (hold != hold.shift(1)).astype(float) * 5e-4
        if L == 3:
            out.append('3m picks share: ' + ' '.join(f"{k} {v:.0%}" for k, v in hold.value_counts(normalize=True).items()))
    for nm, x in rows.items():
        out.append(f" {nm}")
        for pn, a, b in PER:
            out.append(f"  {pn} {st(x[(x.index >= a) & (x.index < b)])}")
    open('engine/reports/rot4.txt', 'w').write('\n'.join(out) + '\n')
    print('\n'.join(out))
