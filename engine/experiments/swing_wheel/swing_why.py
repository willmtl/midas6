# 4% day signals: distribution and entry-time splits (cutoffs from IS 2017-23, checked OOS 2024+)
import numpy as np, pandas as pd, engine.data as D
T = pd.read_csv('engine/.cache/swing_why.csv', parse_dates=['d_in', 'd_out']); T = T[T.rule.str.contains('4%')].copy()
q = D.bars('QQQ', '2016-01-01').adj_close; d = q.diff()
qr = 100 - 100 / (1 + d.clip(lower=0).ewm(alpha=1/14).mean() / (-d.clip(upper=0)).ewm(alpha=1/14).mean())
sig = lambda s: s.shift(1).reindex(T.d_in, method='ffill').values           # value at the signal close
T['qqq_rsi'], T['qqq_200d'], T['qqq_dd'] = sig(qr), sig(q / q.rolling(200).mean() - 1), sig(q / q.rolling(252).max() - 1)
T['mag7'] = T.t.isin(['AAPL', 'MSFT', 'AMZN', 'GOOGL', 'META', 'NVDA', 'TSLA']).astype(int)
T['rsi35'] = T.rule.str.contains('35').astype(int)
IS, OOS = T.d_in < '2024', T.d_in >= '2024'
def row(g): return f"{len(g):4d} mean {g.r.mean()*100:6.2f} med {g.r.median()*100:6.2f} big win(+15%) {(g.r>=.15).mean()*100:3.0f}% big loss(-10%) {(g.r<=-.1).mean()*100:3.0f}%"
print("quantiles r:", (T.r.quantile([.05, .1, .25, .5, .75, .9, .95]) * 100).round(1).to_dict())
print(f"all   IS {row(T[IS])} | OOS {row(T[OOS])}")
T['idio'] = T['drop'] - T.mkt_part
for f in ('mkt_share', 'mkt_part', 'idio', 'worst_day', 'qqq_200d'):
    cut = [-np.inf, .5, np.inf] if T[f].nunique() <= 2 else [-np.inf, *T[IS][f].quantile([1/3, 2/3]).values, np.inf]
    b = pd.cut(T[f], cut, labels=False)
    for k in sorted(b.dropna().unique()):
        m = b == k
        print(f"{f:9s} [{cut[int(k)]:7.3f},{cut[int(k)+1]:7.3f}) IS {row(T[IS & m])} | OOS {row(T[OOS & m])}")
