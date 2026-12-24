# Swing entry that gaps away: 4% day pullback10 trades (2020-03+) whose entry open is >= g above the signal close (the
# planned entry). Per slot, compare: shares at the open (the live trade, +20% / 21 sessions), a limit at the signal close
# good for 5 sessions (5m lows; then +20% from the fill on raw daily highs or the close 21 sessions after d_in), skip (0),
# and a small call spread: 10% of the slot at 15:50 on d_in (long strike nearest spot at the ask, short nearest
# spot x (1 + w) at the bid), first expiration on or after the 21-session stop, sold at 15:50 on the trade's exit day.
# Output: engine/reports/swing_gap_spread.txt, rows in engine/reports/swing_gap_spread_rows.csv
import os, sys, numpy as np, pandas as pd
import engine.data as D
from engine.vol import implied_vol, bs_delta
from engine.experiments.swing_wheel.swing_cc_fetch import G, CAL, expirations
from engine.experiments.swing_wheel.swing_sector_spread import calls, spot
F = 0.10
def limit(x, lim):
    for d in CAL[CAL.get_loc(x.d_in):CAL.get_loc(x.d_in) + 5]:
        b = D.bars_5m(x.t, str(d.date()))
        if len(b) and b.low.min() <= lim:
            fill = min(lim, b.open[b.low <= lim].iloc[0])   # a bar that opens below the limit fills at its open
            end = CAL[min(CAL.get_loc(x.d_in) + 21, len(CAL) - 1)]
            h = D.bars(x.t, str(d.date()), str(end.date())).iloc[1:]
            hit = h[h.high >= fill * 1.2]
            if len(hit): return max(1.2, hit.open.iloc[0] / fill) - 1
            return h.close.iloc[-1] / fill - 1 if len(h) else b.close.iloc[-1] / fill - 1
    return 0.0
rows = []
for i, x in G.drop_duplicates(['t', 'd_in']).iterrows():
    try:
        db = D.bars(x.t, '2019-06-01'); sig = CAL[CAL.get_loc(x.d_in) - 1]
        plan, op = db.close.asof(sig), D.bars_5m(x.t, str(x.d_in.date())).open.iloc[0]
        row = dict(t=x.t, d_in=x.d_in, r=x.r, gap=op / plan - 1)
        if row['gap'] >= .01: row['lim'] = limit(x, plan)
        ex = pd.to_datetime(expirations(x.t).expiration).drop_duplicates().sort_values()
        e = ex[ex >= CAL[min(CAL.get_loc(x.d_in) + 21, len(CAL) - 1)]]
        if len(e) and row['gap'] >= .01:
            e = e.iloc[0]; q0, q1, s0, s1 = calls(x.t, x.d_in, e), calls(x.t, x.d_out, e), spot(x.t, x.d_in), spot(x.t, x.d_out)
            if q0 is not None and q1 is not None and len(q0) and np.isfinite(s0 * s1):
                q0 = q0[q0.ask > 0]; kl = q0.index[np.abs(q0.index - s0).argmin()]; T0 = (e - x.d_in).days / 365
                dl = lambda k: float(bs_delta(s0, k, T0, implied_vol((q0.bid[k] + q0.ask[k]) / 2, s0, k, T0, 'C'), 'C'))
                for w in (.10, .20):
                    qs = q0[(q0.index > kl) & (q0.bid > 0)]
                    if not len(qs): continue
                    ks = qs.index[np.abs(qs.index - s0 * (1 + w)).argmin()]
                    debit = q0.ask[kl] - q0.bid[ks]
                    if debit > 0 and kl in q1.index and ks in q1.index:
                        row[f'opt{w:.0%}'] = (q1.bid[kl] - q1.ask[ks]) / debit - 1
                        row[f'dsh{w:.0%}'] = (dl(kl) - dl(ks)) * s0 * (s1 / s0 - 1) / debit   # entry net delta in shares per $1 debit
        rows.append(row)
    except Exception as err: print('skip', x.t, x.d_in.date(), err, file=sys.stderr, flush=True)
R = pd.DataFrame(rows); R['oos'] = R.d_in >= '2024-01-01'
R.to_csv('engine/reports/swing_gap_spread_rows.csv.tmp', index=False)
os.replace('engine/reports/swing_gap_spread_rows.csv.tmp', 'engine/reports/swing_gap_spread_rows.csv')
out = [f'trades {len(R)}; entry gap vs signal close: median {R.gap.median():+.2%}, >= 1% {(R.gap >= .01).sum()}, >= 2% {(R.gap >= .02).sum()}, >= 3% {(R.gap >= .03).sum()}',
       f'All trades by gap (shares at the open, pt per slot): gap < 1% n {(R.gap < .01).sum()} median {R.r[R.gap < .01].median() * 100:+.1f} | '
       f'gap >= 1% n {(R.gap >= .01).sum()} median {R.r[R.gap >= .01].median() * 100:+.1f}',
       f'Per slot, pt. spread = {F:.0%} of the slot in the spread (= {F:.0%} x return on debit); skip = 0. ret/$ = spread return per $1 of debit.']
for g in (.01, .02, .03):
    h = R[R.gap >= g]
    out.append(f'\n== gap >= {g:.0%}  n {len(h)} (IS {(~h.oos).sum()}, OOS {h.oos.sum()})')
    cols = {'shares at open': h.r, 'limit at signal close (5d)': h.lim}
    for w in ('10%', '20%'):
        if f'opt{w}' in h: cols[f'spread ATM/+{w}, {F:.0%} of slot'] = h[f'opt{w}'] * F
    for name, v in cols.items():
        v = v.dropna() * 100; o = h.loc[v.index, 'oos']; top = v.nlargest(max(1, len(v) // 10)).sum()
        out.append(f'  {name:30s} n {len(v):3d} sum {v.sum():+7.1f} | IS {v[~o].sum():+7.1f} OOS {v[o].sum():+7.1f} | median {v.median():+6.2f} '
                   f'win {(v > 0).mean():.0%} | top10% {top:+.1f} ex-top10% {v.sum() - top:+.1f} | worst {v.min():+.1f}')
    for w in ('10%', '20%'):
        if f'opt{w}' not in h: continue
        k = h[f'opt{w}'].notna(); ex = (h[f'opt{w}'] - h[f'dsh{w}'])[k]; o = h.oos[k]
        out.append(f'  ATM/+{w} ret/$ median {h[f"opt{w}"][k].median():+.2f} win {(h[f"opt{w}"][k] > 0).mean():.0%}; '
                   f'minus delta shares per $ sum {ex.sum():+.2f} IS {ex[~o].sum():+.2f} OOS {ex[o].sum():+.2f} median {ex.median():+.2f}')
print('\n'.join(out))
open('engine/reports/swing_gap_spread.txt', 'w').write('\n'.join(out) + '\n')
