"""Stock-offering (at-the-market) short, paper trade (Sharpe-3 round 44 lead: OOS 3.12 in the mix but tail-driven; backlog: paper-trade it).
Weekdays (Celery atm-paper-daily): record each 8-K "at-the-market offering" filed in the last --days whose stock passes the backtest filter
(last close >= $3, 20-day median dollar volume $1-10M, no entry for the ticker in 90 days) with today's IBKR fee and shares available
(kind=entry), and today's fee for each pending/open short (kind=fee), to an append-only ledger, then score it. A paper short opens at the
first open after it was recorded, only with IBKR shares and fee >= 10%; 21 sessions against long SPY at the mean of its fee marks, 25 bp a side.
Reverse splits (log 215 lead, src=rsplit): executed 10-14 days ago, close >= $3, 20-day median dollar volume >= $1M, any IBKR fee with shares;
plain short for 20 sessions, covered at the first close where the loss incl. fee reaches 10%.
  deck-stack exec backend -- python -u -m engine.experiments.atm_paper [--days 4]"""
import datetime as dt, json, os, sys
from unittest import mock
import pandas as pd
from engine import data
from engine.experiments import buyback_8k
from engine.experiments.auditor_scan import OUT, ibkr_borrow, paper_net, prices

PAPER = data.ROOT / "paper" / "atm_shorts.jsonl"
HOLD, COST, MIN_FEE = 21, .0025, 10
RS_HOLD, RS_STOP = 20, .10


def events(days):
    start = pd.Timestamp.today().normalize() - pd.Timedelta(days=days)
    with mock.patch.object(data, "_cached", lambda key, build: build()):   # the live month must not be cached
        f = pd.concat(buyback_8k.month(str(m), '"at-the-market offering"') for m in pd.period_range(start, pd.Timestamp.today(), freq="M"))
    f["ticker"] = f.name.str.extract(r"\(([A-Z]{1,5})[,)]")[0]
    f = f.dropna().assign(filed=lambda x: pd.to_datetime(x.filed))
    return f[f.filed >= start].sort_values("filed").drop_duplicates("ticker")


def rsplits():
    t = dt.date.today()
    sp = pd.DataFrame(data._polygon("/v3/reference/splits", limit=1000, **{"execution_date.gte": str(t - dt.timedelta(days=14)),
                                                                         "execution_date.lte": str(t - dt.timedelta(days=10))}))
    if sp.empty:
        return sp.assign(ticker=[], name=[], filed=[])
    etf = set(data._cached("etfs_all", lambda: pd.DataFrame(
        data._polygon("/v3/reference/tickers", type="ETF", market="stocks", active="true", limit=1000)
        + data._polygon("/v3/reference/tickers", type="ETF", market="stocks", active="false", limit=1000))).ticker)
    sp = sp[(sp.split_to < sp.split_from) & ~sp.ticker.isin(etf) & sp.ticker.str.fullmatch(r"[A-Z]{1,5}")]
    return sp.assign(name="reverse split " + sp.split_to.astype(str) + ":" + sp.split_from.astype(str), filed=pd.to_datetime(sp.execution_date)).drop_duplicates("ticker")


def liquid(tk, cap=1e7):
    b = data.bars(tk, str(dt.date.today() - dt.timedelta(days=60)))
    return len(b) >= 10 and b.close.iloc[-1] >= 3 and 1e6 <= (b.close * b.volume).tail(20).median() <= cap


def stop_net(px, fee):
    """(net, sessions, done) of a plain short from px's first open: covered at the first close where loss incl. fee >= RS_STOP, else after RS_HOLD."""
    d = (px.index - px.index[0]).days.values + 1
    pnl = -(px.adj_close / px.adj_open.iloc[0] - 1) - fee / 100 * d / 360
    h = min(RS_HOLD, len(px) - 1)
    hit = (pnl.iloc[:h + 1] <= -RS_STOP).values
    h = int(hit.argmax()) if hit.any() else h
    return pnl.iloc[h] - (COST if hit.any() else 0), h, hit.any() or h == RS_HOLD


