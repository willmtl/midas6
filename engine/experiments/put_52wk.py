"""Are short puts safer on good stocks near the 52-week low, and riskier near the all-time high? Standalone, no wheel.
Every Friday close, each large-cap stock with cached chains 2020-2025: sell a 0.20-delta put (DTE env, 7 or 30), held
to the expiry close, fill at the bid less $0.65/contract. Bucket by place in the 52-week range
(0 = at the 52w low, 1 = at the 52w high) and by distance from the all-time high (adjusted close since 2019 bars).
Survivorship: the names are today's large caps, so "good stock at a low" is known to recover. Run:
DTE=7 python -m engine.experiments.put_52wk"""
import glob
import os
import numpy as np
import pandas as pd
from engine import data
from engine.backtest import Backtest, Ticker, pick

DTE = int(os.environ.get("DTE", 7))
NAMES = """AAPL ABBV ABT ADBE AMAT AMD AMZN AVGO AXP BAC BRK.B CAT COST CRM CSCO CVX DIS GE GOOGL GS HD IBM JNJ JPM KO
LIN LLY MA MCD META MRK MS MSFT MU NFLX NVDA ORCL PEP PG PM QCOM TMO TSLA TXN UNH V WFC WMT XOM""".split()


def bars_file(tk):                                        # newest cached daily bars (data.bars keys on yesterday: refetch)
    fs = [(f.rsplit("_", 2)[2], f.rsplit("_", 2)[1], f) for f in glob.glob(str(data.ROOT / "bars" / f"{tk}_*_*.parquet"))
          if f.rsplit("_", 2)[1] <= "2019-12-01"]
    return max(fs, key=lambda x: (x[0], [-ord(c) for c in x[1]]))[2]


data.bars = lambda tk, start="2019-01-01", end=None: pd.read_parquet(bars_file(tk))
bt = Backtest(universe=["QQQ"], end="2025-12-31")
cfg = bt.cfg
fee = cfg.costs.option_per_contract / 100
years = list(range(2020, 2026))
fri = pd.DatetimeIndex(bt.sessions).to_series()
fri = pd.DatetimeIndex(fri.groupby(fri.dt.strftime("%G-%V")).max().values)
fri = fri[(fri >= "2020-01-01") & (fri <= "2025-12-15")]

rows = []
for tk in NAMES:
    try:
        t = Ticker(tk, bt.spy_close, cfg, years)
    except Exception as x:
        print(f"skip {tk}: {x}", flush=True)
        continue
    a = t.ind.adj
    lo, hi, ath = a.rolling(252, min_periods=200).min(), a.rolling(252, min_periods=200).max(), a.cummax()
    for d in fri:
        if d not in t.chain or d not in t.sidx or np.isnan(lo.get(d, np.nan)):
            continue
        S, i = t.close[d], t.sidx[d]
        r = pick(t.surface(d, "P", bt.rate.get(d, 0)), 0.20, DTE, (0.10, 0.30), cfg.costs)
        if r is None:
            continue
        ix = t.close.index.searchsorted(r.expiration, side="right") - 1
        e = t.close.index[ix]
        if e <= d or e < r.expiration - pd.Timedelta(days=4) or (r.expiration - d).days > DTE + 5 or any(d < x <= e for x in t.splits):
            continue                                      # no settlement close, wrong expiry, or a split inside the trade
        rows.append(dict(tk=tk, d=d, piv=r.iv, otm=1 - r.strike / S, prem=(r.bid - fee) / S,
                         put=(r.bid - fee - max(r.strike - t.close.iloc[ix], 0)) / S, itm=t.close.iloc[ix] < r.strike,
                         pos=(a[d] - lo[d]) / (hi[d] - lo[d]), dath=a[d] / ath[d] - 1))
df = pd.DataFrame(rows)
_dst = data.ROOT / f"put_52wk_{DTE}.csv"
_tmp = str(_dst) + ".tmp"
df.to_csv(_tmp, index=False)
os.replace(_tmp, _dst)
df["pb"] = pd.cut(df.pos, [-.01, .1, .3, .5, .7, .9, 1.01], labels=["0-10% (at low)", "10-30", "30-50", "50-70", "70-90", "90-100 (at high)"])
df["ab"] = pd.cut(df.dath, [-1, -.3, -.15, -.05, -.01, 0.001], labels=["ATH -30%+", "-15..-30", "-5..-15", "-1..-5", "within 1% of ATH"])


def tab(by, g0):
    print(f"\n{'bucket':18s} {'n':>5s} {'prem%':>6s} {'OTM%':>5s} {'IV':>5s} {'mean%':>6s} {'t':>5s} {'ITM%':>5s} {'loss|ITM%':>9s} {'p5%':>6s} {'worst%':>7s}  2020-22 | 2023-25 mean%")
    for k, g in g0.groupby(by, observed=True):
        w = g.groupby("d").put.mean()                     # one obs per week: same-week trades are not independent
        itm = g[g.itm]
        h = [g[g.d.dt.year <= 2022].put.mean() * 100, g[g.d.dt.year >= 2023].put.mean() * 100]
        print(f"{k:18s} {len(g):5d} {g.prem.mean() * 100:6.2f} {g.otm.mean() * 100:5.1f} {g.piv.mean():5.2f} {g.put.mean() * 100:6.3f} "
              f"{w.mean() / w.std() * np.sqrt(len(w)):5.1f} {g.itm.mean() * 100:5.1f} {itm.put.mean() * 100 if len(itm) else 0:9.2f} "
              f"{g.put.quantile(.05) * 100:6.2f} {g.put.min() * 100:7.1f}  {h[0]:+.3f} | {h[1]:+.3f}")


def book(g, N=10):                                         # cash-secured, 1/N notional per put, idle slots in cash
    p = g.groupby("d").put.sum().div(N).clip(lower=-1).reindex(fri, fill_value=0.0)
    p = p.iloc[::max(1, round(DTE / 7))]                  # non-overlapping cycles for 30 DTE
    eq, per = (1 + p).cumprod(), 52 / max(1, round(DTE / 7))
    return (eq.iloc[-1] ** (per / len(p)) - 1) * 100, p.mean() / p.std() * np.sqrt(per), (eq / eq.cummax().clip(lower=1) - 1).min() * 100, (g.groupby("d").size().reindex(fri).fillna(0).clip(upper=N) / N).mean() * 100


print(f"DTE {DTE}, 0.20-delta puts, {df.tk.nunique()} large caps, {len(df)} trades, {df.d.min():%Y-%m-%d}..{df.d.max():%Y-%m-%d}")
print("put = (bid - fee - payoff at expiry) / spot; t from weekly means")
tab("pb", df)
tab("ab", df)
print(f"\nbook, up to 10 names/week, CAGR / Sharpe / maxDD / avg slots used:")
for lab, g in (("all", df), ("pos <= 10% (at low)", df[df.pos <= .1]), ("pos <= 30%", df[df.pos <= .3]),
               ("pos >= 90% (at high)", df[df.pos >= .9]), ("within 1% of ATH", df[df.dath >= -.01]), ("ATH -15%+", df[df.dath <= -.15])):
    g = g.sample(frac=1, random_state=0)                  # random pick when more than 10 names qualify
    print(f"  {lab:22s} " + "%5.1f%% %5.2f %6.1f%% %4.0f%%" % book(g.groupby("d").head(10)))
