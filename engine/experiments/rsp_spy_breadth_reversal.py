# Breadth reversal: after a narrow rally (SPY up over L sessions while RSP/SPY fell by >= n), RSP starts beating SPY
# (RSP/SPY up >= u over 10 sessions, first day, then 20 sessions blocked). Underlying check first: long RSP / short SPY,
# equal dollars, held H sessions from the signal close, 2 bp per leg each way; vs the same pair on every day.
# The option version (RSP call spread + SPY put spread at matched dollar deltas) is only priced if this holds in
# IS 2020-23 and OOS 2024+. Output engine/reports/rsp_spy_breadth_reversal.txt
import numpy as np, pandas as pd
from engine import data
px = pd.concat({t: data.bars(t, '2011-01-01').adj_close for t in ('RSP', 'SPY')}, axis=1).dropna()
rel = np.log(px.RSP / px.SPY)
COST = 4 * 2e-4   # 2 bp per leg, in and out
out = [f'RSP/SPY {px.index[0].date()}..{px.index[-1].date()}; pair = long RSP short SPY, net of {COST*1e4:.0f} bp']
def era(d): return 'pre' if d < pd.Timestamp('2020') else 'IS' if d < pd.Timestamp('2024') else 'OOS'
for H in (10, 21):
    fwd = (rel.shift(-H) - rel).dropna() - COST
    base = {k: g for k, g in fwd.groupby(fwd.index.map(era))}
    out.append(f'\n== H {H}: every day: ' + ' | '.join(f'{k} median {g.median()*1e4:+.0f} bp mean {g.mean()*1e4:+.0f} n{len(g)}' for k, g in base.items()))
    for L in (21, 63):
        for n in (0.02, 0.04):
            for u in (0.005, 0.01):
                narrow = (px.SPY.pct_change(L) > 0.03) & (rel.diff(L) <= -n)
                trig = narrow.shift(10).fillna(False) & (rel.diff(10) >= u)   # narrow rally ended 10 sessions ago, RSP now ahead
                sig, last = [], None
                for d in trig[trig].index:
                    if last is None or px.index.get_loc(d) - px.index.get_loc(last) > 20: sig.append(d); last = d
                r = fwd.reindex(sig).dropna()
                if len(r) < 5: out.append(f'L{L} n{n:.0%} u{u:.1%}: {len(r)} signals'); continue
                parts = ' | '.join(f'{k} n{len(g)} med {g.median()*1e4:+.0f} sum {g.sum()*1e4:+.0f}' for k, g in r.groupby(r.index.map(era)))
                out.append(f'L{L} n{n:.0%} u{u:.1%}: n{len(r)} median {r.median()*1e4:+.0f} bp win {(r > 0).mean():.0%} worst {r.min()*1e4:+.0f} best {r.max()*1e4:+.0f} '
                           f'ex-best sum {(r.sum()-r.max())*1e4:+.0f} | {parts}')
print('\n'.join(out)); open('engine/reports/rsp_spy_breadth_reversal.txt', 'w').write('\n'.join(out) + '\n')
