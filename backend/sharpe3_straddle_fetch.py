"""Sharpe-3 round 25 data: option EOD quotes (ThetaData greeks EOD, STANDARD tier) for straddle tests, one call per event over its holding window: the ATM strike from a 1-day call, then that strike over the window.
- earn: top 100 names by dollar volume with EODHD earnings dates (_alt/earnings.parquet). Entry 10 sessions before the last close before the
  report, exit at that close; the first weekly expiration (Friday) on or after the reaction day.
- disp: SPY and the 20 largest names, month-end entry, exit 21 sessions later (dispersion: short index straddle, long single-stock straddles);
  the standard monthly expiration nearest 30 days. ThetaData allows a date range only for one expiration, so it is computed from the calendar.
Writes _straddle/<kind>_<ticker>_<entry>.parquet (an empty file = no data), so a stopped run resumes."""
import os, sys, time, threading, pathlib, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
django.setup()
import pandas as pd
from concurrent.futures import ThreadPoolExecutor
from django.db import connection
from engine.theta_rest import ThetaClient  # through the shared Theta Terminal: a direct login kicks its session

OUT = pathlib.Path("engine/.cache/backend/straddle"); OUT.mkdir(parents=True, exist_ok=True)
px = pd.read_sql("select ticker, date, close, volume from core_candle where date >= '2019-10-01'", connection)
px["date"] = pd.to_datetime(px["date"])
C = px.pivot(index="date", columns="ticker", values="close")
C = C[C["SPY"].notna()]  # trading days only
S = C.index
DV = (C * px.pivot(index="date", columns="ticker", values="volume").reindex(S)).median()
cl, lock = {}, threading.Lock()

def client(drop=None):
    # one shared login for all threads: the key allows one session, and a second login kicks the first
    with lock:
        if drop is not None and cl.get("c") is drop:
            cl.pop("c")
        if drop is not None:
            return None
        if "c" not in cl:
            cl["c"] = ThetaClient(api_key=os.environ["THETADATA_API_KEY"])
        return cl["c"]

def one(kind, tk, a, b, exp):
    f = OUT / f"{kind}_{tk}_{a:%Y%m%d}.parquet"
    if f.exists():
        return
    c = None
    for attempt in range(30):
        try:
            c = client()
            q = dict(symbol=tk.replace(".", ""), expiration=exp.date())
            d0 = c.option_history_greeks_eod(**q, start_date=a.date(), end_date=a.date(), strike_range=2).to_pandas()  # 1 s; a range with strike_range takes ~100 s
            k = d0.strike.iloc[(d0.strike - d0.underlying_price).abs().argmin()]
            df = c.option_history_greeks_eod(**q, start_date=a.date(), end_date=b.date(), strike=f"{k:g}").to_pandas()  # one strike over the range: 0.3 s
            break
        except Exception as x:
            if any(k in str(x) for k in ("NOT_FOUND", "No data", "INVALID_ARGUMENT")):
                if exp.weekday() == 4:  # Friday holiday: the Thursday before
                    exp -= pd.Timedelta(days=1); continue
                f.touch(); return
            if "RESOURCE_EXHAUSTED" in str(x):  # concurrency cap: back off, same session
                time.sleep(5); continue
            if "UNAUTHENTICATED" in str(x):  # session kicked: log in again
                time.sleep(10); client(drop=c); continue
            if attempt == 29:
                print(kind, tk, a.date(), str(x)[:100], flush=True); return
            time.sleep(10); client(drop=c)  # network blips: fresh client after a pause
    else:
        print(kind, tk, a.date(), "gave up after 30 tries", flush=True); return
    df.to_parquet(f)

fri = lambda x: x + pd.Timedelta(days=(4 - x.weekday()) % 7)  # first Friday on or after x (weekly expiration)
third_fri = lambda a: min((fri(pd.Timestamp(a.year + (a.month + k - 1) // 12, (a.month + k - 1) % 12 + 1, 15)) for k in (1, 2)), key=lambda x: abs((x - a).days - 30))
ev = []
if "earn" in sys.argv:
    e = pd.read_parquet("engine/.cache/backend/alt/earnings.parquet").dropna(subset=["report_date"])
    e["t"] = e.code.str[:-3]
    top = DV.reindex(e.t.unique()).nlargest(100).index
    for t, rd, bam in e[e.t.isin(top)][["t", "report_date", "before_after_market"]].itertuples(index=False):
        rd = pd.Timestamp(rd)
        i = S.searchsorted(rd) - (bam == "BeforeMarket")  # index of the last close before the news (unknown timing = after the close)
        if 10 <= i < len(S) and rd <= S[-1] and S[i - 10] >= pd.Timestamp("2020-03-03"):
            ev.append(("earn", t, S[i - 10], S[i], fri(S[min(i + 1, len(S) - 1)])))
if "disp" in sys.argv:
    top = DV.reindex(pd.read_parquet("engine/.cache/backend/alt/earnings.parquet").code.str[:-3].unique()).nlargest(20).index  # largest single stocks
    ends = [S[S <= d][-1] for d in C.loc["2020-02-28":].resample("ME").last().index]
    for a in ends:
        i = S.get_loc(a)
        if i + 21 < len(S):
            ev += [("disp", t, a, S[i + 21], third_fri(a)) for t in ["SPY", *top]]  # standard monthly nearest 30 days
print(len(ev), "events", flush=True)
with ThreadPoolExecutor(2) as ex:
    list(ex.map(lambda x: one(*x), ev if "old" in sys.argv else ev[::-1]))  # newest first; a second job with "old" works from the other end
print("done", len(list(OUT.glob("*.parquet"))), flush=True)
