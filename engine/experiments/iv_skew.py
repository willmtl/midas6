"""Does implied-volatility skew predict the market? Two skew measures, forward index returns, no look-ahead.
1. CBOE SKEW index (SPX 30-day tail skew, 1990+) vs forward SPX returns (CBOE price history).
2. Chain skew from ThetaData EOD (2020-03+): IV(25-delta put) - IV(25-delta call), ~30 DTE, for SPY and QQQ,
   vs forward returns of the same ETF. Also normalized by the 50-delta put IV.
Signal = level and its 252-session percentile (past only). Tests per horizon: Spearman IC, OLS slope t-stat with
Newey-West (lag = horizon) for the overlapping windows, quintile means, P(drop > 5% in 21d), forward realized vol.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/iv_skew.py"""
import dataclasses, io
import numpy as np
import pandas as pd
from engine import data
from engine.backtest import Backtest, pick
from engine.config import Config

H = (5, 21, 63)


def cboe(name):
    url = f"https://cdn.cboe.com/api/global/us_indices/daily_prices/{name}_History.csv"
    def build():
        d = pd.read_csv(io.BytesIO(data._get(url)))
        d["DATE"] = pd.to_datetime(d["DATE"])
        return d.set_index("DATE")[[d.columns[-1]]].rename(columns=lambda c: "v")
    return data._cached(f"cboe_{name}", build)["v"]


def nw_t(x, y, lag):
    """OLS slope t-stat of y on x, Newey-West standard error (overlapping forward windows)."""
    x, y = x - x.mean(), y - y.mean()
    b = (x @ y) / (x @ x)
    u = x * (y - b * x)
    s = u @ u + 2 * sum((1 - k / (lag + 1)) * (u[k:] @ u[:-k]) for k in range(1, lag + 1))
    return b / (np.sqrt(s) / (x @ x))


def study(name, sig, close):
    lr = np.log(close).diff()
    print(f"\n=== {name}: {sig.dropna().index[0].date()}..{sig.dropna().index[-1].date()}, n={sig.notna().sum()} ===")
    pct = sig.rolling(252, min_periods=126).rank(pct=True)
    for h in H:
        fwd = np.log(close).shift(-h) - np.log(close)
        fvol = lr[::-1].rolling(h).std()[::-1].shift(-1) * 252 ** .5
        for lab, s in (("level", sig), ("pct1y", pct)):
            d = pd.concat({"s": s, "f": fwd, "v": fvol}, axis=1).dropna()
            ic, icv = d.s.rank().corr(d.f.rank()), d.s.rank().corr(d.v.rank())
            t = nw_t(d.s.values, d.f.values, h)
            q = pd.qcut(d.s, 5, labels=False, duplicates="drop")
            g = d.groupby(q).f.mean() * 100
            print(f"h={h:>2} {lab:5}  IC ret {ic:+.3f} (NW t {t:+.2f})  IC fwd vol {icv:+.3f}  "
                  f"quintile fwd ret % Q1..Q5: " + " ".join(f"{v:+.2f}" for v in g) + f"  Q5-Q1 {g.iloc[-1] - g.iloc[0]:+.2f}")
    # crash odds by percentile quintile: P(21d return < -5%)
    f21 = np.log(close).shift(-21) - np.log(close)
    d = pd.concat({"s": pct, "f": f21}, axis=1).dropna()
    p = d.groupby(pd.qcut(d.s, 5, labels=False)).f.apply(lambda x: (x < np.log(.95)).mean() * 100)
    print("P(21d drop > 5%) by pct1y quintile Q1..Q5: " + " ".join(f"{v:.1f}%" for v in p) + f"  base {(d.f < np.log(.95)).mean() * 100:.1f}%")
    return pct


def timing(name, pct, close, cut=0.8):
    """Long index only when the skew percentile (yesterday) is below `cut`, else cash (0%); vs buy-hold."""
    r = close.pct_change()
    on = (pct.shift(1) < cut).reindex(r.index).fillna(True)
    for lab, x in (("buy-hold", r), (f"out when pct>{cut}", r.where(on, 0.0))):
        x = x[pct.first_valid_index():].dropna()
        cagr = (1 + x).prod() ** (252 / len(x)) - 1
        dd = ((1 + x).cumprod() / (1 + x).cumprod().cummax().clip(lower=1) - 1).min()
        print(f"  {name} {lab:16} CAGR {cagr * 100:5.1f}%  Sharpe {x.mean() / x.std() * 252 ** .5:.2f}  maxDD {dd * 100:.1f}%  in-market {(x != 0).mean() * 100:.0f}%")


spx, skew = cboe("SPX"), cboe("SKEW")
skew = skew[skew > 0]
p = study("CBOE SKEW vs SPX", skew, spx)
for a, b in (("1990", "2009"), ("2010", "2026")):
    study(f"CBOE SKEW vs SPX {a}-{b}", skew[a:b], spx[a:b])
timing("SPX", p, spx)
timing("SPX", p, spx, cut=0.2)   # in market only in the bottom skew quintile

bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
for tk in ("SPY", "QQQ"):
    t = bt.t[tk]
    rows = {}
    for d in bt.sessions:
        put = pick(t.surface(d, "P", bt.rate[d]), 0.25, 30, (0.18, 0.32), bt.cfg.costs)
        call = pick(t.surface(d, "C", bt.rate[d]), 0.25, 30, (0.18, 0.32), bt.cfg.costs)
        atm = pick(t.surface(d, "P", bt.rate[d]), 0.50, 30, (0.4, 0.6), bt.cfg.costs)
        if put is not None and call is not None and atm is not None:
            rows[d] = (put.iv - call.iv, (put.iv - call.iv) / atm.iv)
    sk = pd.DataFrame(rows, index=["abs", "norm"]).T
    print(f"\n{tk} 25d put-call skew (vol pts): median {sk['abs'].median() * 100:.1f}, days {len(sk)}")
    for c in sk:
        pp = study(f"{tk} chain skew ({c})", sk[c], t.close)
    timing(tk, pp, t.close)
