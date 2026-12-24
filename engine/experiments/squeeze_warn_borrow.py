"""Short-squeeze early warning + IBKR borrow (things_to_try: squeeze warning, "borrow fee missing").
Same population, labels and L2 logistic as short_squeeze_warn.py, plus borrow features from engine.data.borrow() (IBorrowDesk):
  lfee = log1p(fee %), fch5 / fch20 = lfee change over 5 / 20 sessions, avch5 = log1p(shares available) change over 5 sessions,
  lav = log1p(available), fee_na = no IB row. All from rows dated BEFORE the signal day (shift 1 session; ffill <= 5 sessions).
Ticker join: IB's latest symbol vs our symbol of the day (renamed names lose their borrow history -> fee_na).
Compares base vs +borrow fit on IS 2020-23: AUC, precision / false alarms at top 0.1/0.5/2% (IS, OOS 2024+). Then high-fee splits of
(a) the top-0.5% alarms' call spreads (short_squeeze_warn_rows.csv) and (b) the Reg SHO short lead's losses.
  deck-stack exec backend -- timeout 2h env THREADS=1 python -W ignore -m engine.experiments.squeeze_warn_borrow"""
import numpy as np, pandas as pd
import engine.experiments.short_squeeze_warn as W

OUT = 'engine/reports/squeeze_warn_borrow'
BASE = list(W.FEATS); BOR = ['lfee', 'fch5', 'fch20', 'avch5', 'lav', 'fee_na']
P = W.build(); idx, cols = P['idx'], P['cols']
B = pd.read_parquet('engine/.cache/iborrowdesk/usa.parquet', columns=['ticker', 'date', 'fee', 'available'],
                    filters=[('ticker', 'in', list(cols))])
B['ticker'] = B.ticker.astype(str)
def piv(v): return B.pivot_table(index='date', columns='ticker', values=v, aggfunc='max').reindex(idx.union(B.date.unique())) \
    .sort_index().ffill(limit=5).reindex(index=idx, columns=cols).shift(1)
FEE, AV = piv('fee'), piv('available')
lfee, lav = np.log1p(FEE), np.log1p(AV)
add = dict(lfee=lfee, fch5=lfee - lfee.shift(5), fch20=lfee - lfee.shift(20), avch5=lav - lav.shift(5), lav=lav, fee_na=lfee.isna())
P['feats'].update({k: v.astype('float32') for k, v in add.items()})
X = W.long_frame(P); X = X[X.d >= '2020-01-01']; isr = (X.d < W.IS_END).values
out = [f'population IS {isr.sum()} OOS {(~isr).sum()}; IB fee known on {(~X.fee_na.astype(bool)).mean():.0%} of name-days '
       f'(IS {(~X.fee_na[isr].astype(bool)).mean():.0%}, OOS {(~X.fee_na[~isr].astype(bool)).mean():.0%})',
       'IS medians y=1 / y=0: ' + ', '.join(f'{k} {X.loc[isr & (X.y == 1), k].median():+.3f}/{X.loc[isr & (X.y == 0), k].median():+.3f}' for k in BOR[:5])]
panels = {}
for name, F in (('base', BASE), ('+borrow', BASE + BOR), ('borrow only + price', BOR + ['lpx', 'brk', 'ret5', 'lrv'])):
    W.FEATS = F; M = W.fit(X, isr); s = W.score_long(X, M); SP = W.score_panel(P, M)
    out.append(f'\n== {name}: coef ' + ', '.join(f'{k} {w:+.2f}' for k, w in zip(F, M['w'][1:])))
    out.append(f'  AUC IS {W.auc(s[isr], X.y.values[isr]):.3f} OOS {W.auc(s[~isr], X.y.values[~isr]):.3f}')
    for q in (.001, .005, .02):
        A = (SP >= np.quantile(s[isr], 1 - q)) & P['pop']; panels[(name, q)] = A
        for lab, lo, hi in (('IS', '2020-01-01', W.IS_END), ('OOS', W.IS_END, '2099')):
            out.append(W.fmt(f'  top {q:.1%} {lab}', W.evaluate(P, A, lo, hi)))
