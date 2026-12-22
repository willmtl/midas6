"""The Reddit 0DTE lead (15:00 0.20-delta condor / spreads held to the close, zerodte.py on SPY) rerun on SPXW, where
commission per $ of risk is far smaller: 5- and 10-point wide spreads, ThetaData 5-minute NBBO, sell at bid / buy at
ask. Settlement: SPX close = parity spot at 15:55 x SPY daily close / SPY 15:55 bar open (no SPX index bars on the data
plan; cash settlement uses the official close, so this is an approximation of a few cents). Commission $0 / $0.65 /
$1.30 a leg (IBKR SPX ~ $0.65 + CBOE fees). Return on risk per trade; IS <= 2023 | OOS 2024+.
Rows saved to engine/.cache/zerodte_SPXW.parquet for wheel_condor_sleeve-style sizing."""
import os
import numpy as np
import pandas as pd
from engine import data, vol
from engine.experiments.intraday import frame

src = open('engine/experiments/zerodte.py').read()
exec(src[src.index('def leg'):src.index('def trade')])
spy = data.bars('SPY')['close']
days = [d for d in spy.index[spy.index >= '2021-01-01'] if d >= pd.Timestamp('2022-05-16') or d.weekday() in (0, 2, 4)]


def one(g, C, te, sides, target):
    x = g[g.t == te]
    legs = [(r, leg(x, r, target)) for r in sides]
    if not x.size or any(l is None for _, l in legs):
        return None
    col = {'P': ('Pb', 'Pa'), 'C': ('Cb', 'Ca')}
    credit = sum(s[col[r][0]] - l[col[r][1]] for r, (s, l) in legs)
    pay = sum(max((s.strike - C) if r == 'P' else (C - s.strike), 0) - max((l.strike - C) if r == 'P' else (C - l.strike), 0)
              for r, (s, l) in legs)
    return (credit, pay, 2 * len(legs)) if 0.05 < credit < W else None


rows = []
for d in days:
    try:
        g, b5 = frame('SPXW', d, d), data.bars_5m('SPY', f'{d:%Y-%m-%d}')
    except Exception as e:
        print(d.date(), 'skip', str(e)[:80], flush=True); continue
    if g is None or b5 is None or not len(b5) or not (g.t == '15:55').any():
        continue
    s55 = g[g.t == '15:55'].S
    C = s55.iloc[0] * spy[d] / b5.open.iloc[-1]
    for W in (5.0, 10.0):
        for struct, sides in (('put', 'P'), ('call', 'C'), ('condor', 'PC')):
            for target in (.10, .20):
                o = one(g, C, '15:00', sides, target)
                if o:
                    rows.append(dict(d=d, w=W, struct=struct, delta=target, credit=o[0], pay=o[1], legs=o[2]))
df = pd.DataFrame(rows)
_tmp = str('engine/.cache/zerodte_SPXW.parquet') + ".tmp"
df.to_parquet(_tmp)
os.replace(_tmp, 'engine/.cache/zerodte_SPXW.parquet')
print(f"SPXW 15:00 entries, {df.d.nunique()} days. return on risk per trade: n mean t win worst | IS | OOS")
st = lambda r: f"{len(r):5d} {r.mean() * 100:+6.2f}% t {r.mean() / r.std() * np.sqrt(len(r)):+5.1f} {(r > 0).mean():4.0%} {r.min() * 100:+6.0f}%"
for (w, s, dl), x in df.groupby(['w', 'struct', 'delta']):
    for fee in (0.0, 0.65, 1.30):
        r = (x.credit - x.pay - x.legs * fee / 100) / (w - x.credit)
        print(f"  w{w:.0f} {s:6s} d{dl:.2f} fee {fee:.2f} | {st(r)} | {st(r[x.d.dt.year <= 2023])} | {st(r[x.d.dt.year >= 2024])}", flush=True)
