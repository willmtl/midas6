"""New idea 8 (engine/reports/new_ideas_2026-12-26.md): call-skew-picked bull call deltas, 2026-12-26.
Same machinery as the base bull call (_bc.py: Fridays, QQQ above its 50-day mean, expiry nearest 30 DTE, 5% of equity
debit, held to expiry). At entry: skew = IV of the 0.25-delta call minus IV of the 0.50-delta call (same expiry).
Skew above its expanding median (only past entries' values) -> the 0.25 wing is rich, sell it: 0.50/0.25; else
0.40/0.15. Controls: fixed 0.50/0.25, fixed 0.40/0.15, and the reverse rule."""
import sys; sys.path.insert(0, 'engine/experiments/ideas100b')
from _bc import *

def skew(d, e):
    g = QC[d]; a, b = by_delta(g, e, 'C', .50, .01), by_delta(g, e, 'C', .25, .01)
    return np.nan if a is None or b is None else b.iv - a.iv

# expanding median of skew over all Fridays (known before d)
SK = {}
for d in DAYS:
    if d.weekday() == 4:
        e = nearest_exp(QC[d], d, 30, 21, 40)
        if e is not None: SK[d] = skew(d, e)
SK = pd.Series(SK).dropna(); MED = SK.expanding(20).median().shift(1)
say(f'Fridays with a skew reading: {len(SK)}; skew (25d call IV - 50d call IV) median {SK.median()*100:.2f} vol pts, '
    f'p10 {SK.quantile(.1)*100:.2f} p90 {SK.quantile(.9)*100:.2f}')
PICK = []
def picked(reverse=False):
    def f(B, d, eq):
        e = nearest_exp(QC[d], d, 30, 21, 40)
        if e is None or d not in MED.index or np.isnan(MED[d]): return None
        rich = SK[d] > MED[d]
        if reverse: rich = not rich
        dl, ds = (.50, .25) if rich else (.40, .15)
        p = open_spread(B, d, e, dl, ds, .05 * eq)
        if p is not None and not reverse: PICK.append((d, rich))
        return p
    return f

R = {}
R['fixed 0.50/0.25'] = run(bull(.50, .25))[0]
R['fixed 0.40/0.15'] = run(bull(.40, .15))[0]
R['skew pick (sell the richer wing)'] = run(picked())[0]
R['reverse pick (control)'] = run(picked(True))[0]
for k, v in R.items(): show(k, v)
p = pd.DataFrame(PICK, columns=['d', 'rich']).set_index('d').rich
say(f'  skew pick chose 0.50/0.25 on {p.mean()*100:.0f}% of entries (n {len(p)})')
for k in ('fixed 0.50/0.25', 'skew pick (sell the richer wing)'): gapups(R[k], k)
save('ideas100b_08_skewpick', 'New idea 8: call-skew-picked bull call deltas (2026-12-26)', 'VERDICT')
