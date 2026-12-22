"""Flagship in-month stop: daily flagship book (picks' adj paths, formation to next formation) from 2020-03, with a fixed or
trailing stop per holding month (breach at close t, flat from close t+1 to the next formation) vs no stop; also the daily
corr to the QQQ wheel."""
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
    print(f"daily corr wheel/flagship {rw.corr(rf):.2f}, monthly {(1 + rw).resample('ME').prod().corr((1 + rf).resample('ME').prod()):.2f}", flush=True)
    mid = pd.Series({d: i for i, m in enumerate(M) for d in pd.bdate_range(m["date"], m["ndate"])[1:]})
    mid = mid[~mid.index.duplicated(keep="last")].reindex(rf.index).ffill()
    books = {"flagship no stop": rf}
    for kind in ("fixed", "trail"):
        for s in (0.05, 0.08, 0.10, 0.15):
            out = []
            for _, g in rf.groupby(mid):
                e = (1 + g).cumprod()
                ref = e.cummax().clip(lower=1) if kind == "trail" else 1.0
                hit = (e / ref - 1 <= -s).shift(2, fill_value=False).cummax()   # breach seen at close t, exit at close t+1
                out.append(g.where(~hit, 0.0))
            books[f"stop {kind} {int(s * 100)}%"] = pd.concat(out).reindex(rf.index).fillna(0)
    for nm, r in books.items():
        e = pd.concat([pd.Series([1.0], [r.index[0] - pd.Timedelta(days=1)]), (1 + r).cumprod()])   # base before the first return
        o = []
        for sl, se in ((slice(None), slice(None)), (slice(None, "2022-12-31"), slice(None, "2022-12-31")),
                       (slice("2023-01-01", None), slice(e[:"2022-12-31"].index[-1], None))):   # 2023+ from the 2022 year-end close
            st = stats(e[se])
            o.append(f"{st['cagr'] * 100:6.1f} / {r[sl].mean() / r[sl].std() * np.sqrt(252):.2f} / {st['max_dd'] * 100:6.1f}")
        print(f"  {nm:24s} {' | '.join(o)}  off {(r == 0).mean() - (rf == 0).mean():.2f}", flush=True)
print("[2020-03+ | to 2022 | 2023+] cagr / daily sharpe / daily max dd; stop exits at next close, no costs")
