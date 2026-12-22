#!/usr/bin/env python3
"""Is the 'prior 2w -> 2w before earnings' U-shape (preearn_before_after.py: prior Q1/Q5 beat SPY +0.48/+0.39) ALPHA?
Trade: at e = t-11 (t = first bar >= earnings 8-K date) bucket the stock by PRIOR = close[e]/close[e-10]-1, hold
e -> t-1 (10 bars). Three checks:
  1. BETA: abnormal = hold - beta*SPY_hold, beta = OLS of 60 daily returns ending at e (point-in-time).
  2. CLUSTERING: t-stat with SEs clustered by entry WEEK and by entry MONTH (earnings seasons overlap).
  3. RANDOM DATES: same stocks, same filters, random entry bars with NO earnings 8-K in [e-10, e+12].
ADV>=100M at e, price floor. Events: argv[1] = JSON {ticker: [YYYY-MM-DD, ...]}.
Run: deck-stack exec backend -- python -u preearn_prior_alpha.py <events.json>"""
import os, sys, json
sys.path.insert(0, "/app")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np, pandas as pd
from seq_fundamental_study import load_candles, MIN_BARS, _chunk
from core.models import Candle

K, BETA_N, LIQ, PRICE_FLOOR, NQ, RAND_PER_EVENT = 10, 60, 100e6, 5.0, 5, 2
rng = np.random.default_rng(7)


def trade(close, spy, e):
    """(prior, hold, spy_hold, beta) for entry bar e, or None."""
    if e - BETA_N < 0 or e - K < 0 or e + K >= len(close):
        return None
    w = close[e - BETA_N:e + 1]
    sw = spy[e - BETA_N:e + 1]
    p, s = close[[e - K, e, e + K]], spy[[e, e + K]]
    if not (np.all(np.isfinite(w)) and np.all(w > 0) and np.all(np.isfinite(sw)) and np.all(np.isfinite(p))):
        return None
    r, rs = np.diff(w) / w[:-1], np.diff(sw) / sw[:-1]
    v = rs.var()
    if v <= 0:
        return None
    return p[1] / p[0] - 1, p[2] / p[1] - 1, s[1] / s[0] - 1, np.cov(r, rs, ddof=0)[0, 1] / v


def clustered_t(x, groups):
    """t of mean(x) with cluster-robust SE (sum of demeaned residuals per cluster)."""
    u = x - x.mean()
    g = pd.Series(u).groupby(groups).sum().values
    G = len(g)
    se = np.sqrt((g ** 2).sum() * G / max(G - 1, 1)) / len(x)
    return x.mean() / se


def report(name, rows):
    a = pd.DataFrame(rows, columns=["date", "prior", "hold", "spy", "beta"])
    a["ex"] = a.hold - a.spy
    a["abn"] = a.hold - a.beta * a.spy
    a["wk"] = a.date.dt.to_period("W").astype(str)
    a["mo"] = a.date.dt.to_period("M").astype(str)
    a["q"] = pd.qcut(a.prior, NQ, labels=[f"Q{i+1}" for i in range(NQ)]).astype(str)
    print(f"\n=== {name}  n={len(a)}  ({a.date.dt.year.min()}-{a.date.dt.year.max()})  prior 2w -> hold 2w, %"
          f"\n  {'bucket':9}{'n':>6}{'prior':>7}{'beta':>6}{'hold':>7}{'exSPY':>7}{'abn':>7}{'t_iid':>7}{'t_week':>7}{'t_month':>8}")
    out = {}
    for lab, m in [("ALL", a.q == a.q), ("UP", a.prior > 0), ("DOWN", a.prior <= 0)] + \
                  [(f"Q{i+1}", a.q == f"Q{i+1}") for i in range(NQ)] + [("Q1+Q5", a.q.isin(["Q1", "Q5"]))]:
        s = a[m]
        x = s.abn.values
        c = dict(n=len(s), prior=s.prior.mean() * 100, beta=s.beta.mean(), hold=s.hold.mean() * 100,
                 ex=s.ex.mean() * 100, abn=x.mean() * 100, t_iid=x.mean() / (x.std(ddof=1) / np.sqrt(len(x))),
                 t_week=clustered_t(x, s.wk.values), t_month=clustered_t(x, s.mo.values))
        out[lab] = {k: round(float(v), 3) for k, v in c.items()}
        print(f"  {lab:9}{c['n']:>6}{c['prior']:>7.2f}{c['beta']:>6.2f}{c['hold']:>7.2f}{c['ex']:>7.3f}{c['abn']:>7.3f}"
              f"{c['t_iid']:>7.2f}{c['t_week']:>7.2f}{c['t_month']:>8.2f}")
    # spread vs the middle: is the U itself (not market level) there after beta?
    mid, ext = a[a.q.isin(["Q2", "Q3", "Q4"])], a[a.q.isin(["Q1", "Q5"])]
    print(f"  extremes - middle abn: {(ext.abn.mean() - mid.abn.mean())*100:+.3f}%")
    print("  by year abn %: Q1 | Q5 | Q2-4")
    for y, g in a.groupby(a.date.dt.year):
        print(f"   {y}  {g[g.q == 'Q1'].abn.mean()*100:+.2f} | {g[g.q == 'Q5'].abn.mean()*100:+.2f} | "
              f"{g[g.q.isin(['Q2', 'Q3', 'Q4'])].abn.mean()*100:+.2f}")
    return out


def main():
    edates = json.load(open(sys.argv[1]))
    spy = pd.DataFrame(list(Candle.objects.filter(ticker="SPY", interval="1d").values_list("date", "close")),
                       columns=["d", "c"])
    spy_c = spy.assign(d=pd.to_datetime(spy["d"])).set_index("d")["c"].astype(float).sort_index()
    ev, rnd = [], []
    for ch in _chunk(sorted(edates), 40):
        for tk, sdf in load_candles(ch).items():
            if len(sdf) < MIN_BARS:
                continue
            close = sdf["Close"].values.astype(float)
            dvol20 = pd.Series(close * sdf["Volume"].values).rolling(20, min_periods=10).mean().values
            spy_al = spy_c.reindex(sdf.index).ffill().values
            ts = np.searchsorted(sdf.index.values, np.array(edates[tk], dtype="datetime64[ns]"), side="left")
            ok = lambda e: close[e] >= PRICE_FLOOR and dvol20[e] >= LIQ
            n_ev = 0
            for t in ts:
                e = int(t) - K - 1
                if t >= len(close):                # 8-K after the last bar: t-1 is not the pre-print close
                    continue
                if e >= 0 and ok(e) and (r := trade(close, spy_al, e)):
                    ev.append((sdf.index[e], *r))
                    n_ev += 1
            # random entries with no earnings in [e-K, e+K+2]
            bad = np.zeros(len(close) + 2 * K + 4, bool)
            for t in ts:
                bad[max(int(t) - K - 2, 0):int(t) + K + 1] = True
            cand = np.flatnonzero(~bad[:len(close)])
            cand = cand[(cand >= BETA_N) & (cand + K < len(close))]
            for e in rng.choice(cand, min(len(cand), RAND_PER_EVENT * n_ev), replace=False) if n_ev else []:
                if ok(e) and (r := trade(close, spy_al, int(e))):
                    rnd.append((sdf.index[e], *r))
    out = {"EARNINGS": report("EARNINGS (entry t-11)", ev), "RANDOM": report("RANDOM no-earnings dates", rnd)}
    print("\nJSON " + json.dumps(out))


if __name__ == "__main__":
    main()
