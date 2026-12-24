"""Sharpe-3 rounds 25-26 from sharpe3_straddle_fetch.py (_straddle/). Straddle = ATM call + put (strike nearest the underlying at entry), daily marks
at mid; the buyer pays the ask at entry and gets the bid at exit (the seller the reverse).
- round 25 pre-earnings straddle: buy 10 sessions before the last close before earnings, sell at that close (before the news). Daily stream =
  equal-weight mean of the daily returns of the open straddles.
- round 26 dispersion: each month-end, short the SPY straddle and long the 20 single-stock straddles, each sized to 1 vega (vol point); hold 21
  sessions. Daily P&L / total premium of the stock legs. Also the two legs alone. Writes _eq_straddle.csv for sharpe3.py."""
import glob, os, pathlib, pandas as pd
files = lambda p: [f for f in glob.glob(p) if os.path.getsize(f) > 4]  # 0 bytes = no data, 4-byte "STOP" = event skipped to save ThetaData time

def leg(f, long=True):
    d = pd.read_parquet(f)
    if d.empty:
        return None
    d["day"] = pd.to_datetime(d.underlying_timestamp.astype(str).str[:10])
    a, b = d.day.min(), d.day.max()
    e = d[d.day == a]
    both = e.groupby("strike").right.nunique() == 2
    k = (both[both].index.to_series() - e.underlying_price.iloc[0]).abs().idxmin()
    s = d[d.strike == k].groupby("day")[["bid", "ask", "vega"]].sum(min_count=2)  # call + put
    s = s[d[d.strike == k].groupby("day").right.nunique() == 2]
    if a not in s.index or b not in s.index or s.loc[a, "ask"] <= 0:
        return None
    v = (s.bid + s.ask) / 2
    v[a], v[b] = (s.ask[a], s.bid[b]) if long else (s.bid[a], s.ask[b])  # trade prices at entry and exit
    return v, s.loc[a, "vega"], a, b

out = {}
for side, sg in (("long", 1), ("short", -1)):  # short = sell 10 sessions before, buy back at the last close before the news
    R, ev = {}, []
    for f in files("engine/.cache/backend/straddle/earn_*.parquet"):
        x = leg(f, sg > 0)
        if x:
            v, _, a, b = x
            R[f] = sg * v.pct_change().fillna(0)
            ev.append((a, sg * (v[b] / v[a] - 1), pathlib.Path(f).stem.split("_")[1]))
    out[f"pre-earnings {side} straddle"] = pd.DataFrame(R).mean(1)
    ev = pd.DataFrame(ev, columns=["entry", "ret", "t"]).set_index("entry").sort_index()
    for lab, x in (("all", ev), ("IS 2020-22", ev[:"2022"]), ("OOS 2023+", ev["2023":])):
        print(f"pre-earnings {side} events {lab:11} n {len(x)} mean {x.ret.mean():+.3f} median {x.ret.median():+.3f} win {(x.ret > 0).mean():.2f} p5 {x.ret.quantile(.05):+.3f} p95 {x.ret.quantile(.95):+.3f}")

D = {}
for f in files("engine/.cache/backend/straddle/disp_*.parquet"):
    _, t, a = pathlib.Path(f).stem.split("_")
    x = leg(f, long=t != "SPY")
    if x:
        D.setdefault(a, {})[t] = x
idx = pd.DatetimeIndex(sorted({d for m in D.values() for x in m.values() for d in x[0].index}))
pnl = {k: pd.Series(0., index=idx) for k in ("dispersion", "short SPY straddle", "long stock straddles")}
for a, m in D.items():
    if "SPY" not in m or len(m) < 11:
        continue
    cap = pd.Series([x[0].iloc[0] / x[1] for t, x in m.items() if t != "SPY"]).mean()  # premium of the 1-vega stock book
    for t, (v, vega, _, _) in m.items():
        p = v.diff().fillna(0) / vega / cap * (-1 if t == "SPY" else 1 / (len(m) - 1))
        pnl["dispersion"] = pnl["dispersion"].add(p, fill_value=0)
        pnl["short SPY straddle" if t == "SPY" else "long stock straddles"] = pnl["short SPY straddle" if t == "SPY" else "long stock straddles"].add(p, fill_value=0)
for k in pnl:
    out[k] = pnl[k]
out = pd.DataFrame(out).fillna(0)
out.to_csv("_eq_straddle.csv")
sr = lambda x: x.mean() / x.std() * 252 ** .5
for k in out:
    x = out[k]["2020-03-03":]
    print(f"{k:22} S IS {sr(x[:'2022']):5.2f} OOS {sr(x['2023':]):5.2f} by year {dict((y, round(sr(v), 2)) for y, v in x.groupby(x.index.year))}")
