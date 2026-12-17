"""Double calendar with the missing-leg bias removed: dcal_weeks dropped a week when the long 30d leg had no quote on the
short leg's expiry (EOD chains prune deep-ITM legs on big moves). Kept here, long leg valued at intrinsic (lower bound).
Re-runs the wheel_all_leads stack with the fixed calendar."""
import inspect

s = open('engine/experiments/wheel_all_leads.py').read()
exec(s.split('dc = dcal_weeks')[0])          # wheel + held spread first (batch6 import order matters)
import engine.experiments.wheel_ideas_batch6 as B6

old = "            if q is None:\n                break\n"
new = "            if q is None:\n                iv = max(sg * (S1 - K), 0); q = (iv, iv); MISS.append((d, side))\n"
src = inspect.getsource(B6.dcal_weeks)
assert old in src
B6.MISS = []
exec(src.replace(old, new), B6.__dict__)
dcal_weeks = B6.dcal_weeks

exec('dc = dcal_weeks' + s.split('dc = dcal_weeks')[1].split('cpi = trades')[0])
miss = sorted({d for d, _ in B6.MISS})
r0 = dcal_ret(dc, 0.0)
print(f"weeks {len(dc)}, with a missing long leg {len(miss)}; their mean return on debit {r0[miss].mean():+.1%} vs rest {r0.drop(miss).mean():+.1%}")
print("missing weeks:", ' '.join(f"{d.date()} {r0[d]:+.0%}" for d in miss))
for phi in (0.0, 0.25):
    r = dcal_ret(dc, phi)
    print(f"fill {phi:.2f}: mean {r.mean():+.2%}/wk t {r.mean() / r.std() * len(r) ** .5:+.2f} | IS {r[r.index <= '2023-12-31'].mean():+.2%} OOS {r[r.index > '2023-12-31'].mean():+.2%}")
rows = {'live wheel': 0, '+A spread': pA, '+D dcal mid': pD[0.0], '+D dcal 25% fill': pD[0.25],
        'A+D mid': pA + pD[0.0], 'A+D 25%': pA + pD[0.25]}
for name, p in rows.items():
    g = e + p
    print(f"  {name:18s} {fs(g)} | {fs(g[IS])} | {fs(g[OOS])} | edge {edge(g, 'all'):+6.2f} {edge(g[IS], 'is'):+6.2f} {edge(g[OOS], 'oos'):+6.2f}", flush=True)
