"""The pre-market studies (gapdown.py, morning.py) on real ThetaData quotes instead of Black-Scholes: each morning action
trades at the QQQ option chain's 09:35 ET quote (first minutes after the opening rotation; no pre-market option quotes
exist before Cboe's Oct 2026 session). Spot at 09:35 = put-call parity at the strike nearest the open. fill 0.5 = mid,
0 = the far side. Quotes are cached in engine/live/state/q935/ (gitignored).

  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/live/morning_real.py
"""
import datetime as dt
import math
import os
import pathlib
import time

import numpy as np
import pandas as pd
import polars as pl

from engine.data import NO_DATA
from engine.live import gapdown as G
from engine.live.gapdown import Backtest, Config, WH, dataclasses, spread, tied, vol

AT, T_OPEN = "09:35:00", 6.4 / 24 / 365.25          # 9:35 to 16:00 in years
CACHE = pathlib.Path("engine/live/state/q935")
TC = None
GAP_CODE = '''
        if GAP and short and short["right"] == "P" and i and short["day"] < d < short["exp_s"] and d not in t.splits and O[d] < S[sess[i - 1]] * (1 - GAP[0]) and (not GAP[1] or O[d] < short["spot"]):
            q = real(d, short["expiration"], short["strike"])
            if q is not None:
                cash -= (q.ask - GAP[2] * (q.ask - q.bid)) * 100 * short["n"]; short = None; xp = True; log.append((d, "gap"))
        if HEDGE and short and short["right"] == "P" and long is None and i and short["day"] < d < short["exp_s"] and d not in t.splits and O[d] < S[sess[i - 1]] * (1 - HEDGE[0]):
            q = real(d, short["expiration"], short["strike"] - HEDGE[1] * O[d], below=short["strike"])
            if q is not None:
                cash -= (q.ask - HEDGE[2] * (q.ask - q.bid)) * 100 * short["n"]
                long = dict(strike=q.strike, n=short["n"], exp_s=short["exp_s"]); log.append((d, "hedge"))
'''
MORN_CODE = '''                mpx = None
                if row is not None and MORN and right in (MORN[2] if len(MORN) > 2 else "P") and f != d and O[f] < S[d] * (1 - MORN[0]):
                    m = morning(bt, f, row, dl, right)
                    if m is not None:
                        row, mpx = m
'''
src = G.src.replace(G.ANCHOR, GAP_CODE.strip("\n") + "\n" + G.ANCHOR) \
    .replace("                if row is not None:\n", MORN_CODE + "                if row is not None:\n") \
    .replace("cash += (row.bid + fill * (row.ask - row.bid)) * 100 * n", "cash += (mpx if mpx is not None else row.bid + fill * (row.ask - row.bid)) * 100 * n")
assert src.count("real(") == 2 and src.count("morning(") == 1 and src.count("mpx if") == 1
exec(src, WH.__dict__)


def chain(day, exp):
    """Puts and calls of one expiration at 09:35 on day (bid, ask > 0), cached; None when ThetaData has none."""
    global TC
    p = CACHE / f"{day:%Y%m%d}_{exp:%Y%m%d}.parquet"
    if not p.exists():
        from engine.theta_rest import ThetaClient  # through the shared Theta Terminal: a direct login kicks its session
        if TC is None:
            TC = ThetaClient(api_key=os.environ["THETADATA_API_KEY"])
        for k in range(10):                                           # UNAUTHENTICATED / rate limits come and go: retry
            try:
                df = TC.option_history_quote(symbol="QQQ", expiration=exp.date(), interval="1m", date=day.date(), strike="*",
                                             right="both", start_time=AT, end_time=AT).select("strike", "right", "bid", "ask")
                break
            except Exception as x:
                err = str(x)
                if any(m in err for m in NO_DATA):                         # definitive no data that day: cache empty (else retry)
                    print("no quotes", day.date(), exp.date(), err[:80]); df = pl.DataFrame({"strike": [], "right": [], "bid": [], "ask": []}); break
                time.sleep(min(2 ** k, 60))
                if "UNAUTH" in err:                                        # session taken by another login: log in again
                    TC = ThetaClient(api_key=os.environ["THETADATA_API_KEY"])
        else:
            raise RuntimeError(f"ThetaData kept failing for {day.date()} {exp.date()}: {err[:200]}")
        df.write_parquet(p)
    q = pl.read_parquet(p).to_pandas()
    q = q[(q.bid > 0) & (q.ask > 0)]
    return q.assign(right=q.right.astype(str).str.upper().str[0]) if len(q) else None


