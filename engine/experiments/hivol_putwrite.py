"""High-vol put writing as a standalone book (no wheel). Out-of-sample check of the hivol_strangle lead:
sell a 7 DTE 0.20-delta put at the Friday close on stocks whose 20-day realized vol is 60-80%, held to the expiry
close, fill at the bid less $0.65/contract. Rule frozen from the first 39 names: put IV 0.8-1.0 or 20d move <= -15%.

Universe: point-in-time screen of every cached Polygon daily-bar ticker (delisted included), weekly: RV20 in band,
close >= $5, 20d median dollar volume >= $20M, ETFs/ETNs out. Old names = the 99 tickers of the first study;
new names = the top NEW by screened weeks, chains fetched for screened months only (one ThetaData run at a time).
Book: cash-secured, equal notional 1/N per name, max N names per week (most liquid first), idle slots in cash.
IS <= 2023, OOS 2024+. Run: NEW=200 python -m engine.experiments.hivol_putwrite"""
import datetime as dt
import glob
import json
import os
import numpy as np
import pandas as pd
from engine import data
from engine.backtest import Backtest, Ticker, pick
from engine.experiments.income_etfs import total_return

DTE, LO, HI = 7, 0.60, 0.80
NNEW = int(os.environ.get("NEW", 200))
OLD = set("""AAPL ABBV ABT ACB ADBE AMAT AMD AMZN ARE AVGO AXP BAC BLDP BRK.B CAT CHRD CIVI CMI COST CPA CRH CRM CSCO CVX
DASH DIS DQ DRUG FHN FSM GE GHRS GLD GOOGL GS HD IBM INSP IPI IRBT IWM JNJ JPM KBH KO LAC LIN LLY LPG MA MCD META MNST
MRK MS MSEX MSFT MU NFLX NVDA NXT OLO ORCL PEP PG PLTR PM PSNL QCOM QLD QQQ RHI RIO RKLB RVMD SNDK SPY STNE SVM TCOM TLT
TMO TQQQ TSLA TXN UNH V VFF VLY WDAY WFC WMT XLE XLF XLI XLP XLV XOM XSP""".split())
ETFS = {"QQQ", "SPY", "IWM", "TLT", "GLD", "QLD", "TQQQ", "XSP", "XLE", "XLF", "XLI", "XLP", "XLV"}
C = data.ROOT


def bars_file(tk):                                        # newest cached daily bars (data.bars keys on yesterday: refetch)
    fs = [(f.rsplit("_", 2)[2], f.rsplit("_", 2)[1], f) for f in glob.glob(str(C / "bars" / f"{tk}_*_*.parquet"))
          if f.rsplit("_", 2)[1] <= "2019-12-01"]
    return max(fs, key=lambda x: (x[0], [-ord(c) for c in x[1]]))[2] if fs else None


data.bars = lambda tk, start="2019-01-01", end=None: pd.read_parquet(bars_file(tk))


def ref(kind, tks=()):                                   # Polygon reference data, cached as JSON
    fp = C / f"hivol_ref_{kind}.json"
    out = json.loads(fp.read_text()) if fp.exists() else ([] if kind == "funds" else {})
    if kind == "funds" and not out:
        out = [r["ticker"] for t in ("ETF", "ETN", "ETV", "ETS") for a in ("true", "false")
               for r in data._polygon("/v3/reference/tickers", type=t, market="stocks", active=a, limit=1000)]
    for tk in set(tks) - set(out):                        # sector = SIC description
        try:
            j = json.loads(data._get(f"https://api.polygon.io/v3/reference/tickers/{tk}?apiKey={os.environ['POLYGON_API_KEY']}"))
            out[tk] = j.get("results", {}).get("sic_description") or "?"
        except Exception:
            out[tk] = "?"
    _tmp = fp.with_name(fp.name + ".tmp")
    _tmp.write_text(json.dumps(out))
    os.replace(_tmp, fp)
    return out


