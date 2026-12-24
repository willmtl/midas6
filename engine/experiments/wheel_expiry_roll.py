"""Why the wheel fell from 1.77 to 1.55 Sharpe after main's fquote fix (eb7228d), 2026-12-22 (user: "how can we fix and make
better"). Base wheel of wheel_leads_combo.py: current code / fquote reverted to quote (old: no fill on expiry day, so a roll
whose buy-back lands on expiry day was skipped) / current + roll_if: don't roll a put that expires next session.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/wheel_expiry_roll.py"""
import os
import engine.experiments.wheel as W
exec('\n'.join(open('engine/experiments/wheel_leads_combo.py').read().splitlines()[:26]))
nxt = dict(zip(sess[:-1], sess[1:]))
def row(nm, e):
    out = [nm.ljust(34)]
    for p in (slice(None), IS, OOS, slice('2020-12-31', None)):   # 2021+ from the 2020 year-end close
        s = stats(e[p]); out.append(f"{s['cagr'] * 100:6.2f}/{s['max_dd'] * 100:6.2f}/{s['sharpe']:.2f}")
    return '  '.join(out)
out = ['variant                            all CAGR/DD/Sharpe    IS                    OOS                   2021+']
r0 = run(); out.append(row('current (fquote)', r0[0]))
skip = lambda d, sh, s: nxt.get(d) != sh['exp_s']
r2 = run(roll_if=skip); out.append(row('current + no roll day before expiry', r2[0]))
fq, W.fquote = W.fquote, lambda t, bt, d, sh: W.quote(t, bt, d, sh)
r1 = run(); out.append(row('fquote reverted (old)', r1[0]))
W.fquote = fq
for nm, r in (('current', r0), ('no roll day before expiry', r2), ('old', r1)):
    out.append(f"{nm}: rolls {sum(1 for l in r[1] if l[1] == 'rolled')}, assigned {sum(1 for l in r[1] if l[1] == 'assigned')}")
_tmp = str('engine/reports/wheel_expiry_roll.txt') + ".tmp"
open(_tmp, 'w').write('\n'.join(out) + '\n')
os.replace(_tmp, 'engine/reports/wheel_expiry_roll.txt')
print('\n'.join(out))
# where the gap comes from: daily return gap, the rule minus current
g = (r2[0].pct_change() - r0[0].pct_change()).fillna(0)
top = g.abs().sort_values(ascending=False)
out2 = [f"daily return gap rule - current: sum {g.sum() * 100:.1f} pts, days != 0: {(g.abs() > 1e-9).sum()}, top 5 days "
        + ', '.join(f'{d:%Y-%m-%d} {g[d] * 100:+.2f}' for d in top.index[:5]) + f"; top 5 share {g[top.index[:5]].sum() / g.sum():.0%}",
        'by year: ' + ', '.join(f'{y} {v * 100:+.1f}' for y, v in g.groupby(g.index.year).sum().items())]
open('engine/reports/wheel_expiry_roll.txt', 'a').write('\n'.join(out2) + '\n')
print('\n'.join(out2))
