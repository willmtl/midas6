# SPX AM- vs PM-settled overnight protection (list 8 #1). Each monthly expiration (3rd Friday) 2020-26: buy the same put
# spread at Thursday 15:50 (ThetaData NBBO, long at the ask, short at the bid) on SPX (AM-settled at Friday's SOQ) and
# SPXW (PM-settled at Friday's close). Strikes: the common listed strike nearest spot x (1 - a), short x (1 - b).
# Settlement: PM = ^GSPC Friday close; AM = SOQ proxy = ^GSPC Thursday close x SPY adjusted Friday open / Thursday close
# (no SOQ history here; error a few bp). Basket loss = SPY and QQQ Thursday close -> Friday open (overnight) and -> Friday
# close (full Friday). Fetch: `timeout 3h env THREADS=1 python -m engine.experiments.spx_am_pm` (serial, cached).
# Output: engine/reports/spx_am_pm.txt, rows in engine/reports/spx_am_pm_rows.csv
import datetime as dt, numpy as np, pandas as pd
import engine.data as D
from engine.experiments._list8 import gspc
X = gspc(); spy, qqq = (D.bars(t, start='2019-06-01') for t in ('SPY', 'QQQ'))
def q(sym, thu, fri):
    def f():
        x = D._theta_call(lambda c: c.option_history_quote(symbol=sym, expiration=fri.date(), date=thu.date(), interval='1m',
                                                         start_time='15:50:00', end_time='15:50:00'), f'spx_am_pm {sym} {thu.date()}')
        return pd.DataFrame(columns=['strike', 'right', 'bid', 'ask']) if x is None else D._chain_frame(x)[['strike', 'right', 'bid', 'ask']]
    x = D._cached(f'chain_evt/spx_am_pm/{sym}_{thu:%Y%m%d}', f)
    return x[x.right == 'P'].groupby('strike')[['bid', 'ask']].last()
rows = []
for m in pd.period_range('2020-01', '2026-12', freq='M'):
    fri = pd.date_range(m.start_time, m.end_time, freq='WOM-3FRI')[0]
    if fri not in spy.index or fri not in X.index: continue   # holiday expiry (moved to Thursday): skip
    thu = spy.index[spy.index.get_loc(fri) - 1]
    if thu not in X.index: continue
    am, pm = q('SPX', thu, fri), q('SPXW', thu, fri)
    am, pm = am[(am.ask > 0) & (am.bid > 0)], pm[(pm.ask > 0) & (pm.bid > 0)]
    ks = am.index.intersection(pm.index)
    if len(ks) < 5: print('no quotes', fri.date(), len(am), len(pm), flush=True); continue
    s = X.close[thu]
    soq = s * spy.adj_open[fri] / spy.adj_close[thu]; pmv = X.close[fri]
    r = dict(fri=fri, s=s, soq=soq / s - 1, pm=pmv / s - 1, spy_on=spy.adj_open[fri] / spy.adj_close[thu] - 1,
             spy_fd=spy.adj_close[fri] / spy.adj_close[thu] - 1, qqq_on=qqq.adj_open[fri] / qqq.adj_close[thu] - 1,
             qqq_fd=qqq.adj_close[fri] / qqq.adj_close[thu] - 1)
    for nm, a, b in (('atm3', 0, .03), ('m1m4', .01, .04)):
        k1 = ks[np.abs(ks - s * (1 - a)).argmin()]; k2 = ks[np.abs(ks - s * (1 - b)).argmin()]
        if k2 >= k1: continue
        for lab, Q, v in (('am', am, soq), ('pm', pm, pmv)):
            cost = Q.ask[k1] - Q.bid[k2]
            pay = max(k1 - v, 0) - max(k2 - v, 0)
            r[f'{nm}_{lab}_cost'] = cost / s; r[f'{nm}_{lab}_pay'] = pay / s; r[f'{nm}_{lab}_pnl'] = (pay - cost) / s
            r[f'{nm}_{lab}_half'] = (Q.ask[k1] - Q.bid[k1] + Q.ask[k2] - Q.bid[k2]) / 2 / s
    rows.append(r)
R = pd.DataFrame(rows); R.to_csv('engine/reports/spx_am_pm_rows.csv', index=False)
bad_on, bad_fd = R.spy_on < -.005, R.spy_fd < -.01
out = [f'{len(R)} monthly expirations {R.fri.iloc[0].date()}..{R.fri.iloc[-1].date()}; % of spot per spread; IS 2020-23 / OOS 2024+',
       f'SOQ proxy vs Friday close: median |gap| {(R.soq - R.pm).abs().median() * 100:.2f}%; SPY overnight < -0.5%: {bad_on.sum()} Fridays, full Friday < -1%: {bad_fd.sum()}']
for nm, lbl in (('atm3', 'ATM / -3%'), ('m1m4', '-1% / -4%')):
    out.append(f'\n== {lbl}')
    for lab in ('am', 'pm'):
        g, c = R[f'{nm}_{lab}_pnl'] * 100, R[f'{nm}_{lab}_pay'] * 100
        ok = g.notna(); g, c = g[ok], c[ok]
        oos = R.fri[ok] >= '2024'
        out.append(f'  {lab.upper()} n{len(g)} cost med {R[f"{nm}_{lab}_cost"].median() * 100:.3f} half-spread med {R[f"{nm}_{lab}_half"].median() * 100:.3f} | '
                   f'P&L sum {g.sum():+.2f} med {g.median():+.3f} IS {g[~oos].sum():+.2f} OOS {g[oos].sum():+.2f} best {g.max():+.2f} ex-best {g.sum() - g.max():+.2f} | '
                   f'pays with SPY overnight<-0.5% n{(bad_on & ok).sum()} {g[bad_on].sum():+.3f} | SPY full Fri<-1% n{(bad_fd & ok).sum()} {g[bad_fd].sum():+.3f} | '
                   f'corr(pay, -QQQ overnight) {c.corr(-R.qqq_on[ok]):+.2f} corr(pay, -QQQ full Fri) {c.corr(-R.qqq_fd[ok]):+.2f}')
    d = (R[f'{nm}_pm_pnl'] - R[f'{nm}_am_pnl']).dropna() * 100
    out.append(f'  PM - AM P&L: sum {d.sum():+.2f} med {d.median():+.3f} IS {d[R.fri[d.index] < "2024"].sum():+.2f} OOS {d[R.fri[d.index] >= "2024"].sum():+.2f} | '
               f'on full-Fri<-1% days {d[bad_fd[d.index]].sum():+.2f}, on overnight<-0.5% days {d[bad_on[d.index]].sum():+.2f}')
    for i in d.abs().nlargest(4).index:
        x = R.loc[i]
        out.append(f'    {x.fri.date()} SOQ {x.soq * 100:+.2f}% PM close {x.pm * 100:+.2f}% | AM {x[f"{nm}_am_pnl"] * 100:+.3f} PM {x[f"{nm}_pm_pnl"] * 100:+.3f}')
print('\n'.join(out)); open('engine/reports/spx_am_pm.txt', 'w').write('\n'.join(out) + '\n')
