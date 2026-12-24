"""Big buyback authorization: catch the overnight gap by entering in extended hours right after the 8-K is accepted.
Events as buyback_authsize_lag (authorization >= 5% of market cap, market cap >= $1B, trade session td = session after the
filing session). Acceptance time = EDGAR index-headers ACCEPTANCE-DATETIME (cached edgar/accept/). Bars = Polygon 5-minute
aggregates with pre/post market (cached bars5m_ext/). Entry = open of the first bar starting >= acceptance + 5 min (and
later fixed times), exit = td regular close; excess vs SPY over the same window. Extended-hours spreads are wide: net shown
at 10 bp (regular) and 40 bp (extended-hours entry).
  deck-stack exec backend -- python -u -m engine.experiments.buyback_authsize_ext"""
import re
import numpy as np, pandas as pd
import engine.data as D

src = open(__file__.replace("buyback_authsize_ext.py", "asr_initial_delivery.py")).read()
exec(src[:src.index("NUM = re.compile")])   # get(), hits()
src = open(__file__.replace("_ext.py", ".py")).read()
exec(src[src.index("QS = "):src.index("AMT = ")])
H = []
for q in QS:
    for qt in [str(p) for p in pd.period_range("2016Q4", "2026Q3", freq="Q")]:
        try: H.append(hits(q, qt))
        except Exception as e: print("efts skip", q, qt, e, flush=True)
H = pd.concat(H).drop_duplicates("id")
H["ticker"] = H.name.str.extract(r"\(([A-Z]{1,5})[,)]")[0]
H["adsh"] = H.id.str.split(":").str[0]
H = H.dropna(subset=["ticker"]).assign(filed=lambda x: pd.to_datetime(x.filed)).drop_duplicates(["ticker", "filed"])

E = pd.read_csv(D.ROOT.parent / "reports/buyback_authsize_rows.csv", parse_dates=["filed"])
E = E[(E.sz >= .05) & (E.mcap >= 1e9)].dropna(subset=["oc"]).merge(H[["ticker", "filed", "adsh", "cik"]], on=["ticker", "filed"])
C = pd.read_parquet(D.ROOT / "backend/bb/grouped_close.parquet")
E["td"] = C.index[np.minimum(C.index.searchsorted(E.filed) + 1, len(C) - 1)]


