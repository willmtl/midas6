"""Does trade-signed option flow before earnings predict the earnings reaction? Reads engine/.cache/backend/eflow/ (earn_flow_fetch.py).
Signal (fixed before looking): net signed premium = (call buys - call sells) - (put buys - put sells) in $ premium, over total signed premium,
on days E-4..E-1 plus day E up to 15:45 ("5d"), and day E up to 15:45 alone ("1d"); "30" = expiries <= 30 days only.
Trade: at close(E), long the stock if the signal is above the IS (2020-2023) top-tercile cut, short below the bottom-tercile cut; exit close(E+1).
Return in excess of SPY, minus 20 bp per round trip. IS 2020-2023, OOS 2024+. Medians, win rates and the result without the 5 biggest wins."""
import os, sys, pathlib, django
sys.path.insert(0, "/app")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
django.setup()
import numpy as np, pandas as pd
from django.db import connection

exec(open("earn_flow_fetch.py").read().split("def root")[0])  # NAMES, OUT, DAYS, events()
px = pd.read_sql(f"select ticker, date, close from core_candle where date >= '2019-12-01' and ticker in ({','.join(repr(t) for t in NAMES + ['SPY'])})", connection)
C = px.pivot(index="date", columns="ticker", values="close"); C.index = pd.to_datetime(C.index); C = C.reindex(DAYS)


def flow(t, d, tag):
    f = OUT / f"{t}_{d:%Y%m%d}.parquet"
    if not f.exists():
        return None
    r = pd.read_parquet(f).iloc[0]
    if f"C{tag}_buy_p" not in r:  # no options that day
        return None
    return np.array([r[f"C{tag}_buy_p"] - r[f"C{tag}_sell_p"] - r[f"P{tag}_buy_p"] + r[f"P{tag}_sell_p"],
                     r[f"C{tag}_buy_p"] + r[f"C{tag}_sell_p"] + r[f"P{tag}_buy_p"] + r[f"P{tag}_sell_p"]])


rows = []
for t, E in events():
    d = DAYS[E]
    r = {"t": t, "d": d, "x": 100 * (C[t].iloc[E + 1] / C[t].iloc[E] - C["SPY"].iloc[E + 1] / C["SPY"].iloc[E])}
    for h in ("", "30"):
        e = flow(t, d, h + "e")
        if e is None:
            continue
        r[f"1d{h}"] = e[0] / e[1]
        prior = [flow(t, DAYS[E - k], h) for k in range(1, 5)]
        if all(p is not None for p in prior):
            s = e + sum(prior)
            r[f"5d{h}"] = s[0] / s[1]
    rows.append(r)
D = pd.DataFrame(rows).dropna(subset=["x"])
D["oos"] = D.d >= "2024-01-01"
print(len(D), "events with a reaction;", D.filter(regex="^[15]d").notna().sum().to_dict())

for sig in [c for c in ("1d", "1d30", "5d", "5d30") if c in D]:
    S = D.dropna(subset=[sig])
    lo, hi = S.loc[~S.oos, sig].quantile([1 / 3, 2 / 3])
    S = S.assign(pos=np.where(S[sig] > hi, 1, np.where(S[sig] < lo, -1, 0)))
    S["pnl"] = S.pos * S.x - 0.2 * (S.pos != 0)
    print(f"\n== {sig}  (IS cuts {lo:.3f} / {hi:.3f})")
    for name, g in (("IS", S[~S.oos]), ("OOS", S[S.oos])):
        ic = g[sig].rank().corr(g.x.rank())  # Spearman (no scipy in the image)
        tr = g[g.pos != 0]
        top5 = tr.pnl.nlargest(5).index
        print(f"{name}: n {len(g)}, rank IC {ic:+.3f}, trades {len(tr)}, median {tr.pnl.median():+.2f}%, win {100 * (tr.pnl > 0).mean():.0f}%, "
              f"mean {tr.pnl.mean():+.2f}%, mean w/o top 5 {tr.pnl.drop(top5).mean():+.2f}%, "
              f"long median {tr[tr.pos > 0].pnl.median():+.2f}% (n {int((tr.pos > 0).sum())}), short median {tr[tr.pos < 0].pnl.median():+.2f}% (n {int((tr.pos < 0).sum())})")
    print("by year mean / median:", {y: f"{g.pnl.mean():+.2f}/{g.pnl.median():+.2f}" for y, g in S[S.pos != 0].groupby(S.d.dt.year)})
