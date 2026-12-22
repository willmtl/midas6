"""~1-year calls on the bounce signals of backend/bounce_gates.py (its rows, saved in engine/.cache/bounce_rows.pkl).
Per drop band the base buy-back trigger it found; variant "+ stress" also needs VIX > 30 or breadth <= 25%. One trade per
stock per 63 sessions. Buy the call nearest 365 DTE, strike nearest 1.1 x spot, at the next session's mid
(EOD quotes, ThetaData). Exits, each on the same calls: hold to expiry (intrinsic), take profit +100/200/300% at the mid,
+100% / -50% stop (stop at the bid), stock RSI(14) > 70 (mid), and roll-up: at +100% sell, put the original cost into a fresh
1.2 x spot 365d call held to expiry. Calls not expired yet are marked at the last mid (column open %). Per-trade returns.
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY=... python engine/experiments/leaps_bounce.py"""
import os
import types
import numpy as np
import pandas as pd
from engine import data
from engine.backtest import Ticker, pick
from engine.experiments import leaps_dip
from engine.experiments.leaps_dip import COSTS, chain_day, marks

BASE = {(False, -.2): "RSI first < 35", (False, -.25): "wRSI first < 35", (False, -.3): "wRSI first < 35", (False, -.4): "RSI first < 30",
        (False, -.5): "RSI first < 25", (True, -.1): "wRSI > 40", (True, -.15): "wRSI first < 35", (True, -.2): "close > 20d", (True, -.3): "close > 20d"}
r = pd.read_pickle(data.ROOT / "bounce_rows.pkl")
r = r[(r.date >= "2020-03-01") & np.array([BASE.get((a, b)) == t for a, b, t in zip(r.idx, r.band, r.trig)])].sort_values("date")
r["stress"] = r["VIX > 30"] | r["breadth <= 25%"]
r["t"] = r.t.str.replace("-", ".")
SPLIT, BARS = {}, {}
X = float(__import__("os").environ.get("X", .1))                    # strike = (1 + X) x spot; X != .1: stock -50/-40 only, own pkl
TRIG = __import__("os").environ.get("TRIG")                         # other trigger on stock -50/-40, e.g. "RSI > 30": own pkl
if TRIG:
    r = pd.read_pickle(data.ROOT / "bounce_rows.pkl")
    r = r[(r.date >= "2020-03-01") & (r.trig == TRIG)].sort_values("date")
    r["stress"] = r["VIX > 30"] | r["breadth <= 25%"]
    r["t"] = r.t.str.replace("-", ".")
DTE = int(__import__("os").environ.get("DTE", 365))   # target calendar days to expiry; != 365: own pkl
PKL = data.ROOT / ("leaps_bounce.pkl" if X == .1 and not TRIG and DTE == 365 else f"leaps_bounce_{1 + X:.1f}x{TRIG or ''}{'' if DTE == 365 else DTE}.pkl".replace(" ", ""))
if X != .1 or TRIG or DTE != 365:
    r = r[~r.idx & r.band.isin(eval(__import__("os").environ.get("TB", "[-.5, -.4]")))]   # TB: bands, e.g. "[-.3, -.25, -.2]"


def setup(tk):
    if tk not in BARS:
        BARS[tk] = data.bars(tk)
        SPLIT[tk] = {pd.Timestamp(d): t / f for d, f, t in zip(*data.splits(tk)[["execution_date", "split_from", "split_to"]].T.values)}
    return BARS[tk]


ROW = {}   # picked contract per leg() call, for its IV


def leg(tk, f, x):
    """call bought at f's mid: (cost, mid Series, bid Series, expiry) per pre-split share; expiry day valued at intrinsic"""
    b = setup(tk)
    ns = types.SimpleNamespace(chain={f: chain_day(tk, f, "call")}, close=b.close)
    row = pick(Ticker._surface(ns, f, "C", leaps_dip.rate.asof(f)), 0.5, DTE, (0.0, 1.0), COSTS, "pct", x)
    if row is None:
        return None
    ROW[tk, f, x] = row
    k, exp, end = row.strike, row.expiration, min(row.expiration, b.index[-1])
    life = b.index[(b.index >= f) & (b.index <= end)]
    bid = marks(tk, exp, k, f, end, SPLIT[tk], "call", "bid").reindex(life).ffill().fillna(row.bid)
    mid = ((bid + marks(tk, exp, k, f, end, SPLIT[tk], "call", "ask").reindex(life).ffill().fillna(row.ask)) / 2)
    if exp <= b.index[-1]:
        m = np.prod([s for d, s in SPLIT[tk].items() if f < d <= exp])
        mid.iloc[-1] = bid.iloc[-1] = max(b.close.asof(exp) * m - k, 0)
    return (row.bid + row.ask) / 2, mid, bid, exp


