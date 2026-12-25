"""High IBKR borrow fee as a short signal (backlog: does a fee >= 100% predict underperformance on any >= $10 name, outside Reg SHO?).
Event: a ticker's IBorrowDesk fee crosses >= 100% (previous row < 100%) with shares available; at most one per ticker per 90 days.
Short at the first open after the fee date if open >= $10 and 20-day median dollar volume >= $1M (grouped panel, unadjusted;
windows spanning > 45 calendar days dropped as split gaps); 20 sessions, real fee of each held day /360 on the marked notional,
25 bp a side; raw and long-SPY hedged, and the reverse (long the stock, short SPY). Per-event daily paths to backend/_hifee_events_<raw|SPY-hedged|long-SPY-short>.parquet, read by
backend/sharpe3_round44b.py (SETS=hifee). EVENTS=regsho: Reg SHO joiner short lead events instead; EVENTS=followon: underwritten follow-on offering 8-Ks; EVENTS=rsplit: reverse splits. MINPX: minimum entry open (default 10). Reg SHO names are not excluded (the fee is the signal under test).
  deck-stack exec backend -- timeout 2h python -W ignore -m engine.experiments.high_fee_short"""
import os
import pandas as pd
from engine import data
from engine.experiments.gap_news import panel

HOLD, COST, FEE = 20, .0025, 100
B = pd.read_parquet(data.ROOT / "iborrowdesk" / "usa.parquet", columns=["ticker", "date", "fee", "available"])
B = B.groupby(["ticker", "date"], observed=True)[["fee", "available"]].max().reset_index()   # several conids: max
B["ticker"] = B.ticker.astype(str)
B["cross"] = (B.fee >= FEE) & (B.available > 0) & (B.groupby("ticker").fee.shift() < FEE)
E, last = [], {}
for t, d in B.loc[B.cross, ["ticker", "date"]].sort_values("date").itertuples(index=False):
    if t not in last or (d - last[t]).days > 90:
        E.append((t, d)); last[t] = d
print("fee crossings", len(E), flush=True)
SET = os.environ.get("EVENTS", "hifee")
if SET == "regsho":   # Reg SHO joiner lead (things_to_try): joiners >= $10, IBKR fee >= 100% and shares at entry
    R = pd.read_csv("engine/reports/regsho_lead_deep_rows.csv", parse_dates=["d"]).query("px >= 10 and fee0 >= 100 and av0 > 0")
    E, last = list(zip(R.t, R.d)), set(R.t)
if SET == "followon":   # underwritten follow-on offering 8-Ks (EDGAR full-text search), first per ticker per 90 days
    from engine.experiments import buyback_8k
    f = pd.concat(buyback_8k.month(str(m), '"underwritten public offering of common stock"') for m in pd.period_range("2019-10", "2026-11", freq="M"))
    f["t"] = f.name.str.extract(r"\(([A-Z]{1,5})[,)]")[0]
    E, last = [], {}
    for t, d in f.dropna().assign(d=lambda x: pd.to_datetime(x.filed)).sort_values("d")[["t", "d"]].itertuples(index=False):
        if t not in last or (d - last[t]).days > 90:
            E.append((t, d)); last[t] = d
    print("follow-on events", len(E), flush=True)
if SET == "rsplit":   # reverse splits (Polygon feed, as reverse_split.py), short at the first open > 10 days after execution
    sp = data._cached("splits_all", lambda: pd.DataFrame(data._polygon("/v3/reference/splits", limit=1000, **{"execution_date.gte": "2017-01-01"})))
    etf = data._cached("etfs_all", lambda: pd.DataFrame(data._polygon("/v3/reference/tickers", type="ETF", market="stocks", active="true", limit=1000)
                                                         + data._polygon("/v3/reference/tickers", type="ETF", market="stocks", active="false", limit=1000))).ticker
    rs = sp[(sp.split_to < sp.split_from) & ~sp.ticker.isin(etf) & ~sp.ticker.str.contains(r"[^A-Z]")].assign(d=lambda x: pd.to_datetime(x.execution_date))
    rs = rs[rs.d.between("2019-10-01", "2026-11-30")].drop_duplicates(["ticker", "d"])
    E, last = list(zip(rs.ticker, rs.d + pd.Timedelta(days=10))), set(rs.ticker)   # panel() drops rows within 10 days of a split
    print("reverse splits", len(E), flush=True)
MINPX = float(os.environ.get("MINPX", 10))
p = panel()
p = p[p.ticker.isin(last)]
p["dvol"] = (p.close * p.volume).groupby(p.ticker).transform(lambda v: v.shift().rolling(20, min_periods=10).median())
G = {t: x.set_index("date") for t, x in p.groupby("ticker")}
F = {t: x.set_index("date")[["fee"]] for t, x in B[B.ticker.isin(last)].groupby("ticker")}
spy = data.bars("SPY", "2015-01-01").adj_close
P = {"raw": [], "SPY-hedged": [], "long-SPY-short": []}
for t, d in E:
    w = G.get(t)
    if w is None or t not in F: continue
    w = w[w.index > d].iloc[:HOLD + 1]
    if w.empty or (w.index[0] - d).days > 7 or w.open.iloc[0] < MINPX or not w.dvol.iloc[0] >= 1e6 or (w.index[-1] - w.index[0]).days > 45:
        continue
    f = F[t].reindex(F[t].index.union(w.index)).ffill().reindex(w.index).fee
    o, c = w.open.iloc[0], w.close
    mark = c.shift(1).fillna(o) / o
    r = -(c / c.shift(1).fillna(o) - 1) * mark - f / 100 / 360 * pd.Series(w.index, w.index).diff().dt.days.fillna(1) * mark
    sp = spy.reindex(w.index).ffill()
    h = r + (sp / sp.shift(1) - 1).fillna(0) * mark
    lg = (c / c.shift(1).fillna(o) - 1) * mark - (sp / sp.shift(1) - 1).fillna(0) * mark   # reverse: long the stock, short SPY, no fee
    for k, x in (("raw", r), ("SPY-hedged", h), ("long-SPY-short", lg)):
        x = x.copy(); x.iloc[0] -= COST; x.iloc[-1] -= COST
        P[k].append(x)
for k, L in P.items():
    pd.concat(L, axis=1, keys=range(len(L))).to_parquet(f"_{SET}_events_{k}.parquet")
print("events traded", len(P["raw"]))