# simple fee rule: high SI & fee >= X% & fee up over 5 sessions
for f in (20, 50, 100):
    rule = P['pop'] & (FEE >= f) & (add['fch5'] > 0)
    out.append(f'\n== rule high SI & fee >= {f}% & fee rising 5 sessions')
    for lab, lo, hi in (('IS', '2020-01-01', W.IS_END), ('OOS', W.IS_END, '2099')): out.append(W.fmt(f'  rule {lab}', W.evaluate(P, rule, lo, hi)))

def at(Pn, t, d):
    return float(Pn.at[d, t]) if t in Pn.columns and d in Pn.index else np.nan
# (a) call spreads on the top-0.5% alarms (base model) split by fee at the alarm
R = pd.read_csv('engine/reports/short_squeeze_warn_rows.csv', parse_dates=['d']); R = R[R.kind == 'alarm'].copy()
R['fee'] = [at(FEE, t, d) for t, d in zip(R.t, R.d)]; R['oos'] = R.d >= W.IS_END
out.append(f'\n== (a) top-0.5% alarms (base fit) by IB fee the day before; y = squeeze within 10 sessions; IB fee known {R.fee.notna().mean():.0%}')
for lab, g in (('IS', R[~R.oos]), ('OOS', R[R.oos])):
    for b, m in (('fee <10%', g.fee < 10), ('fee 10-50%', (g.fee >= 10) & (g.fee < 50)), ('fee >=50%', g.fee >= 50), ('fee n/a', g.fee.isna())):
        h = g[m]; o = h.opt.dropna()
        out.append(f'  {lab} {b:10s} alarms {len(h):3d} squeeze {h.y.mean() if len(h) else np.nan:5.1%} | call spreads n {len(o):3d} '
                   f'win {(o > 0).mean() if len(o) else np.nan:4.0%} median {o.median() * 100 if len(o) else np.nan:+5.0f}% doubled {(o >= 1).mean() if len(o) else np.nan:4.0%}')
# (b) Reg SHO short lead: does a high fee flag the losers?
E = pd.read_csv('engine/reports/regsho_threshold_breakout_rows.csv', parse_dates=['d'])
E = E[(E.kind == 'treated') & (E.d >= '2020-01-01')].dropna(subset=['r20']).copy(); E['short'] = -E.r20; E['oos'] = E.d >= W.IS_END
E['fee'] = [at(FEE, t, d) for t, d in zip(E.t, E.d)]; E['av'] = [at(AV, t, d) for t, d in zip(E.t, E.d)]
out.append(f'\n== (b) Reg SHO short 20 sessions (no borrow cost) by IB fee the day before the join; IB fee known {E.fee.notna().mean():.0%}, '
           f'available 0 {(E.av == 0).mean():.0%}')
for lab, g in (('all', E), ('IS', E[~E.oos]), ('OOS', E[E.oos])):
    for b, m in (('fee <10%', g.fee < 10), ('fee 10-50%', (g.fee >= 10) & (g.fee < 50)), ('fee >=50%', g.fee >= 50), ('fee n/a', g.fee.isna())):
        h = g.short[m]
        out.append(f'  {lab:3s} {b:10s} n {len(h):3d} median {h.median() * 100:+6.1f}% win {(h > 0).mean():4.0%} loss<=-25% {(h <= -.25).mean():4.0%} '
                   f'loss<=-50% {(h <= -.5).mean():4.0%}')
w = E.nsmallest(8, 'short')
out.append('  worst 8: ' + '; '.join(f'{x.t} {x.d.date()} {x.short:+.0%} fee {x.fee:.0f}% avail {x.av:.0f}' for x in w.itertuples()))
print('\n'.join(out)); open(OUT + '.txt', 'w').write('\n'.join(out) + '\n')
