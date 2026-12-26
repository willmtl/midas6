"""New ideas 15 and 16 (engine/reports/new_ideas_2026-12-26.md), 2026-12-26: option-implied signals from the 15:50 QQQ strip
(chain_1550) as timing for the stack inside the main strategy (mix_sweep, unlevered).
Each day: expiry with DTE nearest 30 (20-45), forward from put-call parity at the strike with min |C - P| (mids), OTM puts below
and OTM calls above the forward (bid > 0, mid), trapezoid integrals over strikes.
15 Bakshi-Kapadia-Madan risk-neutral skewness and kurtosis. Signal sampled on the week's last day, used the next week
   (weekly sizing, fewer resizes). Screen: stack next-5-day P&L by tercile (IS cut-offs). The idea's 0.5/1/1.5 sizing needs
   margin, so the unlevered version: the worst IS tercile (lowest IS median) -> stack 0.5 or 0 (rest in bills), others 1.
16 Martin SVIX lower bound on 30-day expected excess return, LB = 2 / F^2 * integral of OTM prices dK, annualised.
   High LB (top IS tercile, or above its trailing 252d median) -> QQQ shares overlay that takes its weight from the stack.
   Screen: QQQ next-20-day return by tercile.
All signals known the day before (15:50 quote on day t used from t+1). Gate cost 20 bp per unit of stack change (2 bp check)."""
exec(open('engine/experiments/ideas100b/mixh.py').read())
import puts as P
trap = getattr(np, "trapezoid", None) or np.trapz

ch = P.load('QQQ', 'chain_1550')
ch['date'] = pd.to_datetime(ch.date).dt.normalize(); ch['expiration'] = pd.to_datetime(ch.expiration).dt.normalize()
ch['dte'] = (ch.expiration - ch.date).dt.days; ch = ch[(ch.dte >= 20) & (ch.dte <= 45)]
ch = ch.assign(dd=(ch.dte - 30).abs()); ch = ch[ch.dd == ch.groupby('date').dd.transform('min')]
ch = ch[ch.expiration == ch.groupby('date').expiration.transform('min')]
ch['mid'] = (ch.bid + ch.ask) / 2
rf = (bill * 252).reindex(ix.union(ch.date.unique())).ffill().fillna(0)
rows = []
for d, g in ch.groupby('date'):
    pv_ = g.pivot_table(index='strike', columns='right', values='mid', aggfunc='first').dropna()
    bd = g.pivot_table(index='strike', columns='right', values='bid', aggfunc='first').reindex(pv_.index)
    if len(pv_) < 10 or 'C' not in pv_ or 'P' not in pv_: continue
    T = g.dte.iloc[0] / 365; r = rf.get(d, 0.); er = np.exp(r * T)
    k0 = (pv_.C - pv_.P).abs().idxmin(); F = k0 + (pv_.C[k0] - pv_.P[k0]) * er; S0 = F / er
    K = pv_.index.values
    otm = np.where(K < F, pv_.P.values, pv_.C.values); ob = np.where(K < F, bd.P.values, bd.C.values)
    m = ob > 0
    if m.sum() < 8 or (K[m] < F).sum() < 3 or (K[m] > F).sum() < 3: continue
    K, Q = K[m], otm[m]; x = np.log(K / S0)
    V = trap(2 * (1 - x) / K ** 2 * Q * (K > S0) + 2 * (1 - x) / K ** 2 * Q * (K <= S0), K)   # same kernel both sides
    W = trap((6 * x - 3 * x ** 2) / K ** 2 * Q, K)
    X = trap((12 * x ** 2 - 4 * x ** 3) / K ** 2 * Q, K)
    mu = er - 1 - er * V / 2 - er * W / 6 - er * X / 24
    var = er * V - mu ** 2
    if var <= 0: continue
    sk = (er * W - 3 * mu * er * V + 2 * mu ** 3) / var ** 1.5
    ku = (er * X - 4 * mu * er * W + 6 * er * mu ** 2 * V - 3 * mu ** 4) / var ** 2
    lb = 2 / F ** 2 * trap(Q, K) / T
    rows.append((d, sk, ku, lb, np.sqrt(var / T), m.sum()))
M = pd.DataFrame(rows, columns=['date', 'skew', 'kurt', 'svix_lb', 'vol', 'n']).set_index('date')
print(f"moments: {len(M)} days {M.index[0].date()}..{M.index[-1].date()}, strikes median {M.n.median():.0f}")
print(M.describe().round(4).to_string())
print("corr:\n" + M[['skew', 'kurt', 'svix_lb', 'vol']].corr().round(2).to_string())

wkend = pd.Series(ix, ix).groupby(ix.to_period('W')).transform('max') == ix   # last trading day of each week
def weekly(s):                                                       # value on the week's last day, used all next week
    s = f(s); return s.where(wkend).ffill().shift(1)
w0 = main()
qq = P.px('QQQ').pct_change().reindex(ix).fillna(0)

print("\n=== 15: risk-neutral skewness / kurtosis gate (weekly) ===")
for nm, roll in (('skew', None), ('kurt', None), ('skew', 252), ('kurt', 252)):
    s = weekly(M[nm]); tag = f"{nm}" + (f" trailing-{roll}d rank" if roll else " IS cut-offs"); t = fwd(tag, s, roll=roll)
    med = pd.Series(G0[::-1].rolling(5).sum()[::-1][IS]).groupby(t[IS]).median()
    bad = med.idxmin(); print(f"  worst IS tercile (median): T{int(bad) + 1}")
    for lvl in ((.5, 0.) if not roll else (.5,)):
        gate(f"15 {tag}: worst tercile T{int(bad) + 1} -> stack {lvl:.0%}", pd.Series(np.where(t == bad, lvl, 1.), ix))
# daily (unsmoothed) check for skew, best version only
s = pv(M["skew"]); t = fwd('skew daily', s)
med = pd.Series(G0[::-1].rolling(5).sum()[::-1][IS]).groupby(t[IS]).median(); bad = med.idxmin()
gate(f"15 skew daily: worst tercile T{int(bad) + 1} -> stack 50%", pd.Series(np.where(t == bad, .5, 1.), ix))

print("\n=== 16: SVIX lower bound -> QQQ shares overlay ===")
lb = pv(M.svix_lb).where(lambda v: v > 0)
fwd('SVIX LB vs QQQ', lb, r=qq, h=20)
fwd('SVIX LB vs stack', lb, h=5)
hi_is = lb[IS].quantile(2 / 3)
a1 = (lb > hi_is).astype(float)
a2 = (lb > lb.rolling(252, min_periods=120).median()).astype(float)
print(f"  active: top IS tercile {a1[ix >= '2020-04'].mean():.0%}, above 252d median {a2[ix >= '2020-04'].mean():.0%} of days")
overlay("MAIN + QQQ shares when SVIX LB top tercile", {'qqq svix hi': (qq, a1)})
overlay("MAIN + QQQ shares when SVIX LB > 252d median", {'qqq svix med': (qq, a2)})
overlay("MAIN + QQQ shares every day (control)", {'qqq always': (qq, pd.Series(1., ix))})
# the idea as written: the stack's slice itself moves to QQQ shares while the bound is high (stack -> shares swap)
qx = qq - bill
for nm, a in (('top IS tercile', a1), ('> 252d median', a2)):
    for k in (.5, 1.):
        gate(f"16 SVIX LB {nm}: {k:.0%} of stack -> QQQ shares", 1 - k * a, alt=qx)
