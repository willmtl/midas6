# real switch on entry variants x filters (4% day signals)
import engine.data as D
src = open('engine/experiments/wheel_swing_switch.py').read()
exec(src[:src.index('out = [DOC')].replace("swing_trades.csv", "swing_entry.csv"))
q = D.bars('QQQ', '2016-01-01').adj_close
T['q200'] = (q / q.rolling(200).mean() - 1).reindex(T.sig).values; T['own'] = T['drop'] - T.mkt_part
T = T[T.rule.str.contains('4%')]
for e, lbl, m in (('pullback10', 'all', T.r.notna()), ('pullback10', 'QQQ<200d', T.q200 < 0), ('pullback10', 'both', (T.q200 < 0) & (T.own > -.179)),
                  ('k0', 'both', (T.q200 < 0) & (T.own > -.179)), ('hold_low5', 'QQQ<200d', T.q200 < 0), ('k2', 'both', (T.q200 < 0) & (T.own > -.179))):
    g = T[(T.entry == e) & m]; x, n = switch(g)
    print(f"{e:10s} {lbl:9s} switch {st(x)} ({n}) | n {len(g)} mean {g.r.mean()*100:.2f} worst {g.r.min()*100:.1f}", flush=True)