# 1. point-in-time screen (Friday = last session of the week)
SCREEN = C / "hivol_screen.parquet"
if not SCREEN.exists():
    funds, out = set(ref("funds")), []
    for f in glob.glob(str(C / "bars" / "*.parquet")):
        tk = os.path.basename(f).rsplit("_", 2)[0]
        if tk in funds or tk != tk.upper() or f != bars_file(tk):
            continue
        b = pd.read_parquet(f, columns=["close", "volume", "adj_close"])
        if len(b) < 60:
            continue
        rv = np.log(b.adj_close).diff().rolling(20).std() * np.sqrt(252)
        dv = (b.close * b.volume).rolling(20).median()
        idx = b.index
        fri = idx[:-1][idx[:-1].isocalendar().week.to_numpy() != idx[1:].isocalendar().week.to_numpy()]
        x = pd.DataFrame({"rv": rv, "dv": dv, "S": b.close}).loc[fri]
        x = x[(x.index >= "2020-01-01") & x.rv.between(LO, HI) & (x.S >= 5) & (x.dv >= 20e6)]
        if len(x):
            out.append(x.assign(tk=tk))
    _tmp = str(SCREEN) + ".tmp"
    pd.concat(out).rename_axis("d").reset_index().to_parquet(_tmp)
    os.replace(_tmp, SCREEN)
scr = pd.read_parquet(SCREEN)
cnt = scr[~scr.tk.isin(OLD) & (scr.d <= "2023-12-31")].groupby("tk").size().sort_values(ascending=False)   # pick new names on IS weeks only
NEWS = list(cnt.index[:NNEW])
months = scr.assign(m=scr.d.dt.to_period("M")).groupby("tk").m.apply(set).to_dict()
print(f"screen: {scr.tk.nunique()} names, {len(scr)} name-weeks; new picked {len(NEWS)} "
      f"({cnt.iloc[:NNEW].sum()} name-weeks, {sum(len(months[t]) for t in NEWS)} months to fetch)", flush=True)
if os.environ.get("SCREEN_ONLY"):
    print(cnt.head(40).to_dict(), cnt.describe().round(0).to_dict())
    raise SystemExit


def month_chain(tk, m):
    today = pd.Timestamp.now(tz="America/New_York").date()   # NY date, not host/UTC

    def build():
        s, e = m.start_time.date(), min(m.end_time.date(), today - dt.timedelta(days=1))
        out = []
        for sym, a, b in data._segments(tk, s, e):
            df = data._theta_call(lambda c: data._chain_frame(c.option_history_eod(
                symbol=sym.replace(".", ""), expiration="*", max_dte=12, start_date=dt.date.fromisoformat(a),
                end_date=dt.date.fromisoformat(b))), f"chain_eod {sym} {a}")
            if df is not None:
                df["date"] = pd.to_datetime(df["created" if "created" in df else "timestamp"]).dt.tz_localize(None).dt.normalize()
                out.append(df[["date", "expiration", "strike", "right", "bid", "ask", "close", "volume"]])
        return pd.concat(out, ignore_index=True) if out else pd.DataFrame(columns=["date", "expiration", "strike", "right", "bid", "ask", "close", "volume"])
    return data._cached(f"chain_eod_m/{tk}/{m}_dte12", build, final=m.end_time.date() < today)   # partial month: no cache


def chain_eod(tk, year, max_dte=60):                      # cached full year if any, else only the screened months
    for suf in ("_dte12", ""):
        fp = C / "chain_eod" / tk / f"{year}{suf}.parquet"
        if fp.exists():
            df = pd.read_parquet(fp)
            break
    else:
        ms = [m for m in sorted(months.get(tk, ())) if m.year == year and tk not in OLD]   # old names: cached years only
        df = pd.concat([month_chain(tk, m) for m in ms], ignore_index=True) if ms else pd.DataFrame(
            columns=["date", "expiration", "strike", "right", "bid", "ask", "close", "volume"])
    return df.astype({"date": "datetime64[ns]", "expiration": "datetime64[ns]", "strike": float, "bid": float, "ask": float})


data.chain_eod = chain_eod
bt = Backtest(universe=["QQQ"])
cfg = bt.cfg
fee = cfg.costs.option_per_contract / 100

