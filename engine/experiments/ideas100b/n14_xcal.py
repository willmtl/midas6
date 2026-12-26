"""New idea 14 (engine/reports/new_ideas_2026-12-26.md): cross-underlying double calendar, 2026-12-26.
Base (live weekly double calendar): each Friday at 15:50, on QQQ, the 0.15-delta put and 0.15-delta call in the expiry
nearest 7 DTE are sold at the bid and the same strikes bought at the ask in the expiry nearest 30 DTE (21-40). Closed on
the short expiry: shorts settle at intrinsic on the 16:00 close, longs sold at the 15:50 bid of that day.
Variant: same QQQ short legs; long legs on SPY instead (expiry nearest the QQQ long expiry, strikes at the same |delta|
as the base's QQQ long legs), beta-scaled: SPY options per QQQ option = beta x S_QQQ / S_SPY (60-day daily beta, known at
entry). Sizing for both: debit = 3% of equity per cycle (return = 0.03 x P&L / debit); idle weeks 0.
Tech-only selloff weeks: QQQ return over the cycle minus SPY return < -2%."""
import sys; sys.path.insert(0, 'engine/experiments/ideas100b')
from _lib import *
QQ = byday(chain('QQQ', dmax=45, lo=.85, hi=1.15, wd=[0, 1, 2, 3, 4]))
SP = byday(chain('SPY', dmax=45, lo=.85, hi=1.15, wd=[0, 1, 2, 3, 4]))
aq, asp = px('QQQ'), px('SPY'); aq.index = pd.to_datetime(aq.index); asp.index = pd.to_datetime(asp.index)
rq, rs = aq.pct_change(), asp.pct_change()
beta = (rq.rolling(60).cov(rs) / rs.rolling(60).var())
fri = [d for d in sorted(QQ) if d.weekday() == 4 and d in SP]
say(f'Fridays with QQQ and SPY 15:50 chains: {len(fri)} ({fri[0].date()} .. {fri[-1].date()}); beta median {beta.median():.2f}')

def leg(Q, d, ex, K, r, side):
    """fill price: side +1 buy (ask), -1 sell (bid); None if missing."""
    q = quote(Q, d, ex, K, r)
    if q is None: return None
    return float(q.ask if side > 0 else q.bid)

rows = []
for d in fri:
    g = QQ[d]
    e1 = nearest_exp(g, d, 7, 5, 9); e2 = nearest_exp(g, d, 30, 21, 40)
    if e1 is None or e2 is None: continue
    ST = settle('QQQ', d, e1)
    if np.isnan(ST): continue
    xd = e1 if e1 in QQ else None                                      # exit quote day (short expiry)
    if xd is None or xd not in SP: continue
    sp, sc = by_delta(g, e1, 'P', .15, .01), by_delta(g, e1, 'C', .15, .01)
    if sp is None or sc is None: continue
    S = sp.S; r = dict(d=d, e1=e1)
    # base: QQQ longs, same strikes
    cred = sp.bid + sc.bid
    lp, lc = leg(QQ, d, e2, sp.name, 'P', 1), leg(QQ, d, e2, sc.name, 'C', 1)
    xp, xc = leg(QQ, xd, e2, sp.name, 'P', -1), leg(QQ, xd, e2, sc.name, 'C', -1)
    shortpay = max(sp.name - ST, 0) + max(ST - sc.name, 0)
    if None not in (lp, lc, xp, xc):
        deb = lp + lc - cred
        if deb > 0: r.update(b_deb=deb / S, b_pl=(xp + xc - lp - lc + cred - shortpay) / S, b_ret=(xp + xc - lp - lc + cred - shortpay) / deb)
    # variant: SPY longs at the short legs' |delta|, beta-scaled
    h = SP[d]; f2 = nearest_exp(h, d, (e2 - d).days, 21, 40); b = beta.asof(d)
    if f2 is not None and not np.isnan(b):
        qp, qc = quote(QQ, d, e2, sp.name, 'P'), quote(QQ, d, e2, sc.name, 'C')   # QQQ long legs' delta
        yp = by_delta(h, f2, 'P', abs(qp.delta), .01) if qp is not None and qp.delta == qp.delta else None
        yc = by_delta(h, f2, 'C', abs(qc.delta), .01) if qc is not None and qc.delta == qc.delta else None
        if yp is not None and yc is not None:
            n = b * S / yp.S
            zp, zc = leg(SP, xd, f2, yp.name, 'P', -1), leg(SP, xd, f2, yc.name, 'C', -1)
            if None not in (zp, zc):
                deb = n * (yp.ask + yc.ask) - cred
                pl = n * (zp + zc - yp.ask - yc.ask) + cred - shortpay
                r.update(x_deb=deb / S, x_pl=pl / S, x_ret=pl / deb if deb > 0 else np.nan,
                         x_ivgap=(sp.iv + sc.iv) / (yp.iv + yc.iv) - 1)
    r['qret'] = ST / S - 1; r['sret'] = settle('SPY', d, e1) / spot('SPY', d) - 1
    rows.append(r)
