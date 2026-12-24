"""Execution realism + tails for the buyback-authorization lead (buyback_authsize.md): size >= 5% new-program 8-K, buy the
next session's open, sell its close, vs SPY. Official open/close (Polygon grouped day) vs what a non-auction order gets
from 1-minute bars (Polygon, raw): 09:31 (close of the 09:30 bar), 09:35 (close of 09:34), first-5-minute VWAP (typical
price x volume, 09:30-09:34); exit 15:55 (close of 15:54) or 15:59 (close of 15:58). SPY leg priced the same way.
Minute prices are trade prints, not quotes: no half spread in them, so nets also take 10 bp round trip.
Also: tails (trimmed, without top 5/10, worst, by year, IS < 2021 / OOS), dollar-volume buckets, and 2026-Q4 filings
for a forward paper log (EDGAR full-text search, not cached: the quarter is still open).
  deck-stack exec backend -- env PYTHONPATH=/app timeout 45m python -u -m engine.experiments.buyback_authsize_exec"""
import json, os, urllib.parse
import numpy as np, pandas as pd
import engine.data as D
from engine.experiments.orb_news import bars_1m

COST = .001
E = pd.read_csv(D.ROOT.parent / "reports/buyback_authsize_rows.csv", parse_dates=["filed"])
C = pd.read_parquet(D.ROOT / "backend/bb/grouped_close.parquet")
E["day"] = C.index[np.minimum(C.index.searchsorted(E.filed) + 1, len(C) - 1)]
E = E[(E.sz >= .05) & (E.mcap >= 1e9)].reset_index(drop=True)


def px(tk, day):
    """Official open/close + minute-bar entry/exit prices and day dollar volume, or None."""
    f = D.ROOT / "grouped" / f"{day.date()}.parquet"
    if not os.path.exists(f):
        return None
    g = pd.read_parquet(f).set_index("ticker")
    if tk not in g.index:
        return None
    try:
        b = bars_1m(tk, str(day.date()))
    except Exception:                                            # noqa: BLE001  no minute data: skip the trade
        return None
    if b is None or len(b) < 300:
        return None
    t = b.index.strftime("%H:%M")
    at = lambda h: b.close[t == h].iloc[0] if (t == h).any() else np.nan
    f5 = b[(t >= "09:30") & (t <= "09:34")]
    vw = ((f5.high + f5.low + f5.close) / 3 * f5.volume).sum() / f5.volume.sum() if f5.volume.sum() > 0 else np.nan
    o, c = g.at[tk, "open"], g.at[tk, "close"]
    return dict(open=o, e0931=at("09:30"), e0935=at("09:34"), evwap=vw, close=c, x1555=at("15:54"), x1559=at("15:58"),
                dv=c * g.at[tk, "volume"])


