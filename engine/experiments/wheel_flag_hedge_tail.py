"""Tail check of the levered hedged mix: worst 1/5/21-session and calendar-month returns and their dates.
Hedged 80/20 mix (short IWM h x exposure on the flagship sleeve, yearly December rebalance) levered L x (daily, 5%/yr on
the borrowed L-1; 7% and 9% for h 1.0 x1.3) to match the unhedged 80/20 drawdown: CAGR at equal DD; frames as wheel_flag_hedge."""
import json
import pandas as pd
from engine import data
from engine.metrics import stats

import numpy as np
from engine.experiments.auditor_scan import prices


def tret(tk):
    """Daily total return of a hedge ETF: split-adjusted close plus the cash dividend on the ex-date (a short pays it)."""
    b = prices(tk, 2014)
    c, k = b.adj_close, b.adj_close / b.close
    dv = data.dividends(tk)
    d = pd.Series(dv.cash_amount.values, pd.to_datetime(dv.ex_dividend_date)).groupby(level=0).sum() if len(dv) else pd.Series(dtype=float, index=pd.DatetimeIndex([]))
    pos = c.index.searchsorted(d.index)   # an off-session ex-date (holiday-dated record, missing bar) counts on the next session
    ok = (d.index >= c.index[0]) & (pos < len(c))
    d = d[ok].groupby(c.index[pos[ok]]).sum()
    return (c + d.reindex(c.index).fillna(0) * k) / c.shift(1) - 1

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
    print(f"daily corr wheel/flagship {rw.corr(rf):.2f}, monthly {(1 + rw).resample('ME').prod().corr((1 + rf).resample('ME').prod()):.2f}", flush=True)
    def mix(k, g):
        a, b = (1 + rw).groupby(g).cumprod(), (1 + rf).groupby(g).cumprod()
        v = k * a + (1 - k) * b
        prev = v.groupby(g).shift(1).fillna(1)
        return v / prev - 1
    books = {"wheel only": rw, "80/20 unhedged": mix(0.8, rw.index.to_period("Y-DEC")), "wheel x1.2": 1.2 * rw - 0.2 * 0.05 / 252}
    rf0 = rf.copy()
    ex = pd.Series({d: m["exposure"] for m in M for d in pd.bdate_range(m["date"], m["ndate"])[1:]})
    ex = ex[~ex.index.duplicated(keep="last")].reindex(rw.index).fillna(0)
    for ix in ("IWM",):
     cc = prices(ix, 2014).adj_close
     ir0 = tret(ix).reindex(rw.index).fillna(0)   # total return: the short pays the dividend
     for gate in ("always",):
      on = pd.Series(1.0, rw.index) if gate == "always" else (cc < cc.rolling(gate).mean()).shift(1).reindex(rw.index).fillna(False).astype(float)
      ir = ir0 * on
      print(f"  gate {gate}: on {on.mean():.2f}", flush=True)
      for d in (0.5, 1.0):
        rf = rf0 - d * ex * on * (ir0 + 0.005 / 252)
        pass
        hb = mix(0.8, rw.index.to_period("Y-DEC"))
        for L in (1.0, 1.1, 1.2, 1.3, 1.4):
            for mr in ((0.05, 0.07, 0.09) if (d, L) == (1.0, 1.3) else (0.05,)):
                books[f"80/20 h {d} x{L}" + (f" margin {int(mr * 100)}%" if mr != 0.05 else "")] = L * hb - (L - 1) * mr / 252
    for nm in ("wheel only", "80/20 unhedged", "80/20 h 1.0 x1.0", "80/20 h 1.0 x1.3", "80/20 h 0.5 x1.2"):
        r = books[nm]
        e = pd.concat([pd.Series(1.0, [we.index[0]]), (1 + r).cumprod()])   # base 1.0 at the wheel start close
        out = []
        for n in (1, 5, 21):
            x = e.pct_change(n)
            out.append(f"{n}d {x.min() * 100:6.1f}% ({x.idxmin().date()})")
        mo = (1 + r).resample("ME").prod() - 1
        print(f"  {nm:20s} {'  '.join(out)}  month {mo.min() * 100:6.1f}% ({mo.idxmin().date()})", flush=True)
