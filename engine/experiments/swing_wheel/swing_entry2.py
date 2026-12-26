"""Entry round 2 on 4% day swing signals (variants fixed before running, backend/swing_dump.py ENTRY 'round 2'): per trade, IS 2017-23 |
OOS 2024+: n, mean, median, big win (>= +15%) share, big loss (<= -10%) share, mean without the 5 best trades, worst, mean dip held.
Data: OUT=engine/.cache/swing_entry2.csv python swing_dump.py (in the backend container). Usage: [RULE='RSI first'] [CSV=engine/.cache/swing_capit.csv RULE=new] python engine/experiments/swing_wheel/swing_entry2.py"""
import os
import pandas as pd
T = pd.read_csv(os.environ.get('CSV', 'engine/.cache/swing_entry2.csv'), parse_dates=['d_in']); T = T[T.rule.str.contains(os.environ.get('RULE', '4%'))]   # RULE='RSI first': the 50%-down rule
T['dip'] = T.path.map(lambda p: min(map(float, p.split())) - 1)
def row(g):
    r = g.r.sort_values()
    return (f"{len(g):4d} {r.mean()*100:6.2f} {r.median()*100:6.2f} {(r>=.15).mean()*100:3.0f}% {(r<=-.1).mean()*100:3.0f}% "
            f"{r.iloc[:-5].mean()*100:6.2f} {r.min()*100:6.1f} {g.dip.mean()*100:5.1f}")
print("entry        | IS n  mean   med  win  loss ex5best worst  dip | OOS same")
for e in T.entry.unique():
    g = T[T.entry == e]; print(f"{e:12s} | {row(g[g.d_in < '2024'])} | {row(g[g.d_in >= '2024'])}")
