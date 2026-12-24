"""Round dividend-yield support: when a price drop pushes a payer's trailing 12-month yield up through a round level
(3%, 4%, ...), do income buyers step in? Compares forward returns after crossings of whole-percent levels against
crossings of half-percent levels and of every other 0.1% level (same mechanism, only the roundness differs).
Cached data only (engine/.cache dividends + bars), no fetch.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/yield_round.py [popular]"""
import re
import sys
import numpy as np
import pandas as pd
from engine.data import ROOT

H = (1, 5, 10, 20)
# `popular` mode: well-known dividend blue chips and dividend ETFs only (no small single-name high yielders)
POPULAR = set("""KO PEP JNJ PG MMM MO PM T VZ XOM CVX ABBV PFE MRK IBM O MCD WMT HD LOW TGT CAT KMB CL GIS CLX ED DUK SO NEE
D AEP XEL WEC ENB TRP BCE BNS TD RY BMO CM CNQ SU KMI WMB OKE EPD ET MPLX LYB DOW BMY AMGN CSCO INTC TXN QCOM AVGO JPM BAC
WFC USB PNC TFC MS GS BLK UPS LMT GD RTX ADP ITW EMR SBUX HSY MDT ABT SYY ADM NUE AFL TROW PRU MET CVS WBA KHC SPG VICI
PSA SCHD VYM HDV DVY SDY NOBL DGRO VIG SPYD DHS FDVV""".split())
SPLIT = pd.Timestamp("2016-01-01")  # IS = before, OOS = from


def latest(dir_, pat):
    out = {}
    for f in sorted((ROOT / dir_).glob("*.parquet")):
        m = re.match(pat, f.name)
        if m:
            out[m[1]] = f  # sorted: last one wins (latest fetch / longest window per same start)
    return out


def bars_files():
    best = {}
    for f in (ROOT / "bars").glob("*.parquet"):
        m = re.match(r"(.+)_(\d{4}-\d\d-\d\d)_(\d{4}-\d\d-\d\d)\.parquet$", f.name)
        if m:
            key = f.stat().st_size  # biggest = most history (some early-start files hold only the Polygon part)
            if m[1] not in best or key > best[m[1]][0]:
                best[m[1]] = (key, f)
    return {k: v[1] for k, v in best.items()}


def events(tk, bf, df_):
    b = pd.read_parquet(bf, columns=["open", "close", "adj_close"]).dropna()
    b = b[(b.close > 0) & (b.adj_close > 0)]
    d = pd.read_parquet(df_).drop_duplicates()
    d = d[d.cash_amount > 0]
    if len(b) < 300 or len(d) < 4:
        return []
    d["ex"] = pd.to_datetime(d.ex_dividend_date)
    d = d.groupby("ex").cash_amount.sum()
    # raw dividends to the split-adjusted basis: adj_close/close is the cumulative split factor (adj is split-only)
    sf = (b.adj_close / b.close).reindex(d.index, method="ffill")
    dadj = (d * sf).dropna()
    if len(dadj) < 4:
        return []
    daily = dadj.reindex(b.index.union(dadj.index), fill_value=0.0)
    ttm = daily.rolling("365D").sum().reindex(b.index)
    cnt = (daily > 0).astype(float).rolling("400D").sum().reindex(b.index)
    y = 100 * ttm / b.adj_close
    ret = b.adj_close.pct_change()
    ok = (cnt >= 4) & (b.index >= b.index[0] + pd.Timedelta(days=400)) & y.between(1, 12)
    # price-driven: same dividend sum as yesterday, stock down today
    drv = ok & np.isclose(ttm, ttm.shift(), rtol=1e-9, atol=0) & (ret < 0)
    yp, yc = y.shift().values, y.values
    lv = np.round(np.arange(1.0, 12.0, 0.1), 1)
    px = b.adj_close.values
    op = b.open.values * (b.adj_close / b.close).values
    rows = []
    idx = np.flatnonzero(drv.values)
    for i in idx:
        if i + 1 + max(H) >= len(px):
            continue
        for L in lv[(lv > yp[i]) & (lv <= yc[i])]:
            # fresh: yield stayed under L for the prior 20 sessions
            if i < 21 or np.nanmax(yc[i - 21:i]) >= L:
                continue
            kind = "whole" if abs(L - round(L)) < 1e-9 else "half" if abs(L * 2 - round(L * 2)) < 1e-9 else "other"
            r = {"tk": tk, "date": b.index[i], "level": L, "kind": kind, "y": yc[i], "dayret": ret.iloc[i]}
            for h in H:  # entry next open (signal needs today's close), exit close of day i+h
                r[f"r{h}"] = px[i + h] / op[i + 1] - 1
                r[f"c{h}"] = px[i + h] / px[i] - 1  # close-to-close, upper bound
            rows.append(r)
    return rows


