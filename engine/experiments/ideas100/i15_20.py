"""Ideas 15-20 of the 100-ideas batch (portfolio construction), 2026-12-25.
Legs: wheel = 'wheel alone' equity, overlay = stack daily return minus wheel daily return (calendars + put spreads,
same capital base). Weights move daily on lagged info; 0.2% per unit of exposure change."""
import sys; sys.path.insert(0, 'engine/experiments/ideas100')
from h import *
E = pd.read_csv(C + 'stack_equity.csv', index_col=0, parse_dates=True)
RW = E['wheel alone'].pct_change().reindex(IDX).fillna(0); RO = RS - RW

def mix(nm, wo, ww=1.0, cost=.002):
    """wo / ww: overlay / wheel weights, known at the previous close."""
    wo = wo.reindex(IDX).fillna(1); ww = pd.Series(ww, IDX) if np.isscalar(ww) else ww.reindex(IDX).fillna(1)
    x = ww + 0 * wo
    r = ww * RW + wo * RO + (1 - ww) * TB - (ww - 1).clip(lower=0) * .015 / 252 - (wo.diff().abs() + ww.diff().abs()).fillna(0) * cost
    return row(nm, r)

head('15-18 legs'); base(); row('wheel alone', RW); row('overlay alone (on cash)', RO + TB)
v = lambda r, n=60: r.rolling(n).std().shift(1)
for n in (20, 60, 120):                                           # 15: inverse-vol (2-leg HRP = inverse-variance) on overlay, mean 1
    k = (v(RW, n) / v(RO, n)); k = (k / k.expanding(250).mean()).clip(0, 2)
    mix(f'15 inverse-vol overlay weight {n}d', k)
    k2 = (v(RW, n) / v(RO, n)) ** 2; k2 = (k2 / k2.expanding(250).mean()).clip(0, 2)
    mix(f'15 inverse-variance overlay weight {n}d', k2)
tv = RS.rolling(60).std().shift(1); k = (RS.std() / tv).clip(.5, 1.5); mix('15b whole-stack vol target 60d (0.5-1.5)', k, k)
for m in (3, 4, 5):                                               # 16: CPPI on the whole stack, floor 85% HWM
    eq, hw, x, out = 1.0, 1.0, 1.0, []
    for d in IDX:
        r = x * RS[d] + (1 - x) * TB[d] - max(x - 1, 0) * .015 / 252
        out.append(r); eq *= 1 + r; hw = max(hw, eq)
        nx = min(1.0, max(0.0, m * (eq - .85 * hw) / eq)); out[-1] = r - abs(nx - x) * .002; x = nx
    row(f'16 CPPI floor 85% HWM m{m}', pd.Series(out, IDX))
for n in (20, 50, 100):                                           # 17: overlay on while its equity > n-day mean
    eo = (1 + RO).cumprod(); on = (eo > eo.rolling(n).mean()).astype(float).shift(1)
    mix(f'17 overlay equity > {n}d mean', on); mix(f'17 overlay equity > {n}d mean, else half', .5 + .5 * on)
WO = (1 + RO).resample('W-FRI').prod() - 1                          # 18: weekly losing-streak pause
for N in (2, 3, 4):
    on, st_, cnt = [], 1, 0
    for w in WO:
        on.append(st_)
        cnt = cnt + 1 if w < 0 else 0
        if st_ and cnt >= N: st_ = 0
        elif not st_ and w > 0: st_ = 1
    on = pd.Series(on, WO.index)
    sk = WO[on == 0]; OUT.append(f'  18 N{N}: weeks paused {len(sk)}, of which winning {int((sk > 0).sum())} losing {int((sk < 0).sum())}, paused-week sum {sk.sum()*100:.1f}%')
    print(OUT[-1]); mix(f'18 overlay pause after {N} losing weeks', on.reindex(IDX, method='ffill').shift(1).fillna(1))
head('20 tolerance bands: stack 70% + GLD 30% (long-only diversifier)')
G = px('GLD').pct_change().reindex(IDX).fillna(0)
for nm, rule in (('monthly calendar', 'M'), ('band 20% drift', .2), ('band 25% drift', .25), ('never', None)):
    w, out, to = .7, [], 0
    for i, d in enumerate(IDX):
        r = w * RS[d] + (1 - w) * G[d]; out.append(r)
        w = w * (1 + RS[d]) / (1 + r)
        reb = (rule == 'M' and (i + 1 == len(IDX) or IDX[i + 1].month != d.month)) or (isinstance(rule, float) and abs(w - .7) / .7 > rule)
        if reb: to += abs(w - .7); out[-1] -= abs(w - .7) * .0005; w = .7
    row(f'20 {nm} (turnover {to:.2f}/{len(IDX)/252:.1f}y)', pd.Series(out, IDX))
exec(open('engine/experiments/ideas100/i16b.py').read())
save('ideas100_15_20', 'Ideas 15-20: portfolio construction across stack legs', open('/tmp/v.txt').read() if __import__('os').path.exists('/tmp/v.txt') else 'VERDICT')
