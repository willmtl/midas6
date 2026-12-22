"""Per-pick weight cap 0.33 (excess spread to the other picks, cash only if all capped), target weights, all-in costs. Retained picks keep their drifted weight (return effect included), new picks share the rest of the exposure; costs on entries/exits only. Pick cost 0.38%, borrow 0.5%. Hedged 80/20 (IWM h 1.0) rebalanced when the wheel weight drifts (cost c x traded notional: 0.1% / 0.5% / 1%) more than a band from 0.80 (checked at each close) vs yearly / never.
Frame as wheel_flag_delta."""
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
print(f"picks per month: {q.groupby('date').size().value_counts().sort_index().to_dict()}", flush=True)
def fill(w, cap=0.33):
    w = w.copy()
    for _ in range(20):
        over = w > cap
        ex = (w[over] - cap).sum()
        w[over] = cap
        room = ~over & (w < cap)
        if ex < 1e-9 or not room.any():
            break
        w[room] += ex * w[room] / w[room].sum()
    return w
q["w"] = q.groupby("date").w.transform(fill)
if True:
    prev = {}
    for dt in sorted(q.date.unique()):
        g = q[q.date == dt]
        br = base.get(dt, 0.0)
        drift = {r.ticker: prev[r.ticker] for r in g.itertuples() if r.ticker in prev}
        sd = sum(drift.values())
        if sd > g.expo.iloc[0]:
            drift = {k: v * g.expo.iloc[0] / sd for k, v in drift.items()}
        free = max(g.expo.iloc[0] - sum(drift.values()), 0)
        new = g[~g.ticker.isin(drift)]
        nw = fill(new.w / new.w.sum() * free) if len(new) and new.w.sum() > 0 else new.w * 0   # new picks capped too (excess to the other new picks, cash if all capped)
        for i, r in g.iterrows():
            q.loc[i, "w"] = drift[r.ticker] if r.ticker in drift else nw[i]
        h = q[q.date == dt]; gb = 1 + (h.w * h.ret).sum() / h.w.sum() if h.w.sum() > 0 else 1 + br   # basket return of the weights actually held (br is the official weights)
        prev = {r.ticker: r.w * (1 + r.ret) / gb for r in h.itertuples()}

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
    rf00 = rf0 - ex * (ir0 + 0.005 / 252)
    W = q.pivot_table(index="date", columns="ticker", values="w", aggfunc="sum").fillna(0).sort_index()
    to = W.diff().abs().sum(axis=1)
    to.iloc[0] = W.iloc[0].sum()
    keep = (W > 0) & (W.shift() > 0)
    to2 = W.diff().abs().where(~keep, 0).sum(axis=1)
    to2.iloc[0] = W.iloc[0].sum()
    print(f"entries/exits only turnover {to2.mean():.2f} vs full {to.mean():.2f}; retained picks per month {keep.sum(axis=1).mean():.2f}, their mean |dw| {W.diff().abs().where(keep).stack().mean():.3f}", flush=True)
    print(f"flagship turnover per month: mean {to.mean():.2f}, median {to.median():.2f} (sum |dw|, both sides)", flush=True)
    day = {d: rw.index[rw.index > pd.Timestamp(d)][0] for d in to.index if pd.Timestamp(d) >= we.index[0] and (rw.index > pd.Timestamp(d)).any()}   # pre-2020-03 rebalances are outside the window (were all piled onto the first session)
    books = {"wheel only": rw}
    exm = pd.Series({m["date"]: m["exposure"] for m in M}).sort_index()
    for c, ci, iw, bf, mode in [(0.0038, 0.0005, "delta", 0.005, "entries/exits")]:
        cost = pd.Series(0.0, rw.index)
        for d, t in (to if mode == "full" else to2).items():
            if d in day:
                ti = exm.diff().fillna(exm).abs()[d] if iw == "delta" else 2 * exm[d] if iw == "full" else 0
                cost[day[d]] += c * t + ci * (0 if pd.isna(ti) else ti)
        rf = (rf0 - ex * (ir0 + bf / 252) - cost).reindex(rw.index).fillna(0)
        books["flagship hedged, cap 0.33 redistributed"] = rf
        books["80/20 yearly, cap 0.33 redistributed"] = mix(0.8, rw.index.to_period("Y-DEC"))
    for nm, r in books.items():
        e = pd.concat([pd.Series([1.0], [r.index[0] - pd.offsets.BDay()]), (1 + r).cumprod()])  # base 1.0 at the prior close
        out = []
        for sl, se in ((slice(None), slice(None)), (slice(None, "2022-12-31"), slice(None, "2022-12-31")), (slice("2023-01-01", None), slice("2022-12-30", None))):  # equity windows start at the prior close
            x = e[se]
            st = stats(x)
            out.append(f"{st['cagr'] * 100:6.1f} / {r[sl].mean() / r[sl].std() * np.sqrt(252):.2f} / {st['max_dd'] * 100:6.1f}")
        print(f"  {nm:40s} {' | '.join(out)}", flush=True)
print("[2020-03+ | to 2022 | 2023+] cagr / daily sharpe / daily max dd")