def main():
    bf, dv = bars_files(), latest("dividends", r"(.+)_\d{6,8}\.parquet$")
    spy = pd.read_parquet(bf["SPY"], columns=["open", "close", "adj_close"])
    sa, so = spy.adj_close, spy.open * spy.adj_close / spy.close
    rows = []
    pop = sys.argv[1:] == ["popular"]
    for tk in sorted(set(bf) & set(dv) & (POPULAR if pop else set(bf))):
        try:
            rows += events(tk, bf[tk], dv[tk])
        except Exception as e:  # one bad file must not stop the scan
            print("skip", tk, e)
    ev = pd.DataFrame(rows)
    pos = sa.index.get_indexer(ev.date)
    ev, pos = ev[(pos >= 0) & (pos + 1 + max(H) < len(sa))], pos[(pos >= 0) & (pos + 1 + max(H) < len(sa))]
    for h in H:  # excess over SPY on the same entry/exit
        ev[f"x{h}"] = ev[f"r{h}"] - (sa.values[pos + h] / so.values[pos + 1] - 1)
    ev["period"] = np.where(ev.date < SPLIT, "IS", "OOS")
    ev.to_parquet(ROOT / f"yield_round_events{'_popular' if pop else ''}.parquet")
    print(f"events {len(ev)}  tickers {ev.tk.nunique()}  {ev.date.min():%Y-%m-%d}..{ev.date.max():%Y-%m-%d}")

    def stats(g, c):
        x = g[c].dropna()
        lo, hi = x.quantile([.01, .99])
        return pd.Series({"n": len(x), "median%": 100 * x.median(), "hit%": 100 * (x > 0).mean(),
                          "trim_mean%": 100 * x[(x >= lo) & (x <= hi)].mean(), "p10%": 100 * x.quantile(.1),
                          "p90%": 100 * x.quantile(.9)})
    pd.set_option("display.width", 200)
    for c in ["x1", "x5", "x10", "x20", "c5"]:
        print(f"\n== {c} (x = excess over SPY, entry next open; c = close-to-close raw)")
        print(ev.groupby(["period", "kind"]).apply(stats, c).round(2).to_string())
    print("\n== x10 median by level (whole levels), IS / OOS")
    w = ev[ev.kind == "whole"]
    print(w.groupby(["level", "period"]).x10.agg(["size", "median"]).unstack().round(4).to_string())
    print("\n== x10 median by year: whole minus other")
    yr = ev.assign(yr=ev.date.dt.year).groupby(["yr", "kind"]).x10.median().unstack()
    print((100 * (yr["whole"] - yr["other"])).round(2).to_string())
    # deeper check: does the price hold at the round-level price (low doesn't break it) more often?
    print("\n== share of events whose 20-day return > 0 by yield bucket (whole vs other)")
    ev["yb"] = pd.cut(ev.level, [1, 3, 5, 8, 12])
    print(ev.groupby(["yb", "kind"], observed=True).x20.agg(["size", "median", lambda s: (s > 0).mean()]).round(3)
          .to_string())


if __name__ == "__main__":
    main()
