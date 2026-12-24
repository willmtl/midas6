"""List 12 #100 follow-up: the wheel's call strike after a fast QQQ drop. The synthetic V paths lost most of their window
on calls sold near the low and exercised on the rebound. Rule: a fast drop = QQQ close >= X% under its highest close of the
prior 8 sessions; for K sessions after the last trigger, assigned shares either sell calls no lower than the cost basis
(cfloor: lowest listed strike at or above strike - put premium, same expiry) or sell no calls while the close is under the
basis (hold_under, as wheel.py). Outside the window the live rule is unchanged (weekly ~0.5-delta calls on down+intra days).
Stack = live wheel + monthly put spread + double calendar (mid), as wheel_dcal_fix.py. Also always-on versions as reference.
  deck-stack exec backend -- timeout 7200 env PYTHONPATH=/app python -u engine/experiments/wheel_fast_drop_calls.py"""
import os
import pandas as pd

s = open('engine/experiments/wheel_dcal_fix.py').read()
exec(s.split('for phi in (0.0, 0.25):')[0])                       # live wheel e, pA, dc (fixed calendar), helpers
src = open('engine/experiments/wheel_all_leads.py').read().split('dc = dcal_weeks')[0]
call = "puts=~pd.Series(earnings_block(bt.sessions), sess))[:2]"
assert call in src
body = src[src.index('e, log = wheel('):]
from engine.experiments.wheel_synth_crash import S as QQQ
q = QQQ.reindex(sess).ffill()
fast = lambda x: q <= (1 - x) * q.shift(1).rolling(8).max()


def window(x, k):
    f = fast(x)
    return f.astype(float).where(f).ffill(limit=k).fillna(0).astype(bool)


def stack(kw):
    g = {**globals()}
    exec(body.replace(call, call.replace("))[:2]", f"), {kw})[:2]")), g)
    e_ = g['e']
    return e_, g['pA'] + overlay(e_, dc, dcal_ret(dc, 0.0), 0.01)       # wheel, wheel + put spread + calendar


V = {'live rule': ''}
for x in (0.08, 0.10, 0.12):
    print(f"fast drop {x:.0%}: {int(fast(x).sum())} trigger days, first {', '.join(str(d.date()) for d in fast(x)[fast(x)].index[:12])}", flush=True)
    for k in (20, 60):
        V[f'floor at basis, {x:.0%} drop, {k} sessions'] = f"cfloor=window({x}, {k})"
        V[f'no calls under basis, {x:.0%} drop, {k} sessions'] = f"hold_under=window({x}, {k})"
V['floor at basis, always'] = "cfloor=pd.Series(True, sess)"
V['no calls under basis, always'] = "hold_under=True"

EP = (('2020 crash', '2020-02-19', '2020-06-30'), ('2022 bear', '2022-01-03', '2022-12-30'), ('2025 tariff', '2025-03-03', '2025-06-30'))
out, base = [], None
for name, kw in V.items():
    f = f"engine/live/state/fast_drop_cache/{name.replace(' ', '_').replace(',', '').replace('%', '')}.pkl"   # exec drops after ~1 h: resume
    if os.path.exists(f):
        w, st = pd.read_pickle(f)
    else:
        w, st = stack(kw); os.makedirs(os.path.dirname(f), exist_ok=True); pd.to_pickle((w, st), f + '.tmp'); os.replace(f + '.tmp', f)
    base = base or (w, st)
    dw = (st.resample('W').last().pct_change() - base[1].resample('W').last().pct_change()).dropna() * 100
    tl = []
    for lab, m in (('IS', dw.index <= '2023-12-31'), ('OOS', dw.index > '2023-12-31')):
        d = dw[m]; k = max(1, len(d) // 10)
        tl.append(f"{lab} weeks diff sum {d.sum():+.1f}pt ex-top10%|x| {d.drop(d.abs().nlargest(k).index).sum():+.1f} best {d.max():+.1f} worst {d.min():+.1f}")
    ep = ' '.join(f"{lab} {100 * (st[b:c].iloc[-1] / st[b:c].iloc[0] - 1):+.1f}%" for lab, b, c in EP)
    out += [f"{name}", f"  stack {fs(st)} | IS {fs(st[IS])} | OOS {fs(st[OOS])}", f"  wheel {fs(w)} | IS {fs(w[IS])} | OOS {fs(w[OOS])}",
            f"  episodes (stack): {ep}", "  vs live rule: " + " | ".join(tl)]
    print("\n".join(out[-5:]), flush=True)
_tmp = 'engine/reports/wheel_fast_drop_calls.txt.tmp'
open(_tmp, 'w').write(__doc__ + "\n" + "\n".join(out) + "\n"); os.replace(_tmp, 'engine/reports/wheel_fast_drop_calls.txt')
