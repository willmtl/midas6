"""Late-filing notices (NT 10-K / NT 10-Q; Bartov-DeFond-Konchitchki 2017: ~-2..-7% drift after). Events from EDGAR
full-index form.idx (initial notices), CIK -> ticker via Form 345 issuer records (nearest within 365 days), one per
ticker per 90 days. (1) Short book: short at the open of the first session after the filing date, cover at the close
HOLD sessions later, K slots, COST per side, borrow BORROW/yr on the whole book (overcharges idle slots). 4 cells
(all vs small x hold 21/63) ranked on 2017-2020 Sharpe; 2021+ the check. (2) Flagship veto: a pick with a notice in
the 180 days to formation is swapped for SPY.
  deck-stack exec backend -- python -m engine.experiments.late_filing"""
import json
import numpy as np
import pandas as pd
from engine import data
from engine.metrics import stats
from engine.experiments.gap_news import panel
from engine.experiments.income_etfs import total_return
from engine.experiments import insider_cluster as ic
from engine.experiments.activist_13d import QS, filings13d, issuers

BORROW = 0.05


def main():
    f = pd.concat([filings13d(q, form) for q in QS for form in ("NT 10-K", "NT 10-Q")]).drop_duplicates()
    f["cik"] = f.cik.astype(int).astype(str)
    f["filed"] = pd.to_datetime(f.filed)
    iss = pd.concat([issuers(q) for q in QS])
    iss["cik"] = iss.cik.astype(int).astype(str)
    iss["filed"] = pd.to_datetime(iss.filed)
    iss = iss[iss.ticker.str.fullmatch(r"[A-Z]{1,5}", na=False)].sort_values("filed")
    e = pd.merge_asof(f.sort_values("filed"), iss.rename(columns={"filed": "seen"}), left_on="filed", right_on="seen",
                      by="cik", direction="nearest", tolerance=pd.Timedelta(days=365)).dropna(subset=["ticker"])
    allev = e[["ticker", "filed"]]
    keep, last = [], {}
    for tk, d in zip(e.ticker, e.filed):
        ok = tk not in last or (d - last[tk]).days > 90
        keep.append(ok)
        last[tk] = d if ok else last[tk]
    e = e[keep][["ticker", "filed"]].copy()
    print(f"{len(f)} notices, {len(e)} events with a ticker")
    p = panel()
    p["dvol"] = (p.close * p.volume).groupby(p.ticker).transform(lambda v: v.shift().rolling(20, min_periods=10).median())
    p["prev"] = p.groupby("ticker").close.shift()
    sess = pd.DatetimeIndex(sorted(p.date.unique()))
    px = p.set_index(["ticker", "date"])
    cl = p.pivot(index="date", columns="ticker", values="close").reindex(sess)
    op = p.pivot(index="date", columns="ticker", values="open").reindex(sess)
    spy = total_return("SPY", "2016-01-01")[0].reindex(sess).ffill().pct_change().fillna(0)   # panel close is price-only
    e["i"] = sess.searchsorted(e.filed, side="right")
    e = e[e.i < len(sess)]
    e["d_in"] = sess[e.i]
    k = pd.MultiIndex.from_arrays([e.ticker, e.d_in])
    e["open"], e["prev"], e["dvol"] = (px[c].reindex(k).values for c in ("open", "prev", "dvol"))
    e = e[(e.prev >= 3) & (e.dvol >= 1e6)].dropna(subset=["open"])
    rows, cost = [], ic.COST
    ic.COST = -cost                                      # negating the long book flips costs; pre-flip so shorts still pay them
    for size, hi in (("all", np.inf), ("small", 1e7)):
        y = e[e.dvol <= hi]
        for hold in (21, 63):
            r = -ic.book(y, hold, sess, cl, op) - BORROW / 252
            # cumprod from the session before each slice so stats() (base = first level) keeps the slice's first return
            ri = r[:"2020-12-31"]
            a_, b_ = stats((1 + ri.iloc[max(ri.ne(0).values.argmax() - 1, 0):]).cumprod()), stats((1 + r.iloc[len(ri) - 1:]).cumprod())
            rows.append(dict(size=size, hold=hold, n=len(y), is_cagr=a_["cagr"], is_sh=a_["sharpe"],
                             oos_cagr=b_["cagr"], oos_sh=b_["sharpe"], oos_dd=b_["max_dd"]))
    ic.COST = cost
    print(pd.DataFrame(rows).sort_values("is_sh", ascending=False).to_string(index=False, float_format=lambda v: f"{v:+.2f}"))
    m = stats((1 + spy.iloc[len(spy[:"2020-12-31"]) - 1:]).cumprod())
    print(f"SPY 2021+: CAGR {m['cagr']:+.1%} Sharpe {m['sharpe']:.2f}")
    # flagship veto
    M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
    q = pd.DataFrame([dict(date=m["date"], ticker=x["ticker"], ret=x["ret"], w=x["weight"], expo=m["exposure"]) for m in M for x in m["picks"] if x.get("ret") is not None])
    q["w"] = q.w / q.groupby("date").w.transform("sum") * q.expo
    q["bad"] = [((allev.ticker == r.ticker) & (allev.filed < pd.Timestamp(r.date)) & (allev.filed > pd.Timestamp(r.date) - pd.Timedelta(days=180))).any() for r in q.itertuples()]
    spyr = {m["date"]: m["spy_ret"] for m in M}
    base = pd.Series({m["date"]: m["exposure"] * m["basket_ret"] for m in M})   # official book; q.w carries the same exposure
    veto = base + q[q.bad].assign(d=lambda z: z.w * (z.date.map(spyr) - z.ret)).groupby("date").d.sum().reindex(base.index).fillna(0)
    print(f"flagship picks with a notice: {int(q.bad.sum())}/{len(q)}")
    for per, sl in (("2016-2020", slice(None, "2020-12-31")), ("2021+", slice("2021-01-01", None))):
        for name, r in (("baseline", base), ("veto", veto)):
            z = r.set_axis(pd.to_datetime(r.index))[sl]
            st = stats(pd.concat([pd.Series(1.0, [z.index[0] - pd.DateOffset(months=1)]), (1 + z).cumprod()]))   # keep month one
            print(f"{per} {name:8} CAGR {st['cagr']:+.1%} Sharpe {z.mean() / z.std() * 12 ** .5:.2f} DD {st['max_dd']:+.1%}")


if __name__ == "__main__":
    main()
