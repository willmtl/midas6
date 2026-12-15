"""Moving-block bootstrap (20-session blocks, 2000 draws, seed 0) of the daily Sharpe gain of the wheel + flagship mix with
the flagship sleeve hedged short IWM (h x month exposure, 0.5%/yr short cost, as wheel_flag_hedge) over the unhedged
80/20, daily rebalance; frames as wheel_flag_rebal, 2020-03+."""
import json
import pandas as pd
from engine import data
from engine.metrics import stats

import numpy as np
from engine.experiments.auditor_scan import prices
M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
q = pd.DataFrame([dict(date=m["date"], ticker=x["ticker"], ret=x["ret"], w=x["weight"], expo=m["exposure"], mae=x.get("mae")) for m in M for x in m["picks"] if x.get("ret") is not None])
q["w"] = q.w / q.groupby("date").w.transform("sum") * q.expo
spyr = {m["date"]: m["spy_ret"] for m in M}
base = pd.Series({m["date"]: m["basket_ret"] for m in M})
q["spy"] = q.date.map(spyr).astype(float)

nd = {m["date"]: m["ndate"] for m in M}
P = {}
for tk in list(q.ticker.unique()) + []:
    try:
        P[tk] = prices(tk, 2014)[['adj_open', 'adj_low', 'adj_close']]
    except Exception:
        P[tk] = pd.DataFrame()


def path(c, d):
    a, b = pd.Timestamp(d), pd.Timestamp(nd[d])
    if c.empty or c.index[-1] < b or c.index[0] > a:
        return None
    x = c[c.index[c.index.searchsorted(a, "right") - 1]:b]
    return x / x.adj_close.iloc[0]


def val(p, d, a):
    """Daily value of 1 unit of the pick with the add (add bought on borrowed money: value = p + a x (p / px - 1))."""
    y = p.iloc[1:]
    v = p.adj_close.copy()
    if a:
        hit = y.adj_low <= 1 - d
        if hit.any():
            i = hit.values.argmax()
            px = min(y.adj_open.iloc[i], 1 - d)
            v.iloc[i + 1:] += a * (p.adj_close.iloc[i + 1:] / px - 1)
    return v


q["p"] = [path(P[r.ticker], r.date) for r in q.itertuples()]
for name, d, a in (("no add", 0, 0),):
    eq, lvl = [], 1.0
    for dt, g in q.groupby("date"):
        idx = pd.bdate_range(pd.Timestamp(dt), pd.Timestamp(nd[dt]))
        book = pd.Series(1 - g.w.sum(), idx)
        for r in g.itertuples():
            v = val(r.p, d, a).reindex(idx).ffill().bfill() if r.p is not None else None
            if v is None or v.isna().any():   # flat, full month return booked on the last day
                v = pd.Series(1.0, idx); v.iloc[-1] = 1 + r.ret
            book += r.w * v
        if book.isna().any():
            print("nan month", dt, nd[dt], flush=True)
        eq.append(lvl * book.iloc[1:])
        lvl *= book.iloc[-1]
    e = pd.concat(eq)
    e = e[~e.index.duplicated(keep="last")]
    r0 = e.pct_change().dropna()
    import dataclasses
    from engine.backtest import Backtest
    from engine.config import Config
    from engine.experiments import wheel as WH
    from engine.live.tiebreak import spread, tied
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    blk = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
    we, _ = WH.wheel(bt, "QQQ", WH.rules(bt, "QQQ")["down+intra"], True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=208623, puts=~blk, fill=0.5)
    we.index = pd.DatetimeIndex(we.index).tz_localize(None).normalize()
    rw = we.pct_change().dropna()
    rf = r0.reindex(rw.index).fillna(0)
    ex = pd.Series({d: m["exposure"] for m in M for d in pd.bdate_range(m["date"], m["ndate"])[1:]})
    ex = ex[~ex.index.duplicated(keep="last")].reindex(rw.index).fillna(0)
    ir = prices("IWM", 2014).adj_close.pct_change().reindex(rw.index).fillna(0)
    sh = lambda x: x.mean(axis=-1) / x.std(axis=-1) * np.sqrt(252)
    R = np.vstack([rw.values, rf.values, (ex * (ir + 0.005 / 252)).values])
    n, L = R.shape[1], 20
    rng = np.random.default_rng(0)
    starts = rng.integers(0, n - L, (2000, n // L))
    ix = (starts[:, :, None] + np.arange(L)).reshape(2000, -1)
    half = np.arange(n) >= np.searchsorted(rw.index, pd.Timestamp("2023-01-01"))
    book = lambda X, k, h: k * X[0] + (1 - k) * (X[1] - h * X[2])
    for k, h in ((0.8, 0.5), (0.8, 1.0), (0.7, 0.5), (0.7, 1.0)):
        d = sh(book(R[:, ix], k, h)) - sh(book(R[:, ix], 0.8, 0))
        g23 = sh(book(R[:, half], k, h)) - sh(book(R[:, half], 0.8, 0))
        print(f"  {int(k * 100)}/{100 - int(k * 100)} h {h} - 80/20 unhedged: Sharpe gain {sh(book(R, k, h)) - sh(book(R, 0.8, 0)):.2f} (2023+ {g23:.2f}), boot median {np.median(d):.2f}, 5th pct {np.percentile(d, 5):.2f}, P(gain > 0) {(d > 0).mean():.3f}", flush=True)
