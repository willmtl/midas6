"""The morning actions of morning_real.py at a pre-market hour (Cboe's 7:30-9:25 ET QQQ options session) instead of 09:35.
No pre-market option quotes exist in history, so each option is Black-Scholes at QQQ's real pre-market price (Polygon
1-minute bars, last trade at or before the hour) with that contract's IV at 09:35 (ThetaData quote, morning_real cache)
and its 09:35 spread x SPM (pre-market is thinner). The gap trigger uses the pre-market price against the prior close.
fill 0.5 = mid, 0 = the far side.

  deck-stack exec backend -- env PYTHONPATH=/app HOURS=7.5 python -W ignore engine/live/morning_pm.py
"""
import datetime as dt
import json
import os
import pathlib
import time
import urllib.request
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from engine.live import morning_real as R
from engine.live.morning_real import Backtest, Config, WH, dataclasses, spread, tied, vol

PM = pathlib.Path("engine/live/state/qqq_pm.parquet")
NY = ZoneInfo("America/New_York")
HOUR, SPM = 9.0, 1.0


def bars():
    """QQQ unadjusted 1-minute closes 07:30-09:30 ET since 2020-03, from Polygon, cached."""
    if not PM.exists():
        out, m = [], pd.Timestamp("2020-03-01")
        while m < pd.Timestamp.today():
            e = m + pd.offsets.MonthEnd(0)
            u = f"https://api.polygon.io/v2/aggs/ticker/QQQ/range/1/minute/{m:%Y-%m-%d}/{e:%Y-%m-%d}?adjusted=false&sort=asc&limit=50000&apiKey={os.environ['POLYGON_API_KEY']}"
            for k in range(8):
                try:
                    out += json.load(urllib.request.urlopen(u, timeout=60)).get("results", []); break
                except Exception as x:                                     # 429 / timeouts: back off
                    print("polygon", m.date(), str(x)[:80]); time.sleep(min(2 ** k * 5, 120))
            m = e + pd.Timedelta(days=1)
        t = pd.to_datetime([b["t"] for b in out], unit="ms", utc=True).tz_convert(NY)
        df = pd.DataFrame({"t": t.tz_localize(None), "close": [b["c"] for b in out]})
        df = df[(df.t.dt.hour * 60 + df.t.dt.minute >= 450) & (df.t.dt.hour * 60 + df.t.dt.minute <= 570)]
        _tmp = str(PM) + ".tmp"
        df.to_parquet(_tmp)
        os.replace(_tmp, PM)
    return pd.read_parquet(PM)


def premarket(b, sessions, hour, opens):
    """Last trade at or before `hour` (from 07:30) each session; the open where none traded."""
    b = b[b.t.dt.hour + b.t.dt.minute / 60 <= hour]
    s = b.groupby(b.t.dt.normalize()).close.last()
    return s.reindex(pd.DatetimeIndex(sessions)).fillna(opens.reindex(pd.DatetimeIndex(sessions)))


def quotes(day, exp):
    """Puts of exp priced at the pre-market spot: BS with each strike's 09:35 IV, 09:35 spread x SPM around it."""
    q = R.chain(day, exp)
    S0 = R.spot(q, day, exp, WH.O[day]) if q is not None else None
    if S0 is None:
        return None
    p, r = q[q.right == "P"], WH.bt.rate[day]
    iv = np.asarray(vol.implied_vol((p.bid + p.ask) / 2, S0, p.strike, ((exp - day).days + 6.4 / 24) / 365.25, "P", r), float)
    p = p[np.isfinite(iv)].assign(iv=iv[np.isfinite(iv)])
    T = ((exp - day).days + (16 - HOUR) / 24) / 365.25
    mid, h = vol.bs_price(WH.O[day], p.strike, T, p.iv, "P", r), (p.ask - p.bid) * SPM / 2
    return p.assign(bid=np.maximum(mid - h, 0.01), ask=mid + h, T=T)


def real(day, exp, strike, below=None):
    q = quotes(day, exp)
    if q is None:
        return None
    if below is None:
        q = q[q.strike == strike]
        return q.iloc[0] if len(q) else None
    q = q[q.strike < below]
    return q.iloc[np.abs(q.strike - strike).argmin()] if len(q) else None


def morning(bt, f, row, dl, right="P"):  # right: the shared MORN_CODE passes it; puts only here
    """The put sold pre-market instead of at the close: same expiration, delta at the pre-market spot nearest dl."""
    p = quotes(f, row.expiration)
    if p is None or p.empty:
        return None
    r = p.iloc[np.abs(np.abs(vol.bs_delta(WH.O[f], p.strike, p["T"], p.iv, "P", bt.rate[f])) - dl).argmin()]
    return pd.Series(dict(strike=r.strike, bid=r.bid, ask=r.ask, iv=r.iv, expiration=row.expiration)), r.bid + WH.MORN[1] * (r.ask - r.bid)


def main():
    global HOUR, SPM
    R.CACHE.mkdir(parents=True, exist_ok=True)
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    WH.bt, WH.real, WH.morning = bt, real, morning
    WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    blk = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
    call = WH.rules(bt, "QQQ")["down+intra"]
    b = bars()
    print("pre-market bars", len(b), "days", b.t.dt.normalize().nunique(), flush=True)
    runs = [(None, None, None)] + [(m, h, g) for f in (0.5, 0.0) for m, h, g in (
        ((-1, f), None, None), ((0.0, f), None, None), ((0.01, f), None, None),
        (None, (0.01, 0.02, f), None), (None, (0.03, 0.02, f), None),
        (None, None, (0.01, False, f)), (None, None, (0.02, False, f)), (None, None, (0.03, False, f)))]
    for HOUR in map(float, os.environ.get("HOURS", "8,9").split(",")):
        WH.O = premarket(b, bt.sessions, HOUR, bt.t["QQQ"].bars["close"].shift(1))  # no trade yet = prior close (the 09:30 open is after any HOUR < 9.5: look-ahead)
        print(HOUR, "days with a trade by then", b[b.t.dt.hour + b.t.dt.minute / 60 <= HOUR].t.dt.normalize().nunique(), flush=True)
        for SPM in (1.0, 2.0):
            for WH.MORN, WH.HEDGE, WH.GAP in runs[(HOUR, SPM) != (8.0, 1.0):]:
                e, log = WH.wheel(bt, "QQQ", call, True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=1e6, puts=~blk, fill=0.5)
                s = WH.stats(e)
                print(f"{HOUR:g}h spread x{SPM:g}", "morning", WH.MORN, "hedge", WH.HEDGE, "gap", WH.GAP,
                      f"events {sum(x[1] in ('gap', 'hedge') for x in log)}",
                      " ".join(f"{k} {v * (1 if k == 'sharpe' else 100):.2f}" for k, v in s.items()), flush=True)


if __name__ == "__main__":
    main()
