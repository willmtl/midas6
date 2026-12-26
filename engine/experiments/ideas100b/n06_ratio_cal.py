"""New idea 6 (engine/reports/new_ideas_2026-12-26.md): ratio put calendar as the crash hedge, 2026-12-26.
Friday grid, QQQ chain_1550 15:50 quotes, buy at the ask / sell at the bid, expiries settled at intrinsic on the 16:00
close, weekly marks at the mid. Hedge sized per $1 of QQQ notional (qty = 1 / spot at entry).
Base (live monthly put spread): buy the 2% OTM put, sell the 8% OTM put (strikes nearest those levels; the live rule is
in % of spot), expiry nearest 30 DTE (21-40); closed and re-struck after QQQ +3% from entry, take profit when worth 4x
the debit; otherwise held to expiry and reopened the next Friday.
Variant: every Friday sell one 0.20-delta put in the expiry nearest 7 DTE; hold two 0.10-delta puts in the expiry nearest
35 DTE (28-45), sold at the bid and replaced when 7 DTE or less remain.
Reported: weekly hedge P&L stream, yearly cost, crash windows, and each hedge on top of the stack (weekly)."""
import sys; sys.path.insert(0, 'engine/experiments/ideas100b')
from _lib import *
Q = byday(chain('QQQ', dmax=50, lo=.6, hi=1.05, wd=[4], rights='P'))
fri = sorted(Q)
say(f'Fridays with QQQ 15:50 puts: {len(fri)} ({fri[0].date()} .. {fri[-1].date()})')

def run_base():
    B = Book('QQQ', Q, 0.0); eq = {}; st = None                    # st: (S0, debit, ex)
    for d in fri:
        B.expire(d)
        if st and st[2] <= d: st = None
        g = Q[d]; S = spot('QQQ', d)
        if st:
            val = B.mark(d) - B.cash
            if S >= st[0] * 1.03 or val >= 4 * st[1]:
                B.close_all(d); st = None
        if st is None:
            e = nearest_exp(g, d, 30, 21, 40)
            if e is not None:
                x = g.loc[e].xs('P', level='right'); x = x[x.bid >= 0]
                k1 = x.index[np.abs(x.index - .98 * S).argmin()]; k2 = x.index[np.abs(x.index - .92 * S).argmin()]
                if k1 > k2:
                    q = 1 / S; c0 = B.cash
                    B.trade(d, e, k1, 'P', q, x.loc[k1]); B.trade(d, e, k2, 'P', -q, x.loc[k2])
                    st = (S, c0 - B.cash, e)
        eq[d] = B.mark(d)
    return pd.Series(eq), B

def run_var():
    B = Book('QQQ', Q, 0.0); eq = {}; lng = None
    for d in fri:
        B.expire(d)
        g = Q[d]; S = spot('QQQ', d)
        if lng is not None and (lng - d).days <= 7:
            B.close_all(d, lambda L: L[0] == lng and L[3] > 0); lng = None
        if lng is None:
            e = nearest_exp(g, d, 35, 28, 45); x = by_delta(g, e, 'P', .10, .01) if e is not None else None
            if x is not None:
                B.trade(d, e, x.name, 'P', 2 / S, x); lng = e
        e = nearest_exp(g, d, 7, 5, 9); x = by_delta(g, e, 'P', .20, .01) if e is not None else None
        if x is not None and lng is not None:
            B.trade(d, e, x.name, 'P', -1 / S, x)
        eq[d] = B.mark(d)
    return pd.Series(eq), B

eb, Bb = run_base(); ev, Bv = run_var()
wb, wv = eb.diff().dropna(), ev.diff().dropna()                      # P&L per $1 notional per week
say(f'quotes missing (intrinsic used): base {Bb.miss}, variant {Bv.miss}')
say('== hedge P&L per $1 QQQ notional, % (sum)')
yb, yv = wb.groupby(wb.index.year).sum() * 100, wv.groupby(wv.index.year).sum() * 100
say('  year    base put spread   ratio put calendar   QQQ')
cq, _ = close('QQQ')
for y in yb.index:
    qy = cq[str(y)]; say(f'  {y}   {yb[y]:8.2f}          {yv.get(y, np.nan):8.2f}           {(qy.iloc[-1] / qy.iloc[0] - 1) * 100:7.1f}')
say(f'  total  {yb.sum():8.2f}          {yv.sum():8.2f}')
for nm, a, b in (('2020-02-14..2020-04-03', '2020-02-14', '2020-04-03'), ('2022 (full year)', '2022-01-01', '2022-12-31'),
                 ('2022-01..06', '2022-01-01', '2022-06-30'), ('2025-02-21..2025-04-25', '2025-02-21', '2025-04-25'),
                 ('2024-07-12..2024-08-09', '2024-07-12', '2024-08-09')):
    qa, qb = cq.asof(pd.Timestamp(a)), cq.asof(pd.Timestamp(b))
    say(f'  {nm:24s} QQQ {(qb / qa - 1) * 100:6.1f}% | base {wb[a:b].sum() * 100:6.2f}% (best wk {wb[a:b].max() * 100:5.2f}) | '
        f'ratio cal {wv[a:b].sum() * 100:6.2f}% (best wk {wv[a:b].max() * 100:5.2f}, worst wk {wv[a:b].min() * 100:5.2f})')
qw = cq.reindex(cq.index.union(wb.index)).ffill().reindex(wb.index).pct_change()
for nm, m in (('QQQ down >5% weeks', qw < -.05), ('QQQ down 2-5% weeks', (qw < -.02) & (qw >= -.05)),
              ('QQQ up weeks', qw > 0), ('QQQ up >3% weeks', qw > .03)):
    say(f'  {nm:22s} n {m.sum():3d} | base median {wb[m].median() * 1e4:7.1f} bp sum {wb[m].sum() * 100:6.2f}% | '
        f'ratio cal median {wv[m].median() * 1e4:7.1f} bp sum {wv[m].sum() * 100:6.2f}% worst {wv[m].min() * 100:5.2f}%')
say('== on top of the stack (weekly; hedge on 1x stack equity; variant also scaled to the base\'s total cost)')
SW = stack_weekly(pd.DatetimeIndex(fri)).dropna()
k = yb.sum() / yv.sum() if yv.sum() < 0 else 1.0
show('stack alone', SW)
show('stack + base put spread', SW + wb.reindex(SW.index).fillna(0))
show('stack + ratio put calendar', SW + wv.reindex(SW.index).fillna(0))
show(f'stack + ratio put calendar x{k:.2f}', SW + k * wv.reindex(SW.index).fillna(0))
say('== hedge streams alone (weekly P&L per $1 notional)')
show('base put spread', wb); show('ratio put calendar', wv)
save('ideas100b_06_ratio_cal', 'New idea 6: ratio put calendar as the crash hedge (2026-12-26)', 'VERDICT')
