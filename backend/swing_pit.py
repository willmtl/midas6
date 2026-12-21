"""Survivorship / membership check for swing_scanner.py's stock BUY rules: universe = top 100 US names by the prior year's
average dollar volume among companies with $5B+ revenue reported that year (revenue screens out reverse-split
penny stocks whose adjusted price x raw volume looks huge; DB candles, delisted names included), signals 2017+, vs the fixed ST list over the same years.
Next open, +20% target, no stop, 21 sessions."""
import os
import numpy as np, pandas as pd
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django
django.setup()
from django.db import connection
from exits import bracket
from swing_scanner import ST, scan

with connection.cursor() as cur:
    cur.execute("""select ticker, extract(year from date)::int, avg(close * volume) from core_candle where interval = '1d'
                   group by 1, 2 having count(*) > 150""")
    dv = pd.DataFrame(cur.fetchall(), columns=["t", "y", "dv"])
    cur.execute("""select ticker, extract(year from avail_date)::int, sum(revenue) from core_financialreport where avail_date is not null
                   group by 1, 2 having sum(revenue) >= 5e9""")
    big = {(t, y) for t, y, _ in cur.fetchall()}
etf = {"SPY", "QQQ", "IWM", "DIA", "TLT", "GLD", "EEM", "XLF", "HYG", "LQD", "EFA", "SLV", "USO", "VXX", "UVXY", "SQQQ", "TQQQ", "SOXL", "XLE", "GDX", "SMH",
       "XLK", "XLV", "XLI", "XLU", "XLP", "XLY", "XBI", "KRE", "IEF", "SH", "SPXL", "SPXS", "TNA", "TZA", "VOO", "IVV", "VTI", "FXI", "EWZ", "SDS", "SSO", "UPRO"}
dv = dv[~dv.t.isin(etf) & np.array([(t, y) in big for t, y in zip(dv.t, dv.y)])]
top = {y + 1: set(g.nlargest(100, "dv").t) for y, g in dv.groupby("y")}
names = sorted(set().union(*top.values()) | {t.replace("-", ".") for t in ST})
C = pd.DataFrame(list(__import__("core.models", fromlist=["Candle"]).Candle.objects.filter(ticker__in=names, interval="1d")
                      .values_list("ticker", "date", "open", "high", "low", "close")), columns=["t", "d", "o", "h", "l", "c"])
out = []
for t, b in C.groupby("t"):
    b = b.sort_values("d").set_index(pd.to_datetime(b.d.sort_values()).values).astype({k: float for k in "ohlc"})
    o, h, l, c = b.o.values, b.h.values, b.l.values, b.c.values
    for d, _, k, dd, *_ in scan(t, b.c, len(b)):
        i = b.index.get_loc(pd.Timestamp(d))
        if d.year >= 2017 and i >= 252 and i + 22 <= len(b):
            out.append((k, t, d.year, t in top.get(d.year, ()), t.replace(".", "-") in ST, 100 * bracket(o, h, l, c, i, 21, .2, -9)))
o = pd.DataFrame(out, columns=["rule", "t", "year", "pit", "st", "r"])
agg = dict(n=("r", "size"), mean=("r", "mean"), median=("r", "median"), win=("r", lambda x: 100 * (x > 0).mean()), worst=("r", "min"))
pd.set_option("display.width", 200)
for lab, m in (("fixed ST list", o.st), ("PIT top-100 dollar volume", o.pit), ("PIT, not in ST", o.pit & ~o.st)):
    print(f"\n{lab}\n" + o[m].groupby("rule").agg(**agg).round(1).to_string())
print("\nPIT names not in ST:", ", ".join(sorted(set(o[o.pit & ~o.st].t))))
