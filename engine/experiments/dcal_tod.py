"""2026-12-22: is D's entry cheaper mid-day? QQQ chain NBBO at several times of day (1m quote at hhmm), same sessions; per
session and time: 0.15-delta-ish strikes (spot x0.974 put / x1.026 call) at the ~7d expiry, same strike at the ~30d expiry,
4-leg half-spread as % of the mid debit (= cost of the natural fill vs mid at entry). Days as YYYY-MM-DD args.
shortcut: strike by moneyness, not delta; spot by put-call parity at the nearest expiry.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/dcal_tod.py 2026-12-01 ..."""
import sys

import numpy as np
import pandas as pd

from engine import data

TIMES = ["09:45", "10:30", "12:00", "14:00", "15:30", "15:50"]


def chain(d, hhmm):
    return data._cached(f"dcal_tod/QQQ/{d:%Y%m%d}_{hhmm.replace(':', '')}", lambda: data._theta_call(
        lambda c: data._chain_frame(c.option_history_quote(symbol="QQQ", expiration="*", date=d.date(), interval="1m",
                                                           start_time=f"{hhmm}:00", end_time=f"{hhmm}:00")), f"tod {d:%Y-%m-%d} {hhmm}"))


def cost(g, d):
    g = g[(g.bid > 0) & (g.ask > 0)].assign(dte=lambda x: (x.expiration - d).dt.days, mid=lambda x: (x.bid + x.ask) / 2,
                                            r=lambda x: x.right.astype(str).str.upper().str[0])
    g = g[g.dte <= 45]
    n = g[g.dte == g.dte.min()]
    k = (n[n.r == "C"].set_index("strike").mid - n[n.r == "P"].set_index("strike").mid).dropna()
    i = np.argmin(np.abs(k.values)); S = k.index[i] + k.iloc[i]
    es = np.sort(g.dte.unique()); e7, e30 = es[np.argmin(abs(es - 7))], es[np.argmin(abs(es - 30))]
    deb = hs = 0
    for r, m in (("P", 0.974), ("C", 1.026)):
        a = g[(g.r == r) & (g.dte == e7)].set_index("strike"); b = g[(g.r == r) & (g.dte == e30)].set_index("strike")
        ks = a.index.intersection(b.index); K = ks[np.argmin(abs(ks - S * m))]
        deb += b.mid[K] - a.mid[K]; hs += (b.ask[K] - b.bid[K] + a.ask[K] - a.bid[K]) / 2
    return hs / deb


rows = []
for d in pd.to_datetime(sys.argv[1:]):
    r = {"d": d}
    for h in TIMES:
        try:
            r[h] = cost(chain(d, h), d)
        except Exception as x:
            print(f"{d:%Y-%m-%d} {h}: {str(x)[:120]}")
    rows.append(r); print(" ".join(f"{k} {v:.1%}" if k != "d" else f"{v:%Y-%m-%d}" for k, v in r.items()), flush=True)
t = pd.DataFrame(rows).set_index("d")
print("\nentry cost at natural vs mid, % of debit, n", len(t))
print(pd.DataFrame({"median": t.median(), "mean": t.mean(), "p90": t.quantile(.9),
                    "vs 15:50 (median of ratio)": t.div(t["15:50"], axis=0).median()}).map(lambda v: f"{v:.2f}" if v > 0.3 else f"{v:.1%}"))
