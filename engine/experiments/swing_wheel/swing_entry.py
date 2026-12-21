# entry confirmations x filters, 4% day signals, per trade: mean / big win / big loss / dip while held; IS 2017-23 | OOS 2024+
import numpy as np, pandas as pd, engine.data as D
T = pd.read_csv('engine/.cache/swing_entry.csv', parse_dates=['d_in', 'd_out']); T = T[T.rule.str.contains('4%')].copy()
q = D.bars('QQQ', '2016-01-01').adj_close
T['q200'] = (q / q.rolling(200).mean() - 1).shift(1).reindex(T.d_in, method='ffill').values   # approx: at the session before entry
T['own'] = T['drop'] - T.mkt_part
T['dip'] = T.path.map(lambda p: min(map(float, p.split())) - 1)
def row(g): return f"{len(g):4d} {g.r.mean()*100:6.2f} {(g.r>=.15).mean()*100:3.0f}% {(g.r<=-.1).mean()*100:3.0f}% dip {g.dip.mean()*100:5.1f} q10 {g.dip.quantile(.1)*100:5.1f}"
print("entry      filter      | IS n mean bigwin bigloss dip q10dip | OOS same")
for e in ('k0', 'k2', 'breakout5', 'breakout10', 'pullback10', 'hold_low5'):
    for lbl, m in (('all', T.r.notna()), ('QQQ<200d', T.q200 < 0), ('own>-18%', T.own > -.179), ('both', (T.q200 < 0) & (T.own > -.179))):
        g = T[(T.entry == e) & m]
        print(f"{e:10s} {lbl:10s} | {row(g[g.d_in < '2024'])} | {row(g[g.d_in >= '2024'])}")
