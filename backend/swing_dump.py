"""Playbook swing trades (swing_scanner BUY rules, 4% up day, PIT top-100 universe, +20% / 21 sessions / no stop), one row per entry
variant (ENTRY), with drop features, to swing_trades.csv; move it to engine/.cache/swing_entry.csv (engine/experiments/swing_wheel/). Same loop as swing_pit.py."""
import os
import pandas as pd
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django
django.setup()
from core.models import Candle
from exits import bracket, days
from swing_scanner import scan, pit_top

top = pit_top(int(os.environ.get("TOP", 100)))   # TOP=300: wider universe test (writes OUT)
names = sorted(set().union(*top.values()) | {"QQQ"})
C = pd.DataFrame(list(Candle.objects.filter(ticker__in=names, interval="1d").values_list("ticker", "date", "open", "high", "low", "close")),
                 columns=["t", "d", "o", "h", "l", "c"])
Q = C[C.t == "QQQ"].set_index(pd.to_datetime(C[C.t == "QQQ"].d)).c.astype(float).sort_index()
def why(c, i):   # drop from the 252d high to the signal: QQQ's part (beta x QQQ move, beta from the year before the high) vs own part
    j = max(i - 252, 0) + int(c.iloc[max(i - 252, 0):i + 1].values.argmax())
    q = Q.reindex(c.index).ffill(); r, rq = c.pct_change(), q.pct_change()
    beta = r.iloc[max(j - 252, 1):j + 1].cov(rq.iloc[max(j - 252, 1):j + 1]) / rq.iloc[max(j - 252, 1):j + 1].var()
    drop, mkt = c.iloc[i] / c.iloc[j] - 1, beta * (q.iloc[i] / q.iloc[j] - 1)
    return drop, mkt, mkt / drop, r.iloc[j + 1:i + 1].min()
first = lambda js, f: next((j for j in js if j + 22 <= len(f[0]) and f[1](j)), None)
ENTRY = {   # entry index after the signal close s (buy at the next open); None = skipped
    "k0": lambda s, o, h, l, c: s,
    "k2": lambda s, o, h, l, c: s + 2,
    "breakout5": lambda s, o, h, l, c: first(range(s + 1, s + 6), (c, lambda j: c[j] > h[s])),        # close above the signal day's high
    "breakout10": lambda s, o, h, l, c: first(range(s + 1, s + 11), (c, lambda j: c[j] > h[s])),
    "pullback10": lambda s, o, h, l, c: first(range(s + 1, s + 11), (c, lambda j: c[j] <= .97 * c[s])),  # 3% below the signal close
    "hold_low5": lambda s, o, h, l, c: s + 5 if s + 27 <= len(c) and l[s + 1:s + 6].min() > l[s] else None,  # 5 sessions without breaking the signal day's low
}
rows = []
for t, b in C[C.t != "QQQ"].groupby("t"):
    b = b.sort_values("d").set_index(pd.to_datetime(b.d.sort_values()).values).astype({k: float for k in "ohlc"})
    c0 = b.c
    if b.index[-1] < Q.index[-1] - pd.Timedelta(days=10):   # delisted: hold through the window at its last traded price
        b = pd.concat([b, pd.DataFrame({k: b.c.iloc[-1] for k in "ohlc"}, index=Q.index[Q.index > b.index[-1]][:63])])
    o, h, l, c = b.o.values, b.h.values, b.l.values, b.c.values
    for d, _, k, dd, rr, ret in scan(t, c0, len(c0)):
        s = b.index.get_loc(pd.Timestamp(d))
        if d.year < 2017 or s < 252 or s + 32 > len(b) or t not in top.get(d.year, ()):
            continue
        w = why(c0, s)
        for v, f in ENTRY.items():
            i = f(s, o, h, l, c)
            if i is None or i + 1 >= len(c0):   # entry on a real bar
                continue
            n = days(o, h, l, i, 21, .2, -9)
            rows.append((v, t, k, dd, rr, ret, *w, b.index[i + 1].date(), b.index[i + n].date(), bracket(o, h, l, c, i, 21, .2, -9),
                         " ".join(f"{x:.5f}" for x in c[i + 1:i + n + 1] / o[i + 1])))   # close / entry, held sessions
OUT = os.environ.get("OUT", "swing_trades.csv")
_tmp = OUT + ".tmp"
pd.DataFrame(rows, columns=["entry", "t", "rule", "dd", "rsi", "day", "drop", "mkt_part", "mkt_share", "worst_day", "d_in", "d_out", "r", "path"]).sort_values("d_in").to_csv(_tmp, index=False)
os.replace(_tmp, OUT)
print(len(rows))