# 2. trades: every screened Friday of old + new names (per-ticker CSV: a rerun resumes)
OUT = C / "hivol_put" / str(DTE)
OUT.mkdir(parents=True, exist_ok=True)
rows = []
for tk in sorted((OLD - ETFS) & set(scr.tk)) + NEWS:
    fp = OUT / f"{tk}.csv"
    if fp.exists():
        rows += pd.read_csv(fp, parse_dates=["d"]).to_dict("records")
        continue
    if os.environ.get("CACHED_ONLY"):                     # report on the names done so far, no fetch
        continue
    s = scr[scr.tk == tk].set_index("d")
    years = sorted({d.year for d in s.index})
    try:
        t = Ticker(tk, bt.spy_close, cfg, years)
    except Exception as x:
        print(f"skip {tk}: {x}", flush=True)
        continue
    mine = []
    for d in s.index:
        if d not in t.chain or d not in t.sidx:
            continue
        S, i = t.close[d], t.sidx[d]
        r = pick(t.surface(d, "P", bt.rate.get(d, 0)), 0.20, DTE, (0.10, 0.30), cfg.costs)
        if r is None:
            continue
        ix = t.close.index.searchsorted(r.expiration, side="right") - 1
        e = t.close.index[ix]
        if e <= d or e < r.expiration - pd.Timedelta(days=4) or (r.expiration - d).days > 12 or any(d < x <= e for x in t.splits):
            continue                                      # no settlement close, no weekly, or a split inside the trade
        a = t.ind.adj
        mine.append(dict(tk=tk, d=d, S=S, rv=s.rv[d], dv=s.dv[d], piv=r.iv, K=r.strike,
                         put=(r.bid - fee - max(r.strike - t.close.iloc[ix], 0)) / S,
                         ret20=a[d] / a.iloc[max(i - 20, 0)] - 1,
                         earn=bool(t.events and t.events.spans(i, t.sidx.get(e)))))
    _tmp = str(fp) + ".tmp"
    pd.DataFrame(mine, columns=["tk", "d", "S", "rv", "dv", "piv", "K", "put", "ret20", "earn"]).to_csv(_tmp, index=False)
    os.replace(_tmp, fp)
    rows += mine
    print(tk, len(mine), flush=True)

df = pd.DataFrame(rows)
df["new"] = ~df.tk.isin(OLD)
df["rule"] = df.piv.between(0.8, 1.0) | (df.ret20 <= -0.15)
df["oos"] = df.d > "2023-12-31"
sic = ref("sic", df.tk.unique())
df["sector"] = df.tk.map(sic)
_dst = C / "hivol_putwrite.csv"
_tmp = str(_dst) + ".tmp"
df.to_csv(_tmp, index=False)
os.replace(_tmp, _dst)


def tab(x):
    return f"n {len(x):5d} mean {x.mean() * 100:6.2f}% t {x.mean() / x.std() * np.sqrt(len(x)):5.2f} win {(x > 0).mean() * 100:3.0f}%" if len(x) > 1 else ""


print(f"\ntrades: old {df[~df.new].tk.nunique()} names {(~df.new).sum()}, new {df[df.new].tk.nunique()} names {df.new.sum()}")
print("per-trade put return on spot   [IS <=2023 | OOS 2024+]")
for grp, g0 in (("old", df[~df.new]), ("new", df[df.new])):
    for name, m in [("all", slice(None)), ("iv 0.6-0.8", g0.piv.between(0.6, 0.8, "left")), ("iv 0.8-1.0", g0.piv.between(0.8, 1.0)),
                    ("iv 1.0-1.2", g0.piv.between(1.0, 1.2, "right")), ("ret20<=-15%", g0.ret20 <= -0.15), ("RULE", g0.rule),
                    ("RULE no earn", g0.rule & ~g0.earn), ("RULE earn", g0.rule & g0.earn), ("not rule", ~g0.rule)]:
        g = g0[m]
        print(f"  {grp} {name:14s} {tab(g[~g.oos].put):46s} | {tab(g[g.oos].put)}")

# 3. book on new names only, frozen rule
weeks = pd.DatetimeIndex(sorted({d for d in pd.DatetimeIndex(bt.sessions)
                                  if d >= pd.Timestamp("2020-01-01")})).to_series().groupby(lambda d: (d.isocalendar()[0], d.isocalendar()[1])).max()
weeks = pd.DatetimeIndex(weeks.values)[:-1]


def stats(p):
    eq = (1 + p).cumprod()
    return (eq.iloc[-1] ** (52 / len(p)) - 1) * 100, p.mean() / p.std() * np.sqrt(52), (eq / eq.cummax().clip(lower=1) - 1).min() * 100


