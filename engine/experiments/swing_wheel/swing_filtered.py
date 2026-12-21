# real switch on 4% day signals filtered by entry-time splits found in swing_tails.py
import engine.data as D
src = open('engine/experiments/wheel_swing_switch.py').read()
exec(src[:src.index('out = [DOC')].replace("swing_trades.csv", "swing_feat.csv"))
q = D.bars('QQQ', '2016-01-01').adj_close
T['q200'] = (q / q.rolling(200).mean() - 1).reindex(T.sig).values
T = T[T.rule.str.contains('4%')]
for lbl, m in (('all', T.r.notna()), ('QQQ below 200d', T.q200 < 0), ('up day >= 8.6%', T.day >= .086), ('both', (T.q200 < 0) & (T.day >= .086)), ('QQQ above 200d', T.q200 >= 0)):
    g = T[m]; x, n = switch(g)
    print(f"{lbl:16s} switch {st(x)} ({n}) | n {len(g)} mean {g.r.mean()*100:.2f} big win {(g.r>=.15).mean()*100:.0f}% big loss {(g.r<=-.1).mean()*100:.0f}% worst {g.r.min()*100:.1f}", flush=True)
