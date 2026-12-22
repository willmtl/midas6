# The final covered-call rule (2 green + bid >= 0.8% or RSI > 78, earnings skipped, ITM bought back at 15:50 on expiry
# day) inside the live stack's swing sleeve (stack_sleeve.py): each call's P&L is added to the trade's daily path from
# its settle day (expiry or trade exit) on. Trades the call study lacks (pre-2020-03, no 5m bars) keep their path.
import numpy as np, pandas as pd
src = open('engine/experiments/swing_wheel/stack_sleeve.py').read()
exec(src[:src.index('for col in')])
from engine.experiments.swing_wheel.swing_cc_assign import G, FR, combined, ask_1550
adj = {}
for i, (f, dc, en) in FR.items():
    x, got = G.loc[i], []
    for z in combined(x, f, dc, en, prem=.008):
        itm = not z[2] and z[5] < x.d_out
        a = ask_1550(x.t, z[5], z[6]) if itm else None
        got.append((min(z[5], x.d_out), (z[7] - a) / en if a is not None else z[1]))
    adj[(x.t, x.d_in, x.entry)] = got
def with_calls(T):
    T = T.copy(); n = 0
    for k, x in T.iterrows():
        got = adj.get((x.t, x.d_in, x.entry))
        if not got: continue
        p = np.array(x.path.split(), float); ss = sess[sess.get_loc(x.d_in):][:len(p)]
        for d, v in got: p[ss >= d] += v
        T.at[k, 'path'] = ' '.join(map(str, p)); T.at[k, 'r'] = x.r + sum(v for _, v in got); n += 1
    print('trades with calls', n, 'call P&L sum', round(sum(v for g in adj.values() for _, v in g) * 100, 1), 'pt')
    return T
TC = with_calls(T)
print(f"{'':40s} full 2020-03..        | IS 2020-23            | OOS 2024+")
for col in [c for c in E if 'take 4x, wait' in c or 'base (mid)' in c]:
    x = E[col].dropna(); sr = x.pct_change().fillna(0).reindex(sess).fillna(0)
    print(f"{col:40s} {st(x.reindex(sess).dropna())}")
    for w, S in ((.2, 5), (.3, 5), (.5, 10)):
        for lbl, TT in (('', T), (' + calls', TC)):
            R, N = sleeve(TT[TT.entry == 'pullback10'], S)
            print(f"{f'  + pullback10 w{w:.0%} S{S}{lbl}':40s} {st(CAP * (1 + (1 - w * N) * sr + w * R).cumprod())}")
