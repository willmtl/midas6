"""Sharpe-3 round 47: crypto funding carry (long Binance spot + short USDT perp, delta-neutral, earns the 8h funding) added to the
turbulence-gated four-signal portfolio + .5 earnings yield. Carry as in swing_wheel/stack_crypto_carry.py (log 107: tested on the live
stack only): daily P&L = funding + spot ret - perp ret, on capital 1.3; minus BIL (financed on margin, no cash artefact).
Weekend P&L compounds into the next session. Sleeve scaled to 10% IS vol; weight picked on IS, read OOS."""
import json, os, urllib.request, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
django.setup()
import numpy as np, pandas as pd
from django.db import connection
from engine import data
src = open("sharpe3_round44b.py").read()
exec(src[src.index("p4 = "):src.index("def sleeve")])
src = open("engine/experiments/swing_wheel/stack_crypto_carry.py").read()
exec(src[src.index("def get"):src.index("X = {}")])
cdir = data.ROOT / "crypto"; cdir.mkdir(exist_ok=True)
bil = pd.read_sql("select date, close from core_candle where ticker = 'BIL' order by date", connection, index_col="date", parse_dates=["date"]).close.pct_change()
print(f"reference IS {sr(base[I]):.2f} OOS {sr(base[O]):.2f} no-10-best {nb(base[O]):.2f}")
C = {}
for sym in ("BTCUSDT", "ETHUSDT"):
    fr, sp, pp = funding(sym), kl(sym, False), kl(sym, True)
    d = pd.concat({"f": fr, "s": sp.pct_change(), "p": pp.pct_change()}, axis=1).dropna()
    r = (d.f + d.s - d.p) / 1.3
    C[sym[:3]] = (1 + r).cumprod().reindex(p4.index, method="ffill").pct_change().fillna(0) - bil.reindex(p4.index).fillna(0)
C["BTC+ETH"] = (C["BTC"] + C["ETH"]) / 2
for nm, c in C.items():
    x = c * .1 / (c[I].std() * 252 ** .5)
    ws = {w: sr((base + w * x)[I]) for w in (.1, .2, .3, .5, .7, 1.0, 1.5, 2.0)}
    print(f"\n{nm} carry minus T-bill: alone IS {sr(c[I]):.2f} OOS {sr(c[O]):.2f} no-10-best {nb(c[O]):.2f}, corr with mix {c.corr(base):.2f}, "
          f"by year {({y: round(sr(g), 1) for y, g in c.groupby(c.index.year)})}")
    for w in sorted(ws, key=lambda w: -ws[w])[:1] + [.3, .5, 1.0]:
        b = base + w * x
        print(f"  w {w}: IS {sr(b[I]):.2f} OOS {sr(b[O]):.2f} no-10-best {nb(b[O]):.2f} | drop best 5% days OOS {sr(b[O][b[O] < b[O].quantile(.95)]):.2f} vs ref {sr(base[O][base[O] < base[O].quantile(.95)]):.2f}")
c = C["BTC+ETH"]
v = c[I].std() * 252 ** .5
print(f"\nBTC+ETH carry raw vol IS {v:.1%}, OOS {c[O].std() * 252 ** .5:.1%}, mean OOS {c[O].mean() * 252:.1%}/yr; "
      f"notional per unit of mix capital at w .5 / 1 / 2: {.05 / v:.2f} / {.1 / v:.2f} / {.2 / v:.2f}")
for w in (.5, 1.0, 2.0):
    b = base + w * c * .1 / v
    print(f"  w {w} by year {({y: round(sr(g), 2) for y, g in b.groupby(b.index.year)})}")
print(f"  reference by year {({y: round(sr(g), 2) for y, g in base.groupby(base.index.year)})}")
for w in (.5, 1.0, 2.0):   # carry fixed at the OOS (2023+) vol scale instead of IS
    b = base + w * c * .1 / (c[O].std() * 252 ** .5)
    print(f"  w {w} at OOS vol scale: OOS {sr(b[O]):.2f} no-10-best {nb(b[O]):.2f} 2025+ {sr(b['2025':]):.2f} (ref {sr(base['2025':]):.2f})")
for s in (.0025, .005, .01):   # carry capital borrowed at T-bill + s (margin loan / stablecoin lending spread)
    cs = c - s / 252
    for w in (.5, 1.0, 2.0):
        b = base + w * cs * .1 / v
        print(f"  financing T-bill + {s:.2%}, w {w}: IS {sr(b[I]):.2f} OOS {sr(b[O]):.2f} no-10-best {nb(b[O]):.2f} 2025+ {sr(b['2025':]):.2f}")
