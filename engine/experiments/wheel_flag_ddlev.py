"""Hedged 80/20 mix (short IWM h x exposure on the flagship sleeve, yearly December rebalance) (h 1.0) levered x1.3 / x1.4 (5%/yr on the
borrowed L-1), cut to x1.0 while the levered book is more than 3/5/8% under its peak (decided at the close for the next day); frames as wheel_flag_hedge."""
import json
import pandas as pd
from engine import data
from engine.metrics import stats

import numpy as np
from engine.experiments.auditor_scan import prices
from engine.experiments.income_etfs import total_return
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
    ir0 = total_return("IWM", "2014-01-01")[0].pct_change().reindex(rw.index).fillna(0)   # total return: the short hedge pays IWM dividends
    rf = rf - 1.0 * ex * (ir0 + 0.005 / 252)
    hb = mix(0.8, rw.index.to_period("Y-DEC"))
    def ddlev(hi, lo, th):
        out, eq, pk, L = [], 1.0, 1.0, hi
        for x in hb.values:
            y = L * x - (L - 1) * 0.05 / 252
            out.append(y)
            eq *= 1 + y; pk = max(pk, eq)
            L = lo if eq / pk - 1 <= -th else hi
        return pd.Series(out, hb.index)
    books = {"hedged 80/20 x1.0": hb, "hedged x1.3": 1.3 * hb - 0.3 * 0.05 / 252, "hedged x1.4": 1.4 * hb - 0.4 * 0.05 / 252}
    for th in (0.03, 0.05, 0.08):
        books[f"x1.3, x1.0 when dd>{int(th*100)}%"] = ddlev(1.3, 1.0, th)
        books[f"x1.4, x1.0 when dd>{int(th*100)}%"] = ddlev(1.4, 1.0, th)
    for nm, r in books.items():
        e = pd.concat([pd.Series(1.0, [we.index[0]]), (1 + r).cumprod()])   # base 1.0 at the wheel start close
        o = []
        for sl in (slice(None), slice(None, "2022-12-31"), slice("2023-01-01", None)):
            st = stats(e[sl] if sl.start is None else e["2022-12-30":])
            o.append(f"{st['cagr'] * 100:6.1f} / {r[sl].mean() / r[sl].std() * np.sqrt(252):.2f} / {st['max_dd'] * 100:6.1f}")
        print(f"  {nm:26s} {' | '.join(o)}", flush=True)
print("[2020-03+ | to 2022 | 2023+] cagr / daily sharpe / daily max dd; IWM h 1.0 on flagship; lev decided at close for next day")
