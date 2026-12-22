"""Wheel + flagship mix with a time-varying monthly flagship weight: sleeve momentum (flagship 30% when its trailing
return beat the wheel's, else 10%) and inverse-vol (risk parity) weights, vs fixed 80/20 monthly. Signals use data to
the previous month end only. Frames as wheel_flag_rebal."""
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
    g = rw.index.to_period("M")
    ms = sorted(set(g))
    def mix(ks):
        """ks: flagship weight per month; sleeves compound separately inside the month."""
        k = pd.Series(g.map(lambda p: ks[p]), rw.index)
        a, b = (1 + rw).groupby(g).cumprod(), (1 + rf).groupby(g).cumprod()
        v = (1 - k) * a + k * b
        prev = v.groupby(g).shift(1).fillna(1)
        return v / prev - 1
    def sig(fn):
        """fn(rw_past, rf_past) -> flagship weight, past = sessions before the month."""
        return {p: (fn(rw[rw.index < p.start_time], rf[rf.index < p.start_time]) if (rw.index < p.start_time).sum() >= 63 else 0.2) for p in ms}
    books = {"fixed 20%": mix({p: 0.2 for p in ms})}
    for n in (63, 126, 252):
        books[f"momo {n}d 30/10"] = mix(sig(lambda w, f: 0.3 if (1 + f[-n:]).prod() > (1 + w[-n:]).prod() else 0.1))
        books[f"flag abs {n}d 30/10"] = mix(sig(lambda w, f: 0.3 if (1 + f[-n:]).prod() > 1 else 0.1))
        books[f"inv vol {n}d"] = mix(sig(lambda w, f: (1 / f[-n:].std()) / (1 / f[-n:].std() + 1 / w[-n:].std())))
        iv = pd.Series(sig(lambda w, f: (1 / f[-n:].std()) / (1 / f[-n:].std() + 1 / w[-n:].std())))
        print(f"  inv vol {n}d flagship weight: mean {iv.mean():.2f} min {iv.min():.2f} max {iv.max():.2f}", flush=True)
    for nm, r in books.items():
        e = pd.concat([pd.Series(1.0, [we.index[0]]), (1 + r).cumprod()])   # base 1.0 at the wheel start close
        out = []
        for sl in (slice(None), slice(None, "2022-12-31"), slice("2023-01-01", None)):
            x = e[sl] if sl.start is None else e["2022-12-30":]   # 2023+ equity from the 2022 year-end close
            st = stats(x)
            out.append(f"{st['cagr'] * 100:6.1f} / {r[sl].mean() / r[sl].std() * np.sqrt(252):.2f} / {st['max_dd'] * 100:6.1f}")
        print(f"  {nm:24s} {' | '.join(out)}", flush=True)
print("[2020-03+ | to 2022 | 2023+] cagr / daily sharpe / daily max dd")
