# wheel keeps running on (1-w) of the account; w is a swing sleeve of S equal slots (one 4% day trade per slot, skipped when full, cash otherwise).
# shortcut: fixed weights rebalanced daily (no wheel liquidation, no restart cost); upgrade to a cash-funded wheel if a row looks live-worthy.
import engine.data as D
src = open('engine/experiments/wheel_swing_switch.py').read()
exec(src[:src.index('out = [DOC')].replace("swing_trades.csv", "swing_entry.csv"))
q = D.bars('QQQ', '2016-01-01').adj_close
T['q200'] = (q / q.rolling(200).mean() - 1).reindex(T.sig).values; T['own'] = T['drop'] - T.mkt_part
T = T[T.rule.str.contains('4%')].sort_values('d_in')
wr = e0.pct_change().fillna(0)
def sleeve(g, S):
    R, N, busy = pd.Series(0.0, sess), pd.Series(0.0, sess), []
    for _, x in g.iterrows():
        busy = [d for d in busy if d >= x.d_in]
        if len(busy) >= S: continue
        busy.append(x.d_out); p = np.array(x.path.split(), float); p[-1] = 1 + x.r
        v = np.r_[1 - COST, p * (1 - COST)]; v[-1] *= 1 - COST          # entry open = 1, cost each way
        i = sess.get_loc(x.d_in); idx = sess[i:i + len(p)]
        R[idx] += (v[1:len(idx) + 1] / v[:len(idx)] - 1) / S            # entry day: open->close
        N[idx] += 1 / S
    return R, N
print(f"{'':40s} full 2020-03..        | IS 2020-23            | OOS 2024+")
print(f"{'wheel alone':40s} {st(e0)}")
for e, lbl, m in (('pullback10', 'QQQ<200d', T.q200 < 0), ('pullback10', 'all', T.r.notna()), ('k0', 'all', T.r.notna()), ('hold_low5', 'QQQ<200d', T.q200 < 0)):
    g = T[(T.entry == e) & m]
    for w, S in ((.1, 5), (.2, 5), (.3, 10)):
        R, N = sleeve(g, S); r = (1 - w) * wr + w * R
        print(f"{e+' '+lbl+f' w{w:.0%} S{S}':40s} {st(CAP * (1 + r).cumprod())}")
        r = (1 - w * N) * wr + w * R                                       # slots taken from the wheel only while open
        print(f"{'  same, funded from wheel while open':40s} {st(CAP * (1 + r).cumprod())}   time in trades {N.mean()*100:.0f}% of sleeve")
for w in (.1, .2, .3): print(f"{f'wheel {1-w:.0%} + cash {w:.0%} (control)':40s} {st(CAP * (1 + (1 - w) * wr).cumprod())}")
