"""Stock-offering (at-the-market) short, paper trade (Sharpe-3 round 44 lead: OOS 3.12 in the mix but tail-driven; backlog: paper-trade it).
Weekdays (Celery atm-paper-daily): record each 8-K "at-the-market offering" filed in the last --days whose stock passes the backtest filter
(last close >= $3, 20-day median dollar volume $1-10M, no entry for the ticker in 90 days) with today's IBKR fee and shares available
(kind=entry), and today's fee for each pending/open short (kind=fee), to an append-only ledger, then score it. A paper short opens at the
first open after it was recorded, only with IBKR shares and fee >= 10%; 21 sessions against long SPY at the mean of its fee marks, 25 bp a side.
  deck-stack exec backend -- python -u -m engine.experiments.atm_paper [--days 4]"""
import datetime as dt, json, os, sys
from unittest import mock
import pandas as pd
from engine import data
from engine.experiments import buyback_8k
from engine.experiments.auditor_scan import OUT, ibkr_borrow, paper_net, prices

PAPER = data.ROOT / "paper" / "atm_shorts.jsonl"
HOLD, COST, MIN_FEE = 21, .0025, 10


def events(days):
    start = pd.Timestamp.today().normalize() - pd.Timedelta(days=days)
    with mock.patch.object(data, "_cached", lambda key, build: build()):   # the live month must not be cached
        f = pd.concat(buyback_8k.month(str(m), '"at-the-market offering"') for m in pd.period_range(start, pd.Timestamp.today(), freq="M"))
    f["ticker"] = f.name.str.extract(r"\(([A-Z]{1,5})[,)]")[0]
    f = f.dropna().assign(filed=lambda x: pd.to_datetime(x.filed))
    return f[f.filed >= start].sort_values("filed").drop_duplicates("ticker")


def liquid(tk):
    b = data.bars(tk, str(dt.date.today() - dt.timedelta(days=60)))
    return len(b) >= 10 and b.close.iloc[-1] >= 3 and 1e6 <= (b.close * b.volume).tail(20).median() <= 1e7


def score(rows):
    fee = pd.DataFrame([r for r in rows if r.get("fee") is not None], columns=["ticker", "fee"]).groupby("ticker").fee.mean()
    spy, out = data.bars("SPY", "2026-01-01"), []
    for r in (r for r in rows if r["kind"] == "entry"):
        s = {k: r[k] for k in ("date", "filed", "ticker", "fee", "available")}
        try:
            px = prices(r["ticker"], r["date"][:4])
            px = px.loc[px.index > pd.Timestamp(r["date"])]
            if not r["available"] or (r["fee"] or 0) < MIN_FEE:
                s["status"] = "skip (no shares or fee < 10%)"
            elif px.empty:
                s["status"] = "pending"
            else:
                net, h = paper_net(px, spy, fee.get(r["ticker"], r["fee"]), HOLD)
                dead = px.index[-1] < spy.index[-1] - pd.Timedelta(days=10)   # delisted: covered at the last close
                s.update(status="closed" if h == HOLD or dead else "open", entry_px=px.adj_open.iloc[0], sessions=h, net=net - 2 * COST)
        except Exception as ex:
            s["status"] = f"error {type(ex).__name__}"
        out.append(s)
    return pd.DataFrame(out, columns=["date", "filed", "ticker", "fee", "available", "status", "entry_px", "sessions", "net"])


def paper(days=4):
    rows = [json.loads(l) for l in PAPER.read_text().splitlines()] if PAPER.exists() else []
    today, num = dt.date.today(), lambda x: None if pd.isna(x) else float(x)
    recent = {r["ticker"] for r in rows if r["kind"] == "entry" and (today - dt.date.fromisoformat(r["date"])).days <= 90}
    ev = events(days)
    ev = ev[~ev.ticker.isin(recent)]
    ev = ev[[liquid(t) for t in ev.ticker]] if len(ev) else ev
    ibkr = ibkr_borrow().set_index("ticker")
    new = [dict(kind="entry", date=str(today), ticker=e.ticker, name=e.name, filed=str(e.filed.date()),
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
        print(f"\npaper shorts {len(traded)}: net mean {traded.net.mean():+.1%}, median {traded.net.median():+.1%}, "
              f"closed {(traded.status == 'closed').sum()}")
    return sc


if __name__ == "__main__":
    paper(int(sys.argv[sys.argv.index("--days") + 1]) if "--days" in sys.argv else 4)
