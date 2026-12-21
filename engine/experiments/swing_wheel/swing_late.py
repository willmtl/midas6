# 4% day signals entered K sessions late: per trade (MAE = worst close vs entry while held) and real switch
import numpy as np
src = open('engine/experiments/wheel_swing_switch.py').read()
pre = src[:src.index('out = [DOC')]
exec(pre)
for K in ('', '2', '5', '10'):
    exec(pre[pre.index("T = pd.read_csv"):pre.index("def st")].replace("swing_trades.csv", f"swing_trades{K}.csv"))
    g = T[T.rule.str.contains('4%')]; mae = g.path.map(lambda p: min(map(float, p.split())) - 1); w = g.r > 0
    x, n = switch(g)
    print(f"K={K or 0:>2}: n {len(g)} mean {g.r.mean()*100:.2f}% win {w.mean()*100:.0f}% worst {g.r.min()*100:.1f}% | MAE mean {mae.mean()*100:.1f}% winners {mae[w].mean()*100:.1f}% worst winner {mae[w].min()*100:.1f}% | switch {st(x)} ({n})", flush=True)