def first(s):
    return s.index[s.values.argmax()] if s.any() else None


def trade(tk, f, x):
    lg = leg(tk, f, x)
    if lg is None:
        return None
    cost, mid, bid, exp = lg
    a = setup(tk).adj_close
    d = a.diff()
    rsi = (100 - 100 / (1 + d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean() / (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean())).reindex(mid.index)
    done = exp <= setup(tk).index[-1]
    out = {"hold to expiry": mid.iloc[-1] / cost - 1}
    for tp in (1, 2, 3):
        h = first(mid >= (1 + tp) * cost)
        out[f"TP +{tp * 100}%"] = tp if h is not None else mid.iloc[-1] / cost - 1
    h, s = first(mid >= 2 * cost), first(bid <= .5 * cost)
    out["+100% / -50% stop"] = (1 if h is not None and (s is None or h <= s) else bid[s] / cost - 1 if s is not None else mid.iloc[-1] / cost - 1)
    h = first((rsi > 70) & (mid.index > f))
    out["stock RSI > 70"] = (mid[h] if h is not None else mid.iloc[-1]) / cost - 1
    h = first(mid >= 2 * cost)
    if h is None or h >= mid.index[-1]:
        out["roll-up at +100%"] = out["hold to expiry"]
    else:
        nx = leg(tk, setup(tk).index[setup(tk).index > h][0], .2)
        out["roll-up at +100%"] = (1 + (nx[1].iloc[-1] / nx[0] - 1 if nx else 0)) if nx else 1
    sp = a.reindex(mid.index)
    return dict(tk=tk, entry=f, open=not done, stock=sp.iloc[-1] / sp.iloc[0] - 1, best_stock=sp.max() / sp.iloc[0] - 1, **out)


rows = []
for (idx, b), g in r.groupby(["idx", "band"]):
    last = {}
    for e in g.itertuples():
        bars = setup(e.t)
        nxt = bars.index[bars.index > e.date]
        if not len(nxt) or (e.t in last and (bars.index.get_loc(nxt[0]) - last[e.t]) < 63):
            continue
        last[e.t] = bars.index.get_loc(nxt[0])
        for x in (X,):                                                # shortcut: 1.1x only (best in the BS model; ThetaData ~12 s/contract), add .2/.3 if needed
            try:
                t = trade(e.t, nxt[0], x)
            except Exception as ex:                                   # missing chain / symbol: skip the trade
                print("skip", e.t, nxt[0].date(), ex)
                continue
            if t:
                rows.append(t | dict(idx=idx, band=b, strike=f"{1 + x:.1f}x", stress=e.stress))
    _tmp = str(PKL) + ".tmp"
    pd.DataFrame(rows).to_pickle(_tmp)       # per band: a dropped run keeps what it did
    os.replace(_tmp, PKL)
z = pd.DataFrame(rows)
EX = ["hold to expiry", "TP +100%", "TP +200%", "TP +300%", "+100% / -50% stop", "stock RSI > 70", "roll-up at +100%"]
pd.set_option("display.width", 250)
for lab, m in (("all", np.ones(len(z), bool)), ("+ stress (VIX > 30 or breadth <= 25%)", z.stress.values)):
    y = z[m]
    print(f"\n===== {lab}: mean return per trade % (median), win %; open = not expired yet")
    tab = y.groupby(["idx", "band", "strike"]).apply(lambda q: pd.Series(
        {"n": len(q), "open": q.open.mean() * 100, "stock": q.stock.median() * 100, "best stock": q.best_stock.median() * 100,
         **{c: f"{q[c].mean() * 100:.0f} ({q[c].median() * 100:.0f}) {(q[c] > 0).mean() * 100:.0f}%" for c in EX}}))
    print(tab.round(0).to_string())
