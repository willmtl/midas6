"""Time of day: for every put the top-49 book sold, the same contract's bid at 5-minute marks of the fill session vs the
EOD bid used by the backtest. Same strike and expiry, so the payoff is identical; the bid gap is the whole timing edge."""
import dataclasses, sys
import pandas as pd
from engine import data
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.mag7_rotation import book, MAG7, OTHERS
NEW = tuple(open("engine/reports/top50_new.txt").read().split())
U = MAG7 + OTHERS + NEW
bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ") + U), "2020-03-02")
MARKS = ["09:45", "10:00", "10:30", "11:00", "12:00", "13:00", "14:00", "15:00", "15:30", "15:45", "15:55"]
rows = []
for same in (False, True):
    e, log, inv = book(bt, U, 10, 0.40, dte="vol", same=same)
    for g, tk, _, k, x, bid, n in (l for l in log if l[2] == "put"):
        c = data.chain_5m(tk, g.date().isoformat(), x)
        if c is None or not len(c):
            continue
        c = c[(c.right == "P") & (c.strike.astype(float).sub(k).abs() < 1e-6)].copy()
        c["hm"] = pd.to_datetime(c.timestamp.astype(str).str[:19]).dt.strftime("%H:%M")
        b = c.set_index("hm").bid.astype(float)
        rows.append(dict(same=same, d=g, tk=tk, n=n, eod=bid, eq=e[g], **{m: b.get(m) for m in MARKS}))
    print("same" if same else "next", len(rows), flush=True)
df = pd.DataFrame(rows); df.to_csv("engine/reports/mag7_rotation/tod.csv", index=False)
for same, s in df.groupby("same"):
    s = s[s.eod > 0]
    print("same close" if same else "next session", len(s), "puts")
    print(pd.DataFrame({m: dict(pct=(s[m] / s.eod - 1).median(), mean_pct=(s[m] / s.eod - 1).mean(), win=(s[m] > s.eod).mean(),
          bp_eq_per_yr=((s[m] - s.eod) * 100 * s.n / s["eq"]).sum() / (len(bt.sessions) / 252) * 1e4) for m in MARKS}).T.round(3).to_string())
