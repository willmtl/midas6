"""2026-12-24: are small-cap ETF options (IWM XBI IBB IWC, vs QQQ) tradable for the stack techniques? 15:50 NBBO on sample
sessions (one per quarter), relative spread (ask - bid) / mid of ~7d and ~30d puts and calls 3-6% OTM (~0.15-0.20 delta),
plus the number of listed expirations. Same per-day cache as data.chain_at, so the full fetch reuses these days.
  deck-stack exec backend -- env PYTHONPATH=/app THREADS=1 timeout 3000 python -W ignore engine/experiments/smallcap/etf_liquidity.py [TK ...]"""
import sys

import numpy as np
import pandas as pd

from engine import data

TKS = sys.argv[1:] or ["QQQ", "IWM", "XBI", "IBB", "IWC"]
rows = []
for tk in TKS:
    px = data.bars(tk, "2020-01-01", "2026-12-22").close
    days = [px.index[px.index >= f"{y}-{m:02d}-10"][0] for y in range(2020, 2027) for m in (2, 5, 8, 11) if f"{y}-{m:02d}-10" < "2026-12-20"]
    for d in days:
        df = data._cached(f"liq_1550/{tk}/{d:%Y%m%d}", lambda: data._theta_call(lambda c: data._chain_frame(c.option_history_quote(
            symbol=tk, expiration="*", date=d.date(), interval="1m", start_time="15:50:00", end_time="15:50:00")), f"liq {tk} {d:%Y-%m-%d}"))
        if df is None or not len(df):
            continue
        df = df[(df.bid > 0) & (df.ask > df.bid)].assign(dte=lambda x: (x.expiration - d).dt.days, mon=lambda x: x.strike / px[d] - 1)
        for tgt in (7, 30):
            e = df.dte.unique(); e = e[np.argmin(np.abs(e - tgt))]
            x = df[(df.dte == e) & (((df.right == "P") & df.mon.between(-.06, -.03)) | ((df.right == "C") & df.mon.between(.03, .06)))]
            if len(x):
                rows.append(dict(tk=tk, d=d, dte=tgt, rel=((x.ask - x.bid) / ((x.ask + x.bid) / 2)).median(),
                                 usd=(x.ask - x.bid).median(), mid=((x.ask + x.bid) / 2).median(), n=len(x), exps=df.expiration.nunique()))
r = pd.DataFrame(rows)
r["yr"] = r.d.dt.year
pd.set_option("display.width", 200)
print(r.groupby(["tk", "dte"])[["rel", "usd", "mid", "n", "exps"]].median().round(3))
print(r.pivot_table(index=["tk", "dte"], columns="yr", values="rel", aggfunc="median").round(3))