def tails(s):
    s = s.dropna()
    k = s.drop(s.nlargest(len(s) // 20).index).drop(s.nsmallest(len(s) // 20).index)
    return dict(n=len(s), mean=s.mean() * 1e4, med=s.median() * 1e4, trim=k.mean() * 1e4, no_top5=s.drop(s.nlargest(5).index).mean() * 1e4,
                no_top10=s.drop(s.nlargest(10).index).mean() * 1e4, worst=s.min() * 1e4, best=s.max() * 1e4,
                hit=(s > 0).mean() * 100, t=s.mean() / s.std() * len(s) ** .5)


def q4_filings():
    """2026-Q4 new-program 8-Ks so far (uncached), with parsed authorization and the latest panel market cap."""
    src = open(__file__.replace("buyback_authsize_exec.py", "asr_initial_delivery.py")).read()
    ns = {}
    exec(src[:src.index("NUM = re.compile")], ns)
    bsrc = open(__file__.replace("buyback_authsize_exec.py", "buyback_authsize.py")).read()
    exec(bsrc[bsrc.index("AMT = re.compile"):bsrc.index("qts = [")], ns)   # AMT, doc_text(), auth()
    out = []
    for q in ('"new share repurchase program"', '"new stock repurchase program"', '"new share repurchase authorization"',
              '"new stock repurchase authorization"'):
        h = json.loads(ns["get"]('https://efts.sec.gov/LATEST/search-index?' + urllib.parse.urlencode(dict(
            q=q, forms='8-K', dateRange='custom', startdt='2026-10-01', enddt='2026-12-31'))))['hits']['hits']
        out += [dict(id=x['_id'], cik=x['_source']['ciks'][0], name=x['_source']['display_names'][0],
                     filed=x['_source']['file_date'], ftype=x['_source'].get('file_type', '')) for x in h]
    H = pd.DataFrame(out).drop_duplicates("id")
    H = H[H.ftype.str.startswith(("8-K", "EX-99"))]
    H["ticker"] = H.name.str.extract(r"\(([A-Z]{1,5})[,)]")[0]
    rows = []
    for adsh, g in H.dropna(subset=["ticker"]).groupby(H.id.str.split(":").str[0]):
        a = np.nanmax([ns["auth"](ns["doc_text"](x.id, x.cik)) for x in g.itertuples()] + [np.nan])
        rows.append(dict(ticker=g.ticker.iloc[0], filed=g.filed.iloc[0], auth=a))
    R = pd.DataFrame(rows)
    pn = pd.read_csv(D.ROOT / "backend/bb/buyback_panel.csv", parse_dates=["fd"]).sort_values("fd").groupby("t").last()
    R["mcap"] = R.ticker.map(pn.mcap)
    R["panel_date"] = R.ticker.map(pn.fd)
    R["sz"] = R.auth / R.mcap
    return R.sort_values("filed")


def main():
    pd.set_option("display.width", 250, "display.max_rows", 200)
    rows = []
    for i, r in E.iterrows():
        p, s = px(r.ticker, r.day), px("SPY", r.day)
        if p and s:
            rows.append(dict(ticker=r.ticker, filed=r.filed, day=r.day, sz=r.sz, mcap=r.mcap, oc_rows=r.oc) | p |
                        {f"spy_{k}": v for k, v in s.items()})
        if i % 100 == 0:
            print(i, len(E), flush=True)
    X = pd.DataFrame(rows)
    X.to_csv(D.ROOT.parent / "reports/buyback_authsize_exec_rows.csv", index=False)
    print(f"size >= 5%, mcap >= $1B: {len(E)} events, {len(X)} with minute bars ({X.day.min().date()}..{X.day.max().date()})")
    print(f"check official open->close vs SPY against the rows file: corr {X.oc_rows.corr(X.close / X.open - X.spy_close / X.spy_open):.3f}")

    print("\nslippage vs official price, bp (positive = worse for a buyer at entry / seller at exit):")
    sl = {"entry 09:31": X.e0931 / X.open - 1, "entry 09:35": X.e0935 / X.open - 1, "entry VWAP 09:30-09:35": X.evwap / X.open - 1,
          "exit 15:55": X.close / X.x1555 - 1, "exit 15:59": X.close / X.x1559 - 1}
    print(pd.DataFrame({k: (v * 1e4).describe(percentiles=[.05, .25, .5, .75, .95]) for k, v in sl.items()}).T.round(1).to_string())

    print("\nexcess over SPY (same timing for both legs), bp; net = minus 10 bp round trip:")
    res, legs = [], {}
    for en in ("open", "e0931", "e0935", "evwap"):
        for ex in ("close", "x1555", "x1559"):
            s = X[ex] / X[en] - 1 - (X[f"spy_{ex}"] / X[f"spy_{en}"] - 1) - COST
            legs[(en, ex)] = s
            res.append(dict(entry=en, exit=ex) | tails(s))
    print(pd.DataFrame(res).round(1).to_string(index=False))

    base, real = legs[("open", "close")], legs[("e0935", "x1555")]
    print("\ntails by period, net; official open->close | 09:35->15:55:")
    for per, m in (("IS < 2021", X.day < "2021"), ("OOS 2021+", X.day >= "2021"), ("all", X.day.notna())):
        a, b = tails(base[m]), tails(real[m])
        print(f"{per:10s} " + " | ".join(" ".join(f"{k} {v:.1f}" for k, v in d.items()) for d in (a, b)))
    print("\nby year, net median / mean bp (official | 09:35->15:55):")
    y = pd.DataFrame({"n": base.groupby(X.day.dt.year).size(), "off_med": base.groupby(X.day.dt.year).median() * 1e4,
                      "off_mean": base.groupby(X.day.dt.year).mean() * 1e4, "real_med": real.groupby(X.day.dt.year).median() * 1e4,
                      "real_mean": real.groupby(X.day.dt.year).mean() * 1e4})
    print(y.round(1).to_string())
    print("\nby day dollar volume (net bp; slippage entry 09:35 + exit 15:55, median):")
    X["dvb"] = pd.qcut(X.dv, 3, labels=["low", "mid", "high"])
    for b, g in X.groupby("dvb", observed=True):
        sp = ((sl["entry 09:35"] + sl["exit 15:55"])[g.index] * 1e4).median()
        print(f"{b:5s} ${g.dv.min() / 1e6:.0f}M-{g.dv.max() / 1e6:.0f}M  slip med {sp:.1f}  official " +
              " ".join(f"{k} {v:.1f}" for k, v in tails(base[g.index]).items() if k in ("n", "mean", "med", "no_top5")) +
              " | 09:35->15:55 " + " ".join(f"{k} {v:.1f}" for k, v in tails(real[g.index]).items() if k in ("mean", "med", "no_top5")))

    print("\n2026-Q4 new-program filings (forward paper log; size >= 5% and mcap >= $1B flagged):")
    try:
        R = q4_filings()
        R["qualifies"] = (R.sz >= .05) & (R.mcap >= 1e9)
        print(R.round(4).to_string(index=False))
    except Exception as ex:                                      # noqa: BLE001  EDGAR down: report and go on
        print("EDGAR fetch failed:", repr(ex)[:200])


if __name__ == "__main__":
    main()
