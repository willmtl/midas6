"""Standalone QQQ short strangle gated by IV rank: sell a 0.20d put + 0.20d call at the Friday close (7 DTE) or the
month's last close (30 DTE), fills at the bid less $0.65/contract, settled at intrinsic on the expiry close (no
missing-leg bias). IVR = (VXN - 52w low) / (52w high - 52w low); IV percentile = share of the past 252 days below today.
Compares every entry vs IVR / IVP gates. Per-trade return on spot, 1x notional, cash days earn 0.
IS <= 2023, OOS 2024+. Run: DTE=7|30 python -m engine.experiments.qqq_ivr_strangle"""
import os
import numpy as np
import pandas as pd
from engine import data
from engine.backtest import Backtest, Ticker, pick

DTE = int(os.environ.get("DTE", 7))
bt = Backtest(universe=["QQQ"])
cfg = bt.cfg
fee = cfg.costs.option_per_contract / 100
t = Ticker("QQQ", bt.spy_close, cfg, range(bt.sessions[0].year, bt.sessions[-1].year + 1))

vxn = data.fred("VXNCLS").squeeze().astype(float).dropna()
lo, hi = vxn.rolling(252).min(), vxn.rolling(252).max()
ivr = ((vxn - lo) / (hi - lo) * 100).reindex(t.close.index).ffill()
ivp = (vxn.rolling(252).apply(lambda w: (w[:-1] < w[-1]).mean() * 100, raw=True)).reindex(t.close.index).ffill()


def leg(d, right, S):
    r = pick(t.surface(d, right, bt.rate.get(d, 0)), 0.20, DTE, (0.10, 0.30), cfg.costs)
    if r is None:
        return None
    ix = t.close.index.searchsorted(r.expiration, side="right") - 1
    e = t.close.index[ix]
    if e <= d or e < r.expiration - pd.Timedelta(days=4):
        return None
    X = t.close.iloc[ix]
    return (r.bid - fee - (max(r.strike - X, 0) if right == "P" else max(X - r.strike, 0))) / S


idx = t.close.index
entries = [d for d, n in zip(idx[:-1], idx[1:]) if (n.week != d.week if DTE <= 10 else n.month != d.month)]
rows = []
for d in entries:
    if d not in t.chain or np.isnan(ivr.get(d, np.nan)):
        continue
    S = t.close[d]
    p, c = leg(d, "P", S), leg(d, "C", S)
    if p is None or c is None:
        continue
    rows.append(dict(d=d, ivr=ivr[d], ivp=ivp[d], put=p, call=c))
df = pd.DataFrame(rows).set_index("d")
df["strangle"] = df.put + df.call
_dst = data.ROOT / f"qqq_ivr_strangle_{DTE}.csv"
_tmp = str(_dst) + ".tmp"
df.to_csv(_tmp)
os.replace(_tmp, _dst)
per = 52 if DTE <= 10 else 12


def stats(r):
    """r = per-period return with 0 on skipped periods."""
    eq = (1 + r).cumprod()
    return (f"CAGR {(eq.iloc[-1] ** (per / len(r)) - 1) * 100:6.1f}%  Sharpe {r.mean() / r.std() * np.sqrt(per):5.2f}  "
            f"DD {(eq / eq.cummax().clip(lower=1) - 1).min() * 100:6.1f}%")


def trades(g, col="strangle"):
    x = g[col]
    return f"n {len(x):4d}  mean {x.mean() * 100:+.3f}%  t {x.mean() / x.std() * np.sqrt(len(x)):5.2f}  win {(x > 0).mean() * 100:3.0f}%  worst {x.min() * 100:5.1f}%"


print(f"QQQ 0.20d short strangle, {DTE} DTE, {df.index[0].date()}..{df.index[-1].date()}  [all | IS <=2023 | OOS 2024+]")
gates = {"every entry": slice(None)} | {f"IVR > {k}": df.ivr > k for k in (30, 50, 70)} | {f"IVR < {k}": df.ivr < k for k in (30, 50)} \
    | {f"IVP > {k}": df.ivp > k for k in (50, 80)}
IS = df.index <= "2023-12-31"
for name, m in gates.items():
    m = pd.Series(True, df.index) if isinstance(m, slice) else m
    for col in ("strangle", "put", "call"):
        r = df[col].where(m, 0.0)
        g = df[m]
        print(f"  {name:12s} {col:8s} {trades(g, col)}  | book {stats(r)} | IS {stats(r[IS])} | OOS {stats(r[~IS])}"
              f" | active {m.mean() * 100:3.0f}%")
    # placebo: same number of random entries, 500 draws, Sharpe of the gated book vs random
    if name != "every entry":
        rng, k = np.random.default_rng(0), int(m.sum())
        sr = lambda r: r.mean() / r.std() * np.sqrt(per)
        real = sr(df.strangle.where(m, 0.0))
        null = [sr(df.strangle.where(pd.Series(np.isin(np.arange(len(df)), rng.choice(len(df), k, replace=False)), df.index), 0.0))
                for _ in range(500)]
        print(f"  {'':12s} placebo p (random {k} entries Sharpe >= gate) {np.mean(np.array(null) >= real):.3f}")
print("by IVR bucket (strangle per trade)")
for k, g in df.groupby(pd.cut(df.ivr, [-1, 20, 40, 60, 80, 101]), observed=True):
    print(f"  {str(k):12s} {trades(g)}  | IS {trades(g[g.index <= '2023-12-31']) if (g.index <= '2023-12-31').sum() > 1 else ''}"
          f" | OOS {trades(g[g.index > '2023-12-31']) if (g.index > '2023-12-31').sum() > 1 else ''}")
print("by year (strangle: every | IVR>50)")
for y, g in df.groupby(df.index.year):
    print(f"  {y}  {g.strangle.sum() * 100:+6.1f}%  {g.strangle[g.ivr > 50].sum() * 100:+6.1f}%  (n>50 {(g.ivr > 50).sum()})")
