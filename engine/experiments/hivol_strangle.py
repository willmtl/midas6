"""High-vol short strangles: sell a 0.20d put + 0.20d call on any cached stock whose 20-day realized vol is 60-80%,
held to expiry. Weekly entries (Friday close, 7 DTE) and monthly (first session, 30 DTE); fills at the bid less
$0.65/contract, settled on the expiry close. Per-trade return = (premium - payoff) / entry spot. Sliced by candidate
selection criteria (IV/RV, IV level, trend, earnings in window, 20d move, price) so the rules come from the data.
IS <= 2023, OOS 2024+. Run: DTE=7|30 python -m engine.experiments.hivol_strangle"""
import os
import numpy as np
import pandas as pd
from engine import data
from engine.backtest import Backtest, Ticker, pick

DTE = int(os.environ.get("DTE", 7))
LO, HI = 0.60, 0.80
ETFS = {"QQQ", "SPY", "IWM", "TLT", "GLD", "QLD", "TQQQ", "XSP", "XLE", "XLF", "XLI", "XLP", "XLV"}
bt = Backtest(universe=["QQQ"])
cfg, years = bt.cfg, range(bt.sessions[0].year, bt.sessions[-1].year + 1)
fee = cfg.costs.option_per_contract / 100
DAYS, COLS = {}, ["date", "expiration", "strike", "right", "bid", "ask", "close", "volume"]


def entry_chain(tk, year, max_dte=60):
    """Chains on the band entry sessions only (one ThetaData call each vs 12 monthly calls a year: ~5x faster).
    shortcut: the running year's file is never refreshed, delete hivol_chain/ to pick up new weeks."""
    f = data.ROOT / "hivol_chain" / str(DTE) / tk / f"{year}.parquet"
    if not f.exists():
        out = []
        for d in (x for x in DAYS[tk] if x.year == year):
            for sym, a, b in data._segments(tk, d.date().isoformat(), d.date().isoformat()):
                df = data._theta_call(lambda c: data._chain_frame(c.option_history_eod(
                    symbol=sym.replace(".", ""), expiration="*", max_dte=DTE + 5 if DTE <= 10 else 45,
                    start_date=d.date(), end_date=d.date())), f"chain {sym} {a}")
                if df is not None:
                    df["date"] = d
                    out.append(df[COLS])
        f.parent.mkdir(parents=True, exist_ok=True)
        _tmp = str(f) + ".tmp"
        (pd.concat(out, ignore_index=True) if out else pd.DataFrame(columns=COLS)).to_parquet(_tmp)
        os.replace(_tmp, f)
    return pd.read_parquet(f).astype({"date": "datetime64[ns]", "expiration": "datetime64[ns]", "strike": float,
                                      "bid": float, "ask": float})


data.chain_eod = entry_chain


def legs(t, d, S, exp_close):
    out = {}
    for right in ("P", "C"):
        r = pick(t.surface(d, right, bt.rate.get(d, 0)), 0.20, DTE, (0.10, 0.30), cfg.costs)
        if r is None:
            return None
        ix = t.close.index.searchsorted(r.expiration, side="right") - 1
        e = t.close.index[ix]
        if e <= d or e < r.expiration - pd.Timedelta(days=4) or r.expiration > t.close.index[-1] or any(d < s <= e for s in t.splits):
            return None                                   # no settlement close (incl. expiry past the data) or a split inside the trade
        X = t.close.iloc[ix]
        pay = max(r.strike - X, 0) if right == "P" else max(X - r.strike, 0)
        out[right] = ((r.bid - fee - pay) / S, r.iv, e)
    return out


