"""Sharpe-3 round 30 data: daily option volume / signed flow per stock from ThetaData (STANDARD: option_history_eod, whole chain, one day per call, 0.4 s).
Universe per day = top 50 by 60d median dollar volume with price > $5 at the previous month-end (DB candles, incl. delisted).
Per (stock, day): call / put volume, and signed volume = volume x sign(last trade price - mid of the closing quote), a daily quote-rule proxy for
buyer- vs seller-initiated flow (tick trade_quote takes ~60 s per name-day, too slow). One parquet per day under engine/.cache/backend/flow/; days run in passes
(every 20th trading day first, then every 5th, then the gaps), so a partial run already covers 2020-2026. A day is saved only if >= 80% of names returned."""
import os, time, threading, datetime as dt, pathlib, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
django.setup()
import numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
from django.db import connection
from engine.theta_rest import ThetaClient  # through the shared Theta Terminal: a direct login kicks its session

OUT = pathlib.Path("engine/.cache/backend/flow"); OUT.mkdir(parents=True, exist_ok=True)
px = pd.read_sql("select ticker, date, close, volume from core_candle where date >= '2019-10-01'", connection)
px["date"] = pd.to_datetime(px["date"])
C = px.pivot(index="date", columns="ticker", values="close")
C = C[C["SPY"].notna()]  # trading days only (crypto rows add weekends)
DV = (C * px.pivot(index="date", columns="ticker", values="volume").reindex(C.index)).rolling(60, min_periods=40).median()
ME = C.loc["2019-12-31":].resample("ME").last().index
days = C.loc["2020-01-02":].index
cl, lock = {}, threading.Lock()

def client(drop=None):
    # one shared login for all threads (same pattern as sharpe3_ivfetch.py)
    with lock:
        if drop is not None and cl.get("c") is drop:
            cl.pop("c")
        if drop is not None:
            return None
        if "c" not in cl:
            cl["c"] = ThetaClient(api_key=os.environ["THETADATA_API_KEY"])
        return cl["c"]

def one(tk, d):
    c = None
    for attempt in range(30):
        try:
            c = client()
            df = c.option_history_eod(d.date(), d.date(), tk.replace(".", ""), "*").to_pandas()
            break
        except Exception as x:
            if any(k in str(x) for k in ("NOT_FOUND", "No data", "INVALID_ARGUMENT")):
                return {"ticker": tk}  # no options that day: a valid answer
            if "RESOURCE_EXHAUSTED" in str(x):  # concurrency cap shared with other fetches: back off
                time.sleep(5); continue
            if "UNAUTHENTICATED" in str(x):
                time.sleep(10); client(drop=c); continue
            if attempt == 29:
                print(tk, d.date(), str(x)[:100], flush=True); return None
            time.sleep(10); client(drop=c)
    else:
        print(tk, d.date(), "gave up after 30 tries", flush=True); return None
    df["dte"] = (pd.to_datetime(df["expiration"]) - d).dt.days
    df["sgn"] = np.sign(df.close - (df.bid + df.ask) / 2).where((df.bid > 0) & (df.ask > df.bid) & (df.volume > 0), 0)
    r = {"ticker": tk}
    for k, g in df.groupby("right"):
        k = k.lower()
        r[f"{k}_vol"], r[f"{k}_svol"] = g.volume.sum(), (g.volume * g.sgn).sum()
        s = g[g.dte <= 30]
        r[f"{k}_vol30"], r[f"{k}_svol30"] = s.volume.sum(), (s.volume * s.sgn).sum()
    return r

for p in [0, 10, 5, 15] + [i for i in range(20) if i % 5]:  # every 20th day over all years first, then the gaps
    for d in days[p::20]:
        f = OUT / f"{d:%Y%m%d}.parquet"
        if (f.exists() and f.stat().st_size > 4) or d.date() >= dt.date.today():  # 4-byte STOP files stop an older run
            continue
        m = ME[ME < d][-1]
        m = C.index[C.index <= m][-1]
        uni = DV.loc[m][C.loc[m] > 5].dropna().filter(regex=r"^[^-]+$").nlargest(50).index  # no crypto pairs; 50 not 100: ThetaData is shared and slow (~12 s per call)
        with ThreadPoolExecutor(2) as ex:
            rows = [r for r in ex.map(lambda t: one(t, d), uni) if r]
        if len(rows) >= .8 * len(uni):
            pd.DataFrame(rows).to_parquet(f)
        print(d.date(), len(rows), "of", len(uni), flush=True)