def book(g, N):
    g = g.sort_values("dv", ascending=False).groupby("d").head(N)
    return g.groupby("d").put.sum().div(N).reindex(weeks, fill_value=0.0), g


q = total_return("QQQ", "2019-01-01")[0].reindex(weeks)   # total return: bars close is price-only (CBOE PUT/WPUT are TR)
bench = {"QQQ B&H": q.pct_change().shift(-1).fillna(0)}
for k in ("WPUT", "PUT"):
    s = pd.read_csv(C / "cboe" / f"{k}.csv", index_col=0, parse_dates=True).iloc[:, 0]
    s = s.reindex(weeks, method="ffill")
    bench[k + " (SPX)"] = s.pct_change().shift(-1).fillna(0)
new = df[df.new]
print("\nbook (new names, frozen rule): CAGR / Sharpe / maxDD   [all | IS | OOS], weekly, cash idle at 0%")
res = {}
for N in (5, 10, 20):
    for skip in (False, True):
        p, g = book(new[new.rule & (~new.earn if skip else True)], N)
        res[N, skip] = (p, g)
        print(f"  N {N:2d} {'skip earn' if skip else 'with earn':9s} " + " | ".join(
            "%5.1f%% %5.2f %6.1f%%" % stats(x) for x in (p, p[p.index <= "2023-12-31"], p[p.index > "2023-12-31"]))
              + f"  avg names {g.groupby('d').size().reindex(weeks, fill_value=0).mean():.1f}")
for N in (10,):
    p, _ = book(new[new.piv.between(0.6, 0.8, "left") & ~new.earn], N)
    print(f"  N 10 iv 0.6-0.8 skip   " + " | ".join("%5.1f%% %5.2f %6.1f%%" % stats(x) for x in (p, p[p.index <= "2023-12-31"], p[p.index > "2023-12-31"])))
    p, _ = book(new[new.piv.between(1.0, 1.2, "right") & ~new.earn], N)
    print(f"  N 10 iv 1.0-1.2 skip   " + " | ".join("%5.1f%% %5.2f %6.1f%%" % stats(x) for x in (p, p[p.index <= "2023-12-31"], p[p.index > "2023-12-31"])))
    p, _ = book(df[~df.new & df.rule & ~df.earn], N)
    print(f"  N 10 OLD names skip    " + " | ".join("%5.1f%% %5.2f %6.1f%%" % stats(x) for x in (p, p[p.index <= "2023-12-31"], p[p.index > "2023-12-31"])))
for k, p in bench.items():
    print(f"  {k:22s} " + " | ".join("%5.1f%% %5.2f %6.1f%%" % stats(x) for x in (p, p[p.index <= "2023-12-31"], p[p.index > "2023-12-31"])))

p, g = res[10, True]
print("\nN 10 skip earn by year:", " ".join(f"{y}:{((1 + x).prod() - 1) * 100:+.1f}%" for y, x in p.groupby(p.index.year)))
print("  QQQ by year:         ", " ".join(f"{y}:{((1 + x).prod() - 1) * 100:+.1f}%" for y, x in bench["QQQ B&H"].groupby(p.index.year)))
print(f"  worst weeks: " + ", ".join(f"{d:%Y-%m-%d} {v * 100:.1f}%" for d, v in p.nsmallest(5).items()))
w = g.nsmallest(5, "put")
print("  worst single trades (on spot): " + ", ".join(f"{r.tk} {r.d:%Y-%m-%d} {r.put * 100:.0f}%" for r in w.itertuples()))
print(f"  all new rule trades worst {new[new.rule].put.min() * 100:.0f}%, 1st pct {new[new.rule].put.quantile(0.01) * 100:.1f}%")
sec = g.groupby("sector").put.agg(["size", "sum"]).sort_values("size", ascending=False)
print("  sectors (trades, sum ret):", "; ".join(f"{k[:28]} {int(r['size'])} {r['sum'] * 100:+.0f}%" for k, r in sec.head(8).iterrows()))
mx = g.groupby(["d", "sector"]).size().groupby("d").max()
print(f"  max same-sector names in one week {mx.max()} (median {mx.median():.0f}); weeks with >=5: {(mx >= 5).sum()}")
