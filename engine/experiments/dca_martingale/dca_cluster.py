# DCA / martingale on the cluster book's trades (cluster >= 10, vol ratio >= 1.3; next open, +10% limit or day-63 close).
exec(open("clus_sharpe.py").read().split("def sim")[0])
S = pd.concat([A, C]); S = S[S.clus >= 10].drop_duplicates(["tk", "d"])
T = []
for tk, d in zip(S.tk, S.d):
    try: b = bars(tk)
    except KeyError: continue
    if pd.Timestamp(d) not in b.index: continue
    i = b.index.get_loc(pd.Timestamp(d))
    if i + 2 < len(b): T.append((b.Open.values, b.High.values, b.Close.values, i, pd.Timestamp(d)))
print(len(T), 'cluster trades', min(t[4] for t in T).date(), '->', max(t[4] for t in T).date())
def run(steps, units, tp, H):
    out = []
    for o, h, c, i, d in T:
        e = o[i + 1]; q = [units[0]]; cost = [e * units[0]]; k = 1; end = min(i + H, len(c) - 1); res = None
        for j in range(i + 1, end + 1):
            avg = sum(cost) / sum(q)
            if h[j] >= avg * (1 + tp): res = (max(avg * (1 + tp), o[j]) if j > i + 1 else avg * (1 + tp), j); break
            while k < len(steps) and c[j] <= e * (1 + steps[k]): q.append(units[k]); cost.append(c[j] * units[k]); k += 1
        if res is None: res = (c[end], end)
        pnl = res[0] * sum(q) - sum(cost)
        out.append(dict(ret=pnl / (e * sum(units)), used=sum(cost) / (e * sum(units)), days=max(res[1] - i, 1), yr=d.year))
    return pd.DataFrame(out)
CFG = {'one shot (book rule) +10% / 63d': ([0], [1], .10, 63),
       'DCA 3 equal 0/-10/-20%, +10% of avg / 63d': ([0, -.1, -.2], [1, 1, 1], .10, 63),
       'DCA 2 equal 0/-15%, +10% / 63d': ([0, -.15], [1, 1], .10, 63),
       'martingale 1/2/4 0/-10/-20%, +10% / 63d': ([0, -.1, -.2], [1, 2, 4], .10, 63),
       'martingale 1/2/4 0/-7/-14%, +5% / 63d': ([0, -.07, -.14], [1, 2, 4], .05, 63)}
for n, cfg in CFG.items():
    R = run(*cfg); a, b2 = R[R.yr < 2017], R[R.yr >= 2017]
    print(f"{n:44s} win {(R.ret > 0).mean():4.0%}  mean on budget {R.ret.mean():+5.1%}  per session {(R.ret / R.days).mean() * 100:.2f}%  worst {R.ret.min():+4.0%}  5th pct {R.ret.quantile(.05):+4.0%}  used {R.used.mean():4.0%}  halves {a.ret.mean():+.1%} / {b2.ret.mean():+.1%}")
