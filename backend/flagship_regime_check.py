#!/usr/bin/env python3
"""Three robustness checks on the deployed flagship trace (flagship_history.json):
  1. alpha vs IWM (small caps) and vs SPY + IWM together, instead of SPY alone
  2. regime features at formation for weak vs good months (sector-rank turnover, top-sector accel, gold, credit, rates, small-cap trend)
  3. dependence on the best months: total / Sharpe with the top 1, 3, 5, 10 months removed
Run: deck-stack exec backend -- python -u flagship_regime_check.py"""
import os, json
import numpy as np, pandas as pd

d = json.load(open("/app/.data/studies/flagship_history.json"))
net = pd.Series(dict(d["monthly_net"])); net.index = pd.to_datetime(net.index)
M = {pd.Timestamp(x["date"]): x for x in d["months"]}


def comp(x): return float((1 + x).prod() - 1)
def sh(x): return float(x.mean() / x.std() * 12 ** .5)


def ols(y, X):
    X = np.column_stack([np.ones(len(y))] + [np.asarray(c, float) for c in X])
    b, *_ = np.linalg.lstsq(X, np.asarray(y, float), rcond=None)
    res = y - X @ b
    return b, res, 1 - res.var() / y.var()


if __name__ == "__main__":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
    import django; django.setup()
    from compute_news_effect import load_candles
    c = pd.DataFrame({t: x["Close"] for t, x in load_candles(["SPY", "IWM", "TLT", "IEF", "HYG", "GLD"]).items()}).sort_index()
    c.index = pd.to_datetime(c.index); c = c.astype(float)
    me = c.resample("ME").last()
    fwd = (me.shift(-1) / me - 1).reindex(net.index)        # holding-month return of each benchmark (formation -> next month end)

    # 1. alpha vs IWM
    df = pd.DataFrame({"f": net, "spy": fwd.SPY, "iwm": fwd.IWM}).dropna()
    print(f"=== 1. benchmark: {df.index[0].date()} to {df.index[-1].date()}, {len(df)} months ===")
    print(f"flagship {comp(df.f):+.0%} | SPY {comp(df.spy):+.0%} | IWM {comp(df.iwm):+.0%}")
    for lab, X in (("SPY", [df.spy]), ("IWM", [df.iwm]), ("SPY + IWM", [df.spy, df.iwm])):
        b, res, r2 = ols(df.f.values, X)
        a = pd.Series(res + b[0], index=df.index)
        h = len(a) // 2
        print(f"vs {lab:10} beta {' / '.join(f'{x:.2f}' for x in b[1:]):11} R^2 {r2:.2f}  alpha {b[0]:+.2%}/mo  hedged {comp(a):+.0%} Sh {sh(a):.2f}"
              f"  halves {comp(a[:h]):+.0%} / {comp(a[h:]):+.0%}")

    # 2. regime features at formation
    rows = []
    prev = None
    for dt, x in sorted(M.items()):
        top = {s["sector"] for s in x.get("top_sectors", [])}
        acc = [s["accel"] for s in x.get("top_sectors", []) if s.get("accel") is not None]
        rows.append(dict(date=dt, turnover=(len(top - prev) / max(len(top), 1)) if prev is not None else np.nan,
                         top_accel=np.mean(acc) if acc else np.nan, n_skip=len(x.get("skipped") or []), n_picks=len(x["picks"])))
        prev = top
    R = pd.DataFrame(rows).set_index("date")
    R["gld_3m"] = (me.GLD.pct_change(3)).reindex(R.index)                       # no UUP candles: gold as a (inverse) dollar proxy
    R["hyg_vs_ief_3m"] = (me.HYG.pct_change(3) - me.IEF.pct_change(3)).reindex(R.index)   # credit risk appetite
    R["tlt_3m"] = (me.TLT.pct_change(3)).reindex(R.index)
    R["iwm_3m"] = (me.IWM.pct_change(3)).reindex(R.index)
    R["iwm_vs_spy_3m"] = (me.IWM.pct_change(3) - me.SPY.pct_change(3)).reindex(R.index)
    R["f"] = net.reindex(R.index)
    R = R.dropna(subset=["f"])
    print(f"\n=== 2. regime at formation: rank correlation with the next month, and weak vs good months ===")
    q = R.f.rank(pct=True)
    print(f"{'feature':16}{'IC':>7}{'worst 3rd':>11}{'best 3rd':>10}   next-month return by feature tercile (low / mid / high)")
    for k in ("turnover", "top_accel", "n_picks", "gld_3m", "hyg_vs_ief_3m", "tlt_3m", "iwm_3m", "iwm_vs_spy_3m"):
        s = R[k].dropna(); f = R.f.reindex(s.index)
        t = pd.qcut(s.rank(method="first"), 3, labels=False)
        by = " / ".join(f"{f[t == i].mean():+.1%}" for i in range(3))
        print(f"{k:16}{s.rank().corr(f.rank()):>+7.2f}{R.loc[q <= 1 / 3, k].mean():>11.3f}{R.loc[q > 2 / 3, k].mean():>10.3f}   {by}")
    Y = R.assign(y=R.index.year).groupby("y")
    print("\nby formation year: return, avg turnover, avg top accel, GLD 3m, HYG-IEF 3m, TLT 3m, IWM-SPY 3m")
    for y, g in Y:
        print(f"  {y}  {comp(g.f):+6.0%}  {g.turnover.mean():5.2f}  {g.top_accel.mean():+6.2f}  {g.gld_3m.mean():+6.1%}  {g.hyg_vs_ief_3m.mean():+6.1%}  {g.tlt_3m.mean():+6.1%}  {g.iwm_vs_spy_3m.mean():+6.1%}")

    # 3. best-month dependence
    print(f"\n=== 3. without the best months ===")
    s = net.sort_values(ascending=False)
    print("best months:", ", ".join(f"{i.strftime('%Y-%m')} {v:+.0%}" for i, v in s.head(10).items()))
    for k in (0, 1, 3, 5, 10):
        x = net.drop(s.index[:k])
        print(f"drop top {k:2}: total {comp(x):+8.0%}  CAGR {(1 + comp(x)) ** (12 / len(x)) - 1:+6.1%}  Sharpe {sh(x):.2f}")
    for k in (5, 10):   # same cut on SPY and IWM for fairness
        for b in ("SPY", "IWM"):
            x = fwd[b].dropna(); x = x.drop(x.sort_values(ascending=False).index[:k])
            print(f"  {b} drop top {k:2}: total {comp(x):+6.0%}  CAGR {(1 + comp(x)) ** (12 / len(x)) - 1:+6.1%}")
