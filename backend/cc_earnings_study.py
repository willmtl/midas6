#!/usr/bin/env python3
"""BUY 4 WEEKS BEFORE EARNINGS, SELL THE CALL THE DAY BEFORE (user: "we buy 4 weeks before earning, sell covered call
the day before earning"). Top-20 megacaps, every EODHD earnings report with real Polygon option closes (2022-10+):
buy at close t-21 (t = report day), on t-1 sell the first call expiring after the report at ATM / +5% / +10% of the raw
spot, hold to that expiry. Covered vs hold over the same days; also the pre-earnings drift (t-21 -> t-1) vs SPY.
Run:  deck-stack exec celery-worker -- python -u /app/cc_earnings_study.py
"""
import sys
sys.path.insert(0, "/app")
import datetime as dt
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
from cc_top20_study import TOP20, FRIC
from api.tasks import _polygon_get, _polygon_paginate, _eodhd_get, _eodhd_sym
from core.models import Candle

BUFS = (0.0, 0.05, 0.10)
LEAD = 20                       # trading days held before t-1


def raw(tk, day):
    d = _polygon_get(f"/v2/aggs/ticker/{tk.replace('-', '.')}/range/1/day/{day}/{day}", adjusted="false")
    return d["results"][0]["c"] if d and d.get("results") else None


def calls(w):
    S0 = raw(w["tk"], w["tm1"])
    if not S0:
        return []
    rd = dt.date.fromisoformat(w["report"])
    cs = _polygon_paginate("/v3/reference/options/contracts", cap=2000, underlying_ticker=w["tk"].replace("-", "."),
                           as_of=w["tm1"], contract_type="call", limit=1000,
                           **{"expiration_date.gt": w["report"], "expiration_date.lte": str(rd + dt.timedelta(days=24)),
                              "strike_price.gte": S0 * 0.97, "strike_price.lte": S0 * 1.13})
    if not cs:
        return []
    exp = min(c["expiration_date"] for c in cs)
    cs = [c for c in cs if c["expiration_date"] == exp]
    ed = dt.date.fromisoformat(exp)                  # settle on the last session on/before expiry (holiday expiries)
    ST = next((p for k in range(5) if (p := raw(w["tk"], str(ed - dt.timedelta(days=k))))), None)
    out = []
    for B in BUFS:
        c = min(cs, key=lambda c: abs(c["strike_price"] - S0 * (1 + B)))
        if abs(c["strike_price"] / S0 - 1 - B) > 0.025:
            continue
        d = _polygon_get(f"/v2/aggs/ticker/{c['ticker']}/range/1/day/{w['tm1']}/{w['tm1']}", adjusted="false")
        if d and d.get("results") and ST:
            out.append(dict(w, B=B, exp=exp, S0=S0, ST=ST, K=c["strike_price"], prem=d["results"][0]["c"]))
    return out


def main():
    px = pd.DataFrame.from_records(list(Candle.objects.filter(ticker__in=TOP20 + ["SPY"], interval="1d", date__gte="2022-06-01")
                                        .values_list("ticker", "date", "close")), columns=["tk", "date", "close"])
    px = px.pivot(index="date", columns="tk", values="close").sort_index().astype(float)
    dates = pd.to_datetime(px.index)
    work = []
    evs = [(tk, e["reportDate"]) for tk in TOP20     # EarningsEvent table may be empty: read EODHD directly, no DB writes
           for e in (_eodhd_get(f"fundamentals/{_eodhd_sym(tk)}", filter="Earnings::History") or {}).values()
           if e.get("reportDate") and e.get("epsActual") is not None and e["reportDate"] >= "2022-11-01"]
    for tk, rd in evs:
        t = int(dates.searchsorted(pd.Timestamp(rd)))
        if t - 1 - LEAD < 0 or t + 20 >= len(dates):
            continue
        work.append(dict(tk=tk, report=str(rd), e=t - 1 - LEAD, t1=t - 1, tm1=str(dates[t - 1].date()), xday=str(dates[t + 5].date())))
    print("events", len(work))
    with ThreadPoolExecutor(10) as ex:
        rows = [r for rs in ex.map(calls, work) for r in rs]
    df = pd.DataFrame(rows)
    df["x"] = [int(dates.searchsorted(pd.Timestamp(e), side="right")) - 1 for e in df.exp]
    c = lambda r, i: px.at[px.index[i], r.tk]
    df["hold"] = [c(r, r.x) / c(r, r.e) - 1 for r in df.itertuples()]
    df["pre"] = [c(r, r.t1) / c(r, r.e) - 1 for r in df.itertuples()]
    df["pre_spy"] = [px.SPY.iloc[r.t1] / px.SPY.iloc[r.e] - 1 for r in df.itertuples()]
    df = df[(df.ST / df.S0 / (df.apply(lambda r: c(r, r.x) / c(r, r.t1), axis=1)) - 1).abs() < 0.2]   # split inside the cycle
    df["opt"] = (df.prem * (1 - FRIC) - (df.ST - df.K).clip(lower=0)) / df.S0          # call leg per $ of stock at t-1
    df["excess"] = df.opt * (1 + df.pre)                                               # per $ invested at t-21
    df["called"] = df.ST > df.K
    pd.set_option("display.width", 200)
    print("\n== per event, % (excess = covered - hold), n events ==")
    for B, g in df.groupby("B"):
        m = g.groupby(g.report.str[:7])["excess"].mean()
        print(f"call +{B:.0%}: n={len(g)}  prem {100*(g.prem/g.S0).mean():.2f}%  hold {100*g.hold.mean():.2f}  "
              f"covered {100*(g.hold+g.excess).mean():.2f}  excess {100*g.excess.mean():.2f} (t={m.mean()/(m.std()/np.sqrt(len(m))):.1f})  "
              f"win {100*(g.excess>0).mean():.0f}%  called {100*g.called.mean():.0f}%")
    g = df[df.B == df.B.min()].drop_duplicates(["tk", "report"])
    print(f"\npre-earnings drift t-21->t-1: stock {100*g.pre.mean():.2f}%  SPY {100*g.pre_spy.mean():.2f}%  "
          f"excess {100*(g.pre-g.pre_spy).mean():.2f}% (t={(g.pre-g.pre_spy).mean()/((g.pre-g.pre_spy).std()/np.sqrt(len(g))):.1f}, n={len(g)})")
    d = df[df.B == 0.05].assign(hold=100 * df.hold, excess=100 * df.excess, pre=100 * df.pre).sort_values("report")
    print("\n== +5% call, per event ==")
    print(d[["report", "tk", "S0", "K", "prem", "exp", "ST", "pre", "hold", "excess"]].round(2).to_string(index=False))


if __name__ == "__main__":
    main()
