"""Playbook swing trades (swing_scanner BUY rules, 4% up day, PIT top-100 universe, next open, +20% / 21 sessions / no stop)
to swing_trades.csv (move it to engine/.cache/) for the wheel-vs-swing comparison. Same loop as swing_pit.py."""
import os
import pandas as pd
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django
django.setup()
from core.models import Candle
from exits import bracket, days
from swing_scanner import scan, pit_top

top = pit_top(100)
names = sorted(set().union(*top.values()))
C = pd.DataFrame(list(Candle.objects.filter(ticker__in=names, interval="1d").values_list("ticker", "date", "open", "high", "low", "close")),
                 columns=["t", "d", "o", "h", "l", "c"])
rows = []
for t, b in C.groupby("t"):
    b = b.sort_values("d").set_index(pd.to_datetime(b.d.sort_values()).values).astype({k: float for k in "ohlc"})
    o, h, l, c = b.o.values, b.h.values, b.l.values, b.c.values
    for d, _, k, dd, rr, ret in scan(t, b.c, len(b)):
        i = b.index.get_loc(pd.Timestamp(d))
        if d.year >= 2017 and i >= 252 and i + 22 <= len(b) and t in top.get(d.year, ()):
            rows.append((t, k, b.index[i + 1].date(), b.index[i + days(o, h, l, i, 21, .2, -9)].date(), bracket(o, h, l, c, i, 21, .2, -9),
                         " ".join(f"{v:.5f}" for v in c[i + 1:i + days(o, h, l, i, 21, .2, -9) + 1] / o[i + 1])))   # close / entry, held sessions
pd.DataFrame(rows, columns=["t", "rule", "d_in", "d_out", "r", "path"]).sort_values("d_in").to_csv("swing_trades.csv", index=False)
print(len(rows))
