"""Flagship daily SPY crash breaker: daily book (flagship_dip_daily frame), flagship goes to cash for the rest of the
calendar month once SPY's close is X% below its 20-session high (decided at that close, out from the next session);
0.1% cost per exit. Also QQQ as the trigger."""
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
    e = pd.concat([pd.Series(1.0, [pd.Timestamp(q.date.min())]), e])   # base 1 at the first formation: keep day one's return
    r0 = e.pct_change().dropna()
    books = {"base": r0}
    for etf in ("SPY", "QQQ"):
        c = prices(etf, 2014).adj_close
        dd = (c / c.rolling(20).max() - 1).reindex(r0.index).ffill()
        for x in (0.05, 0.08, 0.10, 0.15):
            hit = (dd <= -x).shift(1, fill_value=False)
            out = hit.groupby(r0.index.to_period("M")).cummax()
            first = out & ~out.shift(1, fill_value=False)
            books[f"{etf} {x:.0%} out"] = r0.where(~out, 0) - first * 0.001
    print(f"out days {[(k, int((v == 0).sum())) for k, v in books.items()]}", flush=True)
    for nm, r in books.items():
        e = pd.concat([pd.Series(1.0, [pd.Timestamp(q.date.min())]), (1 + r).cumprod()])   # base 1: CAGR / DD from the start
        out = []
        for sl in (slice(None), slice(None, "2020-12-31"), slice("2021-01-01", None)):
            x = e[sl] if sl.start is None else e["2020-12-31":]   # OOS levels from the 2020 close: keep the first 2021 return
            st = stats(x)
            out.append(f"{st['cagr'] * 100:6.1f} / {r[sl].mean() / r[sl].std() * np.sqrt(252):.2f} / {st['max_dd'] * 100:6.1f}")
        print(f"  {nm:18s} {' | '.join(out)}", flush=True)
print("[all | 2016-2020 | 2021+] cagr / daily sharpe / daily max dd")
