#!/usr/bin/env python3
"""BUY-BACK RULE after a crash (user, on UUUU: "when can i buy back in" -> "would this have worked in the past").
Setup: close >= DROP below its 252-session high. Entries (signal at t close, fill t+1 close, COOL sessions between trades
per name): early = green DD (engine indicators.independent().isortino > 0) + RSI crossed up its SMA14 in the last 3 days and
still above; safe50 = early + close > SMA50; safeW = early + weekly DD green; any = every setup day (baseline).
Exits: fixed 63/126/252 sessions, and the parked one: red DD + RSI crosses down its SMA14. Names: UUUU + uranium and
rare-earth peers and ETFs, daily EODHD history (Candle starts 2015-11).
Run: deck-stack exec backend -- python -u buyback_rule_study.py"""
import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np, pandas as pd
from api.tasks import _eodhd_get
from engine import indicators as ind
from engine.config import Config

DROP, COOL = float(os.environ.get("DROP", "0.5")), 63
NAMES = ["UUUU", "CCJ", "UEC", "DNN", "NXE", "URG", "UROY", "LEU", "MP", "URA", "URNM", "REMX"]


def daily(t):
    b = _eodhd_get(f"eod/{t}.US", period="d", **{"from": "2005-01-01"}) or []
    return pd.Series({pd.Timestamp(x["date"]): x["adjusted_close"] for x in b if x.get("adjusted_close")}, name=t)


spy, cfg = daily("SPY"), Config().stock
up = lambda a, b: (a > b) & (a.shift(1) <= b.shift(1))
rows = []
for t in NAMES:
    c = daily(t)
    c = c[c > 0]
    if len(c) < 300:
        continue
    sp = spy.reindex(c.index).ffill()
    green = ind.independent(c, sp, cfg).isortino > 0
    green_w = ind.weekly(c, sp, cfg).isortino_w > 0
    r = ind.rsi(c, cfg.rsi_len); rm = r.rolling(14).mean()
    setup = (c <= (1 - DROP) * c.rolling(252, min_periods=126).max())
    early = setup & green & up(r, rm).rolling(3).max().fillna(0).astype(bool) & (r > rm)
    sig = {"any setup day": setup, "early: green DD + RSI x up": early, "safe50: early + close > SMA50": early & (c > c.rolling(50).mean()),
           "safeW: early + weekly DD green": early & green_w}
    ex = (~green & up(-r, -rm)).values
    cv, sv = c.values, sp.values
    for lab, s in sig.items():
        s, i, n = s.fillna(False).values, 0, len(c)
        while i < n - 1:
            if not s[i]:
                i += 1; continue
            e = i + 1
            d = dict(name=t, rule=lab, date=c.index[i])
            for k in (63, 126, 252):
                if e + k < n:
                    d[f"r{k}"], d[f"x{k}"] = cv[e + k] / cv[e] - 1, cv[e + k] / cv[e] - sv[e + k] / sv[e]
            j = next((j for j in range(e + 1, n) if ex[j]), None)
            if j is not None:
                d["exB"], d["exB_days"], d["exB_dd"] = cv[j] / cv[e] - 1, j - e, cv[e:j + 1].min() / cv[e] - 1
            if e + 126 < n:                                    # full window only (a truncated one understates the drop)
                d["mae126"] = cv[e:e + 127].min() / cv[e] - 1  # worst drop in the first 6 months after entry
            rows.append(d)
            i += COOL
d = pd.DataFrame(rows)
print(f"setup: close >= {DROP:.0%} below its 252-session high; {d.name.nunique()} names; one trade per {COOL} sessions per name\n")
agg = lambda g: pd.Series(dict(n=len(g), r6m=g.r126.mean() * 100, med6=g.r126.median() * 100, hit6=(g.r126 > 0).mean() * 100,
                               r12m=g.r252.mean() * 100, med12=g.r252.median() * 100, hit12=(g.r252 > 0).mean() * 100,
                               x12m=g.x252.mean() * 100, worst6=g.mae126.mean() * 100, exB=g.exB.mean() * 100,
                               exB_hit=(g.exB > 0).mean() * 100, exB_days=g.exB_days.median()))
print("== all names (returns %, x = minus SPY, worst6 = avg deepest drop in the 6 months after entry, exB = parked exit)")
print(d.groupby("rule", sort=False).apply(agg).round(1).to_string())
u = d[d.name == "UUUU"]
print("\n== UUUU trades")
print(u[["rule", "date", "r126", "r252", "x252", "mae126", "exB", "exB_days"]].assign(date=u.date.dt.date).round(2).to_string(index=False))
