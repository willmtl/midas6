"""Sharpe-3 round 22 data: month-end single-stock option IV features from ThetaData (STANDARD tier: greeks EOD, expiration=*, one day per call).
Universe per month-end = top 200 by 60d median dollar volume with price > $5 (DB candles, incl. delisted). Per (stock, day): the expiration with DTE
nearest 30 inside [14, 50]; ATM strike = nearest the underlying. Features: atm_iv (call/put mean), cp_spread (call IV - put IV at the ATM strike),
skew (IV of the put with delta nearest -0.25 minus atm_iv). One parquet per month-end under backend/_iv_month/, so a stopped run resumes."""
import os, time, threading, datetime as dt, pathlib, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
django.setup()
import pandas as pd
from concurrent.futures import ThreadPoolExecutor
from django.db import connection
from thetadata import ThetaClient

OUT = pathlib.Path("_iv_month"); OUT.mkdir(parents=True, exist_ok=True)
px = pd.read_sql("select ticker, date, close, volume from core_candle where date >= '2019-10-01'", connection)
px["date"] = pd.to_datetime(px["date"])
C = px.pivot(index="date", columns="ticker", values="close")
C = C[C["SPY"].notna()]  # trading days only (crypto rows add weekends)
DV = (C * px.pivot(index="date", columns="ticker", values="volume").reindex(C.index)).rolling(60, min_periods=40).median()
ends = [C.index[C.index <= d][-1] for d in C.loc["2020-01-31":].resample("ME").last().index]
cl, lock = {}, threading.Lock()

def client(drop=None):
    # one shared login for all threads: the key allows one session, and a second login kicks the first
    with lock:
        if drop is not None and cl.get("c") is drop:
            cl.pop("c")
        if drop is not None:  # log in again on the next attempt, inside its try
            return None
        if "c" not in cl:
            cl["c"] = ThetaClient(api_key=os.environ["THETADATA_API_KEY"])
        return cl["c"]

def one(tk, d):
    c = None
    for attempt in range(30):
        try:
            c = client()
            df = c.option_history_greeks_eod(symbol=tk.replace(".", ""), expiration="*", start_date=d.date(), end_date=d.date(), max_dte=50, strike_range=6).to_pandas()
            break
        except Exception as x:
            if any(k in str(x) for k in ("NOT_FOUND", "No data", "INVALID_ARGUMENT")):
                return None
            if "RESOURCE_EXHAUSTED" in str(x):  # concurrency cap: back off, same session
                time.sleep(5); continue
            if "UNAUTHENTICATED" in str(x):  # session kicked: log in again
                time.sleep(10); client(drop=c); continue
            if attempt == 29:
                print(tk, d.date(), str(x)[:100], flush=True); return None
            time.sleep(10); client(drop=c)  # network blips (DNS, reset): fresh client after a pause
    else:  # every attempt was a kick or the concurrency cap
        print(tk, d.date(), "gave up after 30 tries", flush=True); return None
    df["dte"] = (pd.to_datetime(df["expiration"]) - d).dt.days
    df = df[df.dte.between(14, 50) & df.implied_vol.between(.01, 5)]
    if df.empty:
        return None
    df = df[df.dte == df.dte.iloc[(df.dte - 30).abs().argmin()]]
    u = df.underlying_price.iloc[0]
    k = df.strike.iloc[(df.strike - u).abs().argmin()]
    a = df[df.strike == k].set_index("right").implied_vol
    if not {"CALL", "PUT"} <= set(a.index):
        return None
    p = df[df.right == "PUT"]
    p25 = p.implied_vol.iloc[(p.delta + .25).abs().argmin()]
    atm = (a["CALL"] + a["PUT"]) / 2
    return dict(ticker=tk, date=d, atm_iv=atm, cp_spread=a["CALL"] - a["PUT"], skew=p25 - atm, dte=df.dte.iloc[0])

for d in reversed(ends):  # newest first: the OOS (2023+) months decide the verdict
    f = OUT / f"{d:%Y%m%d}.parquet"
    if f.exists() or d.date() >= dt.date.today():
        continue
    uni = DV.loc[d][C.loc[d] > 5].dropna().nlargest(200).index
    with ThreadPoolExecutor(2) as ex:
        rows = [r for r in ex.map(lambda t: one(t, d), uni) if r]
    if len(rows) >= .8 * len(uni):  # a failed month is retried on the next run, not saved empty
        pd.DataFrame(rows).to_parquet(f)
    print(d.date(), len(rows), "of", len(uni), flush=True)