def accepted(adsh, cik):
    def build():
        h = get(f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{adsh.replace('-', '')}/{adsh}-index-headers.html").decode("utf-8", "ignore")
        return pd.DataFrame({"a": [re.search(r"ACCEPTANCE-DATETIME\D*(\d{14})", h).group(1)]})
    return pd.Timestamp(D._cached(f"edgar/accept/{adsh}", build).a.iloc[0]).tz_localize("America/New_York")


def ext(tk, day):
    def build():
        sym = D._segments(tk, day, day)[0][0]
        rows = D._polygon(f"/v2/aggs/ticker/{sym}/range/5/minute/{day}/{day}", adjusted="false", limit=50000)
        df = pd.DataFrame(rows or [], columns=["t", "o", "c", "v"])
        return pd.DataFrame({"t": df.t, "open": df.o, "close": df.c, "volume": df.v})
    df = D._cached(f"bars5m_ext/{tk}/{day}", build, D._settled(day))
    return df.set_index(pd.to_datetime(df.t, unit="ms", utc=True).dt.tz_convert("America/New_York"))


def px(b, t):   # open of the first bar starting at or after t, if within 30 minutes
    b = b[b.index >= t]
    return b.open.iloc[0] if len(b) and b.index[0] - t <= pd.Timedelta("30min") else np.nan


out = []
for x in E.itertuples():
    try:
        a = accepted(x.adsh, x.cik)
        days = [d for d in C.index[(C.index >= a.normalize().tz_localize(None)) & (C.index <= x.td)]]
        s = pd.concat([ext(x.ticker, d.date()) for d in days]); m = pd.concat([ext("SPY", d.date()) for d in days])
    except Exception as e:
        print("skip", x.ticker, x.filed.date(), e, flush=True); continue
    td = x.td.tz_localize("America/New_York")
    end = td + pd.Timedelta("15h55min")
    sc, mc = s[s.index == end].close, m[m.index == end].close
    if not len(sc) or not len(mc): continue
    t0 = (a + pd.Timedelta("5min")).ceil("5min")
    r = dict(ticker=x.ticker, filed=x.filed, acc=a, oc=x.oc,
             win="pre" if a.hour * 60 + a.minute < 570 else "regular" if a.hour < 16 else "post" if a.hour < 20 else "late")
    prev = s[(s.index < t0) & (s.index.time >= pd.Timestamp("09:30").time()) & (s.index.time < pd.Timestamp("16:00").time())]
    r["move_at_entry"] = r["move_to_open"] = np.nan
    for lab, t in (("acc+5m", t0), ("acc+30m", t0 + pd.Timedelta("25min")), ("td 08:00", td + pd.Timedelta("8h")),
                   ("td 09:00", td + pd.Timedelta("9h")), ("td 09:30", td + pd.Timedelta("9h30min"))):
        if t < t0: r[lab] = np.nan; continue
        r[lab] = sc.iloc[0] / px(s, t) - mc.iloc[0] / px(m, t)
    b = s[s.index >= t0]
    r["entry_dollar_vol"] = (b.close * b.volume).iloc[0] if len(b) else np.nan
    if len(prev) and len(b):   # share of the move to td open already done at entry
        r["move_at_entry"] = b.open.iloc[0] / prev.close.iloc[-1] - 1; r["move_to_open"] = px(s, td + pd.Timedelta("9h30min")) / prev.close.iloc[-1] - 1
    out.append(r)
R = pd.DataFrame(out)
R.to_csv(D.ROOT.parent / "reports/buyback_authsize_ext_rows.csv", index=False)
print(f"events {len(E)}, with acceptance time and bars {len(R)}")
print(R.win.value_counts().to_string())
for per, pm in (("IS <=2020", R.filed <= "2020-12-31"), ("OOS 2021+", R.filed > "2020-12-31")):
    for w in ("pre", "regular", "post"):
        g = R[pm & (R.win == w)]
        if len(g) < 10: continue
        print(f"\n{per} accepted {w}: n {len(g)}, median entry-bar dollar volume ${g.entry_dollar_vol.median():,.0f}")
        for c in ("acc+5m", "acc+30m", "td 08:00", "td 09:00", "td 09:30"):
            v = g[c].dropna(); v = v[v.abs() < .5]
            if len(v) < 10: continue
            k = len(v) // 20; tr = np.sort(v)[k:len(v) - k].mean()
            cost = .001 if c == "td 09:30" else .004
            print(f"  entry {c:9s} n {len(v):4d} gross med {v.median():+.2%} mean {v.mean():+.2%} trim5% {tr:+.2%}"
                  f" | net {cost:.1%} med {v.median() - cost:+.2%} hit {(v > cost).mean():.0%}")

# same events only (an extended-hours bar within 30 min of acceptance + 5 min), pre + post filings together
S = R[R.win.isin(["pre", "post"]) & R["acc+5m"].notna() & (R["acc+5m"].abs() < .5)].copy()
S["y"] = S.filed.dt.year
print(f"\nsame events, pre + post filings, n {len(S)}; entry-bar dollar volume quantiles",
      S.entry_dollar_vol.quantile([.1, .25, .5, .75]).round(-3).tolist())
for per, pm in (("IS <=2020", S.filed <= "2020-12-31"), ("OOS 2021+", S.filed > "2020-12-31")):
    for c, cost in (("acc+5m", .004), ("acc+30m", .004), ("td 09:30", .001)):
        v = S.loc[pm, c].dropna(); k = len(v) // 20; tr = np.sort(v)[k:len(v) - k].mean()
        print(f"  {per} entry {c:9s} n {len(v):4d} net med {v.median() - cost:+.2%} trim5% {tr - cost:+.2%} worst5% {v.quantile(.05) - cost:+.2%}")
    g = S[pm]
    print(f"  {per} move at entry med {g.move_at_entry.median():+.2%}, move to td open med {g.move_to_open.median():+.2%}")
for lab, m in (("entry bar >= $100k", S.entry_dollar_vol >= 1e5), ("entry bar < $100k", S.entry_dollar_vol < 1e5)):
    v = S.loc[m & (S.filed > "2020-12-31"), "acc+5m"] - .004
    print(f"OOS {lab}: n {len(v)} net med {v.median():+.2%} mean {v.mean():+.2%}")
print("by year, entry acc+5m net 40 bp vs td 09:30 net 10 bp (medians):")
print(pd.DataFrame({"n": S.groupby("y").size(), "acc+5m": S.groupby("y")["acc+5m"].median() - .004,
                    "td 09:30": S.groupby("y")["td 09:30"].median() - .001}).round(4).to_string())