def spot(q, day, exp, near):
    """09:35 spot by put-call parity at the strike nearest `near` quoted on both sides."""
    m = q.assign(mid=(q.bid + q.ask) / 2).pivot_table(index="strike", columns="right", values="mid").dropna()
    if not {"C", "P"} <= set(m.columns) or m.empty:
        return None
    k = m.index[np.abs(m.index - near).argmin()]
    T = ((exp - day).days + 6.4 / 24) / 365.25
    return m.C[k] - m.P[k] + k * math.exp(-WH.bt.rate[day] * T)


def real(day, exp, strike, below=None):
    """The 09:35 put quote nearest `strike` (strictly below `below` if given; exact strike otherwise)."""
    q = chain(day, exp)
    if q is None:
        return None
    q = q[q.right == "P"]
    if below is None:
        q = q[q.strike == strike]
        return q.iloc[0] if len(q) else None
    q = q[q.strike < below]
    return q.iloc[np.abs(q.strike - strike).argmin()] if len(q) else None


def morning(bt, f, row, dl, right="P"):
    """The put (or call) sold at 09:35 instead of the close: same expiration, delta at the 09:35 spot (IV from its mid) nearest dl."""
    q = chain(f, row.expiration)
    S0 = spot(q, f, row.expiration, WH.O[f]) if q is not None else None
    if S0 is None:
        return None
    p = q[q.right == right]
    if p.empty:
        return None
    T = row["T"] + T_OPEN
    iv = vol.implied_vol((p.bid + p.ask) / 2, S0, p.strike, T, right, bt.rate[f])
    dlt = np.abs(vol.bs_delta(S0, p.strike, T, np.nan_to_num(np.asarray(iv, float), nan=0.3), right, bt.rate[f]))
    k = np.abs(dlt - dl).argmin()
    r = p.iloc[k]
    return pd.Series(dict(strike=r.strike, bid=r.bid, ask=r.ask, iv=np.asarray(iv, float)[k], expiration=row.expiration)), r.bid + WH.MORN[1] * (r.ask - r.bid)


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    WH.bt, WH.O, WH.real, WH.morning = bt, bt.t["QQQ"].bars["open"], real, morning
    WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    blk = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
    call = WH.rules(bt, "QQQ")["down+intra"]
    if os.environ.get("CALLS"):   # morning sale of the call (C) or of both (PC), every day
        runs = [(None, None, None)] + [((-1, f, r), None, None) for f in (0.5, 0.0) for r in ("P", "C", "PC")]
    else:
        runs = [(None, None, None)] + [(m, h, g) for f in (0.5, 0.0) for m, h, g in (
            ((-1, f), None, None), ((0.0, f), None, None), ((0.01, f), None, None),
            (None, (0.01, 0.02, f), None), (None, (0.01, 0.05, f), None), (None, (0.03, 0.02, f), None),
            (None, None, (0.01, False, f)), (None, None, (0.02, False, f)), (None, None, (0.03, False, f)))]
    for WH.MORN, WH.HEDGE, WH.GAP in runs:
        e, log = WH.wheel(bt, "QQQ", call, True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=1e6, puts=~blk, fill=0.5)
        s = WH.stats(e)
        print("morning", WH.MORN, "hedge", WH.HEDGE, "gap", WH.GAP, f"events {sum(x[1] in ('gap', 'hedge') for x in log)}",
              " ".join(f"{k} {v * (1 if k == 'sharpe' else 100):.2f}" for k, v in s.items()), flush=True)


if __name__ == "__main__":
    main()