rows, OUT = [], data.ROOT / "hivol" / str(DTE)            # per-ticker trades: a rerun resumes, retries only the skipped
OUT.mkdir(parents=True, exist_ok=True)
NEW = data.ROOT / "hivol_new.txt"                           # extra high-vol names from the bars screen, chains fetched on demand
for tk in sorted(set(os.listdir(data.ROOT / "chain_eod")) | set(NEW.read_text().split() if NEW.exists() else [])):
    if tk in ETFS:
        continue
    if (OUT / f"{tk}.csv").exists():
        rows += pd.read_csv(OUT / f"{tk}.csv", parse_dates=["d"]).to_dict("records")
        continue
    try:
        a = data.bars(tk)["adj_close"]
        band = (np.log(a).diff().rolling(20).std() * np.sqrt(252)).between(LO, HI)
        if band.sum() < 60:
            continue                                      # shortcut: <60 band days (mega caps in 2020 only) skip the slow chain load
        ix = a.index
        DAYS[tk] = [d for d, n in zip(ix[:-1], ix[1:]) if band[d] and (n.week != d.week if DTE <= 10 else n.month != d.month)]
        t = Ticker(tk, bt.spy_close, cfg, years)
    except Exception as x:
        print(f"skip {tk}: {x}", flush=True)
        continue
    rv = np.log(t.ind.adj).diff().rolling(20).std() * np.sqrt(252)
    idx = t.close.index
    entries = [d for d, n in zip(idx[:-1], idx[1:]) if (n.week != d.week if DTE <= 10 else n.month != d.month)]
    for d in entries:
        if d not in t.chain or not (LO <= rv.get(d, np.nan) <= HI):
            continue
        S, i = t.close[d], t.sidx[d]
        L = legs(t, d, S, None)
        if L is None:
            continue
        a = t.ind.adj
        rows.append(dict(tk=tk, d=d, S=S, rv=rv[d], piv=L["P"][1], civ=L["C"][1], put=L["P"][0], call=L["C"][0],
                         trend=a[d] > t.ind.ema50[d], ret20=a[d] / a.iloc[max(i - 20, 0)] - 1,
                         earn=bool(t.events and t.events.spans(i, t.sidx.get(L["P"][2])))))
    mine = [r for r in rows if r["tk"] == tk]
    _dst = OUT / f"{tk}.csv"
    _tmp = str(_dst) + ".tmp"
    pd.DataFrame(mine, columns=["tk", "d", "S", "rv", "piv", "civ", "put", "call", "trend", "ret20", "earn"]).to_csv(_tmp, index=False)
    os.replace(_tmp, _dst)
    print(tk, len(mine), flush=True)

df = pd.DataFrame(rows)
df["strangle"] = df.put + df.call
df["ivrv"] = (df.piv + df.civ) / 2 / df.rv
_dst = data.ROOT / f"hivol_strangle_{DTE}.csv"
_tmp = str(_dst) + ".tmp"
df.to_csv(_tmp, index=False)
os.replace(_tmp, _dst)


def tab(g, col="strangle"):
    x = g[col]
    return f"n {len(x):5d}  mean {x.mean() * 100:6.2f}%  t {x.mean() / x.std() * np.sqrt(len(x)):5.2f}  win {(x > 0).mean() * 100:4.0f}%"


IS, OOS = df[df.d <= "2023-12-31"], df[df.d > "2023-12-31"]
print(f"\nDTE {DTE}, rv20 {LO}-{HI}: per-trade return on spot  [all | IS <=2023 | OOS 2024+]")
for name, m in [("all strangles", slice(None)), ("put leg", "put"), ("call leg", "call")]:
    col = m if isinstance(m, str) else "strangle"
    print(f"  {name:28s} {tab(df, col)} | {tab(IS, col)} | {tab(OOS, col)}")
feats = {"ivrv": [0, 0.9, 1.1, 1.3, 9], "piv": [0, 0.6, 0.8, 1.0, 9], "ret20": [-9, -0.15, 0, 0.15, 9], "S": [0, 10, 30, 100, 1e9]}
for f, edges in feats.items():
    print(f"  by {f}")
    for k, g in df.groupby(pd.cut(df[f], edges), observed=True):
        gi, go = g[g.d <= "2023-12-31"], g[g.d > "2023-12-31"]
        print(f"    {str(k):28s} {tab(g)} | {tab(gi) if len(gi) > 1 else '':48s} | {tab(go) if len(go) > 1 else ''}")
for f in ("trend", "earn"):
    print(f"  by {f}")
    for k, g in df.groupby(f):
        print(f"    {str(k):28s} {tab(g)} | {tab(g[g.d <= '2023-12-31'])} | {tab(g[g.d > '2023-12-31'])}")

# book: each entry date, equal weight over that date's strangles, 1x notional (spot per strangle)
p = df.groupby("d").strangle.mean()
per = 52 if DTE <= 10 else 12
eq = (1 + p).cumprod()
nper = len(set(pd.DatetimeIndex(bt.sessions).to_period("W" if DTE <= 10 else "M")))
cagr = eq.iloc[-1] ** (per / nper) - 1                     # over all calendar periods (idle ones in cash), not only traded ones
print(f"\nbook 1x: CAGR {cagr * 100:.1f}%  Sharpe {p.mean() / p.std() * np.sqrt(per):.2f}  maxDD {(eq / eq.cummax().clip(lower=1) - 1).min() * 100:.1f}%"
      f"  periods {len(p)} of {nper}  (QQQ wheel 31.31 / 1.83 / -9.56)")
