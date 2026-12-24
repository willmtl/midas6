"""Trade-signed option flow before earnings (ThetaData PRO option_history_trade_quote: every option trade with the NBBO at that moment).
Events: EODHD earnings 2020+ for 30 large option names with known timing. Entry day E = report day - 1 (BeforeMarket) or report day (AfterMarket);
the reaction is close(E) -> close(E+1). Flow days E-4..E. Each trade is signed by the quote rule (price > mid buy, < mid sell, = mid unsigned; no tick
rule). Per (ticker, day) and right: buy / sell contracts and premium, all expiries and dte <= 30, for the whole day and up to 15:45 (day E's tradable part).
One parquet per name-day under engine/.cache/backend/eflow/; day E for every event first, then E-1, ..., so a partial run already has a 1-day signal.
Run: deck-stack exec backend -- timeout 12h python earn_flow_fetch.py > _eflow.log; a file engine/.cache/backend/eflow/STOP ends it after the current calls."""
import os, sys, time, pathlib, django
sys.path.insert(0, "/app")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
django.setup()
import pandas as pd, polars as pl
from django.db import connection
from engine import data
from thetadata import ThetaClient

NAMES = ("AAPL MSFT NVDA AMZN GOOGL META TSLA NFLX AMD AVGO ORCL CRM ADBE INTC MU QCOM JPM BAC GS WMT COST HD DIS NKE BA PYPL UBER SBUX CAT XOM").split()
OUT = pathlib.Path("engine/.cache/backend/eflow"); OUT.mkdir(parents=True, exist_ok=True)
DAYS = pd.DatetimeIndex(pd.read_sql("select date from core_candle where ticker = 'SPY' and date >= '2019-12-01' order by date", connection)["date"])

def events():
    rows = []
    for t in NAMES:
        e = data.earnings(t)
        e = e[e["when"].isin(["BeforeMarket", "AfterMarket"])]
        for rd, w in zip(pd.to_datetime(e["report_date"]), e["when"]):
            r = DAYS.searchsorted(rd)  # session on/after the report date
            E = r - 1 if w == "BeforeMarket" else r
            if rd >= pd.Timestamp("2020-01-01") and 4 <= E < len(DAYS) - 1:
                rows.append((t, E))
    return rows


def root(t, d):
    return "FB" if t == "META" and d < pd.Timestamp("2022-06-09") else t  # options traded as FB before the ticker change


def one(t, d, f):
    for attempt in range(30):
        try:
            # shortcut: direct login before every call, because another client on the key kept kicking the shared terminal (2026-12-24);
            # one thread only (each login ends the previous session). Go back to engine.theta_rest once the terminal stays up.
            c = ThetaClient(api_key=os.environ["THETADATA_API_KEY"])
            df = c.option_history_trade_quote(symbol=root(t, d), expiration="*", date=d)
            break
        except Exception as x:
            s = str(x)
            if "NOT_FOUND" in s or "No data" in s:
                pd.DataFrame({"ticker": [t]}).to_parquet(f); return
            time.sleep(5 if "RESOURCE_EXHAUSTED" in s else 15)
            if attempt == 29:
                print(t, d.date(), s[:120], flush=True); return
    df = df.with_columns(
        mid=(pl.col("bid") + pl.col("ask")) / 2,
        dte=(pl.col("expiration").str.to_date() - pl.lit(d.date())).dt.total_days(),
        early=pl.col("trade_timestamp").dt.hour() * 60 + pl.col("trade_timestamp").dt.minute() < 15 * 60 + 45,
        prem=pl.col("price") * pl.col("size") * 100,
    ).filter((pl.col("bid") > 0) & (pl.col("ask") > pl.col("bid")))
    df = df.with_columns(buy=pl.col("price") > pl.col("mid"), sell=pl.col("price") < pl.col("mid"))
    r = {"ticker": t, "n": len(df)}
    for k in ("C", "P"):
        for tag, m in (("", pl.lit(True)), ("30", pl.col("dte") <= 30), ("e", pl.col("early")), ("30e", (pl.col("dte") <= 30) & pl.col("early"))):
            g = df.filter((pl.col("right").str.to_uppercase().str.slice(0, 1) == k) & m)
            for side in ("buy", "sell"):
                h = g.filter(pl.col(side))
                r[f"{k}{tag}_{side}_q"], r[f"{k}{tag}_{side}_p"] = float(h["size"].sum()), float(h["prem"].sum())
            r[f"{k}{tag}_q"] = float(g["size"].sum())
    pd.DataFrame([r]).to_parquet(f)


ev = events()
print(len(ev), "events", flush=True)
for k in range(5):  # day E first, then E-1, ...
    todo = [(t, DAYS[E - k]) for t, E in ev]
    todo = [(t, d, OUT / f"{t}_{d:%Y%m%d}.parquet") for t, d in todo]
    todo = [x for x in todo if not x[2].exists()]
    t0 = time.time()
    for i, x in enumerate(todo):
        if (OUT / "STOP").exists():
            break
        one(*x)
        if i % 50 == 0:
            print(f"E-{k}", i, "of", len(todo), f"{(time.time() - t0) / (i + 1):.1f} s/call", flush=True)
    if (OUT / "STOP").exists():
        break
print("done", flush=True)