def score(rows):
    fee = pd.DataFrame([r for r in rows if r.get("fee") is not None], columns=["ticker", "fee"]).groupby("ticker").fee.mean()
    spy, out = data.bars("SPY", "2026-01-01"), []
    for r in (r for r in rows if r["kind"] == "entry"):
        s = {k: r[k] for k in ("date", "filed", "ticker", "fee", "available")} | {"src": r.get("src", "atm")}
        try:
            px = prices(r["ticker"], r["date"][:4])
            px = px.loc[px.index > pd.Timestamp(r["date"])]
            rs = s["src"] == "rsplit"
            if not r["available"] or (r["fee"] or 0) < (0 if rs else MIN_FEE):
                s["status"] = "skip (no shares or fee < 10%)"
            elif px.empty:
                s["status"] = "pending"
            else:
                f = fee.get(r["ticker"], r["fee"]) or 0
                net, h, done = stop_net(px, f) if rs else (*paper_net(px, spy, f, HOLD), None)
                dead = px.index[-1] < spy.index[-1] - pd.Timedelta(days=10)   # delisted: covered at the last close
                s.update(status="closed" if (done if rs else h == HOLD) or dead else "open", entry_px=px.adj_open.iloc[0], sessions=h, net=net - 2 * COST)
        except Exception as ex:
            s["status"] = f"error {type(ex).__name__}"
        out.append(s)
    return pd.DataFrame(out, columns=["src", "date", "filed", "ticker", "fee", "available", "status", "entry_px", "sessions", "net"])


def paper(days=4):
    rows = [json.loads(l) for l in PAPER.read_text().splitlines()] if PAPER.exists() else []
    today, num = dt.date.today(), lambda x: None if pd.isna(x) else float(x)
    recent = {r["ticker"] for r in rows if r["kind"] == "entry" and (today - dt.date.fromisoformat(r["date"])).days <= 90}
    ev = events(days)
    ev = ev[~ev.ticker.isin(recent)]
    ev = ev[[liquid(t) for t in ev.ticker]] if len(ev) else ev
    rs = rsplits()
    rs = rs[~rs.ticker.isin(recent | set(ev.ticker))]
    rs = rs[[liquid(t, float("inf")) for t in rs.ticker]] if len(rs) else rs
    ev = pd.concat([ev.assign(src="atm"), rs.assign(src="rsplit")])
    ibkr = ibkr_borrow().set_index("ticker")
    new = [dict(kind="entry", src=e.src, date=str(today), ticker=e.ticker, name=e.name, filed=str(e.filed.date()),
                fee=num(ibkr.fee.get(e.ticker)), available=num(ibkr.available.get(e.ticker))) for e in ev.itertuples()]
    sc = score(rows + new)
    marks = [dict(kind="fee", date=str(today), ticker=t, fee=num(ibkr.fee.get(t)), available=num(ibkr.available.get(t)))
             for t in sc[sc.status.isin(["pending", "open"])].ticker if t not in {n["ticker"] for n in new}]
    PAPER.parent.mkdir(parents=True, exist_ok=True)
    with PAPER.open("a") as f:
        f.writelines(json.dumps(r) + "\n" for r in new + marks)
    (OUT / "auditor").mkdir(parents=True, exist_ok=True)
    sc.to_csv(OUT / "auditor" / "atm_paper.csv.tmp", index=False)
    os.replace(OUT / "auditor" / "atm_paper.csv.tmp", OUT / "auditor" / "atm_paper.csv")
    print(f"{len(new)} new offerings recorded, {len(marks)} fee marks\n" + sc.to_string(index=False))
    traded = sc[sc.net.notna()]
    if len(traded):
        for src, t in traded.groupby("src"):
            print(f"\npaper shorts {src} {len(t)}: net mean {t.net.mean():+.1%}, median {t.net.median():+.1%}, closed {(t.status == 'closed').sum()}")
    return sc


if __name__ == "__main__":
    paper(int(sys.argv[sys.argv.index("--days") + 1]) if "--days" in sys.argv else 4)
