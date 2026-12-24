# Treasury month-end signal (swing_wheel/tsy_month_end.py, IEF last 3: long over the month's last 3 sessions) as IEF call
# spreads. Buy at 15:50 on the 4th-last session (long strike nearest spot at the ask, short w strikes higher at the bid;
# w = 0 is a bare call), first expiration >= 7 days after the month's last session; sell at 15:50 on the last session
# (long at the bid, short at the ask). Compared with IEF shares at the spread's entry dollar delta (15:50 to 15:50).
# $0.65/contract. P&L per 100 shares of delta, in % of the delta notional; capital = debit vs delta notional.
# Fetch: `timeout 3h env THREADS=1 python -m engine.experiments.ief_month_end_calls fetch` (serial ThetaData).
# Output: engine/reports/ief_month_end_calls.txt, rows engine/reports/ief_month_end_calls_rows.csv
import os, sys, numpy as np, pandas as pd
import engine.data as D
from engine.vol import implied_vol, bs_delta
from engine.experiments.swing_wheel.swing_cc_fetch import expirations
NY, TK, FEE = 'America/New_York', 'IEF', .65
CAL = D.bars(TK, '2019-12-01').index
m = CAL.to_series().dt.to_period('M')
last = CAL.to_series().groupby(m).max(); last = last[last.index < m.iloc[-1]]   # completed months only
def plan():
    ex = pd.to_datetime(expirations(TK).expiration).drop_duplicates().sort_values()
    out = []
    for d1 in last[last >= '2020-01-01']:
        i = CAL.get_loc(d1); d0 = CAL[i - 3]
        e = ex[ex >= d1 + pd.Timedelta(days=7)]
        if len(e): out.append((d0, d1, e.iloc[0]))
    return out
def calls(d, e):
    q = D.chain_5m(TK, str(d.date()), str(e.date()))
    if q is None or not len(q): return None
    return q[(q.right == 'C') & (q.timestamp == pd.Timestamp(d).tz_localize(NY) + pd.Timedelta('15h50min'))].set_index('strike')
def spot(d):
    b = D.bars_5m(TK, str(d.date())); return b.open.iloc[-2] if len(b) >= 2 else np.nan   # 15:50 bar open
if __name__ == '__main__' and sys.argv[1:] == ['fetch']:
    for n, (d0, d1, e) in enumerate(plan()):
        for d in (d0, d1):
            try: calls(d, e); spot(d)
            except Exception as err: print('skip', d.date(), err, flush=True)
        if n % 10 == 0: print(n, d0.date(), e.date(), flush=True)
    print('done'); sys.exit()
rows = []
for d0, d1, e in plan():
    q0, q1, s0, s1 = calls(d0, e), calls(d1, e), spot(d0), spot(d1)
    if q0 is None or q1 is None or not np.isfinite(s0 * s1): continue
    q0 = q0[q0.ask > 0]; kl = q0.index[np.abs(q0.index - s0).argmin()]; T = (e - d0).days / 365
    dl = lambda k: float(bs_delta(s0, k, T, implied_vol((q0.bid[k] + q0.ask[k]) / 2, s0, k, T, 'C'), 'C'))
    up = q0[(q0.index > kl) & (q0.bid > 0)].index
    for w in (0, 1, 2):
        if w and len(up) < w: continue
        ks = up[w - 1] if w else None
        if kl not in q1.index or (ks is not None and ks not in q1.index): continue
        debit = q0.ask[kl] - (q0.bid[ks] if w else 0); val = q1.bid[kl] - (q1.ask[ks] if w else 0)
        nd = dl(kl) - (dl(ks) if w else 0)
        if not (debit > 0 and nd > 0): continue
        fee = FEE * (2 if w else 1) * 2 / 100   # per share, open + close
        opt = (val - debit - fee) / nd          # per share of delta
        rows.append(dict(d0=d0, d1=d1, e=e, w=w, k=kl / s0 - 1, ks=(ks / s0 - 1) if w else np.nan, nd=nd, debit=debit,
                         cap=debit / (nd * s0), opt=opt / s0, shr=(s1 - s0) / s0, spr=(q0.ask[kl] - q0.bid[kl]) / s0))
R = pd.DataFrame(rows); R['oos'] = R.d0 >= '2024-01-01'; R['ex'] = R.opt - R.shr
R.to_csv('engine/reports/ief_month_end_calls_rows.csv.tmp', index=False)
os.replace('engine/reports/ief_month_end_calls_rows.csv.tmp', 'engine/reports/ief_month_end_calls_rows.csv')
out = [f'IEF month-end (last 3 sessions), {R.d0.nunique()} months 2020+; P&L in % of delta notional, summed over months',
       'opt = call spread per share of delta; shr = IEF shares 15:50 -> 15:50 (no 2 bp cost); ex = opt - shr']
for w, g in R.groupby('w'):
    out.append(f'\n== {"bare call ATM" if w == 0 else f"ATM / +{w} strike"}  n {len(g)}, dte median {(g.e - g.d0).dt.days.median():.0f}d, '
               f'short strike {g.ks.median():+.1%}, net delta {g.nd.median():.2f}, debit {g.cap.median():.1%} of delta notional, '
               f'long-leg spread {g.spr.median():.2%} of spot')
    for c in ('opt', 'shr', 'ex'):
        v = g[c] * 100; top = v.nlargest(max(1, len(v) // 20)).sum()
        out.append(f'  {c:3s} sum {v.sum():+6.2f} | IS {v[~g.oos].sum():+6.2f} OOS {v[g.oos].sum():+6.2f} | median {v.median():+.3f} '
                   f'win {(v > 0).mean():.0%} | top5% {top:+.2f} ex-top5% {v.sum() - top:+.2f} | worst {v.min():+.2f} best {v.max():+.2f}')
print('\n'.join(out)); open('engine/reports/ief_month_end_calls.txt', 'w').write('\n'.join(out) + '\n')
