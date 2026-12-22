"""Earnings events for the ttt_* studies: EODHD Earnings::History (report_date, BeforeMarket/AfterMarket, EPS actual and
estimate, surprise %) for every name that was in the PIT top 500 in 2019+. The estimate is as EODHD stores it today (not
verified point-in-time). Reaction window: BeforeMarket -> close(r-1) to close(r); AfterMarket -> close(r) to close(r+1);
unknown timing is kept with when=None (the 12/13/31 studies drop it; item 62 studies the assumption)."""
import os, sys, pickle, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, "/app")
FN = "/app/engine/.cache/ttt_earn_events.pkl"


def raw():
    if os.path.exists(FN):
        return pickle.load(open(FN, "rb"))
    from swing_scanner import pit_top
    from engine import data
    top = pit_top(500)
    names = sorted({t for y, s in top.items() if y >= 2019 for t in s})
    def one(t):
        try:
            e = data.earnings(t)
            return e.assign(t=t)
        except Exception as ex:
            return None
    with ThreadPoolExecutor(6) as ex:
        parts = [p for p in ex.map(one, names) if p is not None and len(p)]
    E = pd.concat(parts, ignore_index=True)
    E["report_date"] = pd.to_datetime(E.report_date, errors="coerce")
    E = E[E.report_date >= "2018-06-01"].dropna(subset=["report_date"]).drop_duplicates(["t", "report_date"])
    _tmp = str(FN) + ".tmp"
    pickle.dump(E, open(_tmp, "wb"))
    os.replace(_tmp, FN)
    return E


def events(P, assume_unknown=None):
    """adds reaction (raw and excess vs EW, %) and the decision index i (end of the reaction window, session index)."""
    E = raw().copy()
    if assume_unknown:
        E["when"] = E["when"].fillna(assume_unknown)
    E = E[E.when.isin(["BeforeMarket", "AfterMarket"])]
    cf, ewi = P["cf"], P["ewi"]; idx = cf.index
    col = {t: k for k, t in enumerate(cf.columns)}
    E = E[E.t.isin(col)].copy()
    r = idx.searchsorted(E.report_date.values)                 # session on/after the report date
    E["ri"] = r
    E = E[(r > 0) & (r < len(idx) - 1)].copy()
    a = np.where(E.when == "BeforeMarket", E.ri - 1, E.ri); b = a + 1
    ci = E.t.map(col).values; A = cf.values; W = ewi.values
    E["react"] = 100 * (A[b, ci] / A[a, ci] - 1)
    E["xreact"] = E.react - 100 * (W[b] / W[a] - 1)
    E["i"] = b; E["d"] = idx[b]
    E["live"] = P["live"].values[a, ci]
    E["sp"] = pd.to_numeric(E.surprise_pct, errors="coerce").clip(-100, 100)
    return E[E.live & E.xreact.notna()]