X = pd.DataFrame(rows).set_index('d')
X = X.dropna(subset=['b_ret', 'x_ret'])
say(f'cycles with both versions: {len(X)}')
wkof = X.e1 + pd.to_timedelta((4 - X.e1.dt.weekday) % 7, 'D')
grid = pd.date_range(X.index[0], wkof.max(), freq='W-FRI')
def wk(col):
    s = pd.Series((0.03 * X[col]).values, wkof.values).groupby(level=0).sum()
    return s.reindex(grid).fillna(0)
B = show('base: QQQ double calendar 0.15d 7/30 DTE', wk('b_ret'))
V = show('cross: QQQ shorts, SPY longs beta-scaled', wk('x_ret'))
for c, nm in (('b', 'base'), ('x', 'cross')):
    say(f"  {nm:5s}: debit median {X[c+'_deb'].median()*1e4:6.1f} bp of spot | cycle P&L/debit median {X[c+'_ret'].median()*100:6.1f}% "
        f"p10 {X[c+'_ret'].quantile(.1)*100:6.1f}% p90 {X[c+'_ret'].quantile(.9)*100:6.1f}% worst {X[c+'_ret'].min()*100:6.1f}% | "
        f"P&L bp of spot median {X[c+'_pl'].median()*1e4:6.1f} worst {X[c+'_pl'].min()*1e4:7.1f}")
say(f"  QQQ short IV / SPY long IV - 1 (same delta): median {X.x_ivgap.median()*100:5.1f}%")
tech = (X.qret - X.sret) < -.02
say(f"tech-only selloff cycles (QQQ - SPY < -2%): n {tech.sum()}")
for c, nm in (('b', 'base'), ('x', 'cross')):
    say(f"  {nm:5s}: P&L/debit median {X.loc[tech, c+'_ret'].median()*100:6.1f}% worst {X.loc[tech, c+'_ret'].min()*100:6.1f}% sum {X.loc[tech, c+'_ret'].sum()*100:7.1f}%")
for nm, m in (('QQQ beats SPY by >2%', (X.qret - X.sret) > .02), ('|QQQ-SPY| <= 2%', (X.qret - X.sret).abs() <= .02)):
    say(f"{nm}: n {m.sum()} | base median {X.loc[m, 'b_ret'].median()*100:6.1f}% sum {X.loc[m, 'b_ret'].sum()*100:7.1f}% | "
        f"cross median {X.loc[m, 'x_ret'].median()*100:6.1f}% sum {X.loc[m, 'x_ret'].sum()*100:7.1f}%")
# gate: cross only when QQQ short IV is rich vs SPY by more than its IS median
thr = X.x_ivgap[:'2023'].median()
X['g_ret'] = X.x_ret.where(X.x_ivgap > thr, X.b_ret)
show(f'gate: cross when QQQ/SPY IV gap > IS median {thr*100:.1f}%', wk('g_ret'))
save('ideas100b_14_xcal', 'New idea 14: cross-underlying double calendar (QQQ shorts, SPY longs) (2026-12-26)', 'VERDICT')
