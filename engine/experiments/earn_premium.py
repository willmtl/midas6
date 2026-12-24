"""Earnings-announcement premium (Frazzini-Lamont 2007, Barber et al. 2013): stocks earn more in the days around a
scheduled earnings report, as attention-driven buyers bid them up. Universe: every letters-only ticker in the Polygon
grouped daily panel whose 20-session median dollar volume reached $20M (delisted included). Report dates and timing
from EODHD earnings history (dates are announced weeks ahead, so known in time). Reaction day = the report date for
BeforeMarket, the next session for AfterMarket/unknown. Trade: buy at the close HOLD sessions before the reaction day,
sell at the reaction-day close, COST per side, equal weight across open events, fully invested when any are open, cash
otherwise. Benchmarks: same days in SPY, and the excess over SPY. Settings fixed before looking; 2022+ is the check.
  deck-stack exec backend -- python -m engine.experiments.earn_premium"""
import concurrent.futures as cf
import numpy as np
import pandas as pd
from engine import data
from engine.metrics import stats
from engine.experiments.gap_news import panel

HOLD, COST, MINDV = 2, 0.001, 2e7


def prices():
    def build():
        p = panel()
        p["dvol"] = (p.close * p.volume).groupby(p.ticker).transform(lambda v: v.shift().rolling(20, min_periods=10).median())
        keep = p.groupby("ticker").dvol.max()
        return p[p.ticker.isin(keep[keep >= MINDV].index)][["ticker", "date", "close", "dvol"]].reset_index(drop=True)
    return data._cached("earn_premium_px", build)


def reports(tickers):
    def one(tk):
        try:
            e = data.earnings(tk)
        except Exception:
            return None
        return e.assign(ticker=tk) if len(e) else None
    with cf.ThreadPoolExecutor(8) as ex:
        e = pd.concat([x for x in ex.map(one, tickers) if x is not None])
    e["report_date"] = pd.to_datetime(e.report_date)
    return e[e.report_date >= "2017-02-01"].drop_duplicates(["ticker", "report_date"])


def main():
    p = prices()
    sess = pd.DatetimeIndex(sorted(p.date.unique()))
    e = reports(sorted(p.ticker.unique()))
    print(f"{p.ticker.nunique()} tickers, {e.ticker.nunique()} with earnings, {len(e)} reports")
    # reaction session index per report
    i = sess.searchsorted(e.report_date)
    e["r"] = np.where(e["when"].eq("BeforeMarket"), i, i + 1)
    e = e[(e.r >= HOLD) & (e.r < len(sess))]
    e["d_in"], e["d_out"] = sess[e.r - HOLD], sess[e.r]
    c = p.set_index(["ticker", "date"]).close
    e["px_in"] = c.reindex(pd.MultiIndex.from_arrays([e.ticker, e.d_in])).values
    e["px_out"] = c.reindex(pd.MultiIndex.from_arrays([e.ticker, e.d_out])).values
    e["dv"] = p.set_index(["ticker", "date"]).dvol.reindex(pd.MultiIndex.from_arrays([e.ticker, e.d_in])).values
    e = e[(e.dv >= MINDV) & (e.px_in >= 5)].dropna(subset=["px_in", "px_out"])
    e["ret"] = e.px_out / e.px_in - 1
    e = e[e.ret.abs() < 1]                                  # unadjusted split inside the window
    # daily book: each event's daily path from d_in to d_out
    cc = c.unstack(0)
    dr = cc.pct_change(fill_method=None)
    w = pd.DataFrame(0.0, index=sess, columns=cc.columns)
    for tk, a, b in zip(e.ticker, e.r - HOLD + 1, e.r + 1):
        w.iloc[a:b, w.columns.get_loc(tk)] = 1.0
    n = w.sum(1)
    r = (w * dr.reindex(index=sess, columns=w.columns).fillna(0)).sum(1) / n.replace(0, np.nan)
    turn = (w.diff().abs().sum(1) / n.replace(0, np.nan).combine(n.shift(), max)).fillna(0)
    r = (r - COST * turn).fillna(0)
    print(f"{len(e)} trades, mean {e.ret.mean():+.3%} (median {e.ret.median():+.3%}) gross, win {(e.ret > 0).mean():.0%},"
          f" invested {(n > 0).mean():.0%} of sessions, mean {n[n > 0].mean():.0f} names")
    mk = pd.Series(dr.get("SPY", pd.Series(dtype=float))).reindex(sess).fillna(0)
    for name, sl in (("all", slice(None)), ("2017-2021", slice(None, "2021-12-31")), ("2022+", slice("2022-01-01", None))):
        k = 0 if sl.start is None else len(r[:sl.start]) - 1   # from the close before the window: keep its first return
        s = stats((1 + r.iloc[k:][:sl.stop]).cumprod())
        x = stats((1 + (r - mk * (n > 0)).iloc[k:][:sl.stop]).cumprod())
        print(f"{name:10} CAGR {s['cagr']:+.1%} Sharpe {s['sharpe']:.2f} DD {s['max_dd']:+.1%} | minus SPY on held days: CAGR {x['cagr']:+.1%} Sharpe {x['sharpe']:.2f}")
    print((1 + r).groupby(r.index.year).prod().sub(1).to_string(float_format=lambda v: f"{v:+.1%}"))


if __name__ == "__main__":
    main()
