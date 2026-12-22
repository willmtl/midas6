"""Continuous A/D-into-weakness score on all flagship picks: 21/42/126/252-session A/D line change (CLV x volume, / mean volume) minus price change, ranked within month.
Does the score (not just the 4x flag) predict pick excess return over SPY?"""
import json
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.auditor_scan import prices

M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
q = pd.DataFrame([dict(date=m["date"], ticker=x["ticker"], ret=x["ret"], spy=m["spy_ret"], conv=bool(x.get("conviction"))) for m in M for x in m["picks"] if x.get("ret") is not None])
q["ex"] = q.ret - q.spy
q0 = q
cache = {}
for L in (21, 42, 126, 252):
    print(f"=== window {L} sessions", flush=True)
    ad, pc = [], []
    for r in q0.itertuples():
        if r.ticker not in cache:
            try:
                cache[r.ticker] = prices(r.ticker, 2014)
            except Exception:
                cache[r.ticker] = pd.DataFrame()
        b = cache[r.ticker]
        w = b[b.index <= pd.Timestamp(r.date)].tail(L + 1) if not b.empty else b
        if len(w) < L - 3 or (w.high - w.low).eq(0).all():
            ad.append(np.nan); pc.append(np.nan); continue
        clv = ((w.close - w.low) - (w.high - w.close)) / (w.high - w.low).replace(0, np.nan)
        vol = w.volume * w.close / w.adj_close   # split-adjusted volume (raw volume jumps at a split inside the window)
        flow = (clv.fillna(0) * vol).iloc[1:]
        ad.append(flow.sum() / vol.mean() / len(flow))
        pc.append(w.adj_close.iloc[-1] / w.adj_close.iloc[0] - 1)
    q = q0.assign(ad=ad, pc=pc).dropna(subset=["ad"])
    q["n"] = q.groupby("date").ad.transform("size")
    q["score"] = q.groupby("date").ad.rank(pct=True) - q.groupby("date").pc.rank(pct=True)
    q["year"] = pd.to_datetime(q.date).dt.year
    print(f"{len(q)} picks with bars; conviction picks mean score {q[q.conv].score.mean():.2f} vs normal {q[~q.conv].score.mean():.2f}; raw A/D>0 & price<0 share conviction {((q.ad > 0) & (q.pc < 0))[q.conv].mean():.2f} normal {((q.ad > 0) & (q.pc < 0))[~q.conv].mean():.2f}")
    mm = q[q.n >= 3]
    c = mm.groupby("date").apply(lambda d: d.score.rank().corr(d.ex.rank())).dropna()
    for per, s in (("2016-19", c.index < "2020"), ("2020-22", (c.index >= "2020") & (c.index < "2023")), ("2023+", c.index >= "2023"), ("all", c.index > "")):
        x = c[s]
        print(f"{per}: within-month rank corr(score, excess) mean {x.mean():.3f}, t {x.mean() / (x.std() / np.sqrt(len(x))):.2f}, months {len(x)}")
    mm = mm.assign(b=mm.groupby("date").score.transform(lambda s: pd.qcut(s.rank(method="first"), 3, labels=False)))
    print("excess by within-month score tercile (0 low, 2 high):")
    print(mm.groupby("b").ex.agg(["size", "mean", "median"]).round(3).to_string())
    raw = (q.ad > 0) & (q.pc < 0)
    print(f"raw divergence (A/D>0, price<0): n {raw.sum()} mean ex {q[raw].ex.mean():.3f} median {q[raw].ex.median():.3f} | rest n {(~raw).sum()} mean {q[~raw].ex.mean():.3f} median {q[~raw].ex.median():.3f}")
