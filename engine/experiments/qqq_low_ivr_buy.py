"""Buy QQQ when IV rank <= 10%. IVR = (VXN - 252d low) / (252d high - 252d low), the same rule as iv_rank.py.
1) forward 5/21/63-day QQQ returns after IVR <= 10 closes vs all days, non-overlapping entries, by era;
2) standalone: long QQQ for H days after each signal close (cash at 0 otherwise) vs buy & hold and vs a placebo
   with the same number of random entry days. yfinance total-return closes, QQQ 1999+, VXN 2001+.
Run: python -m engine.experiments.qqq_low_ivr_buy"""
import numpy as np
import pandas as pd
import yfinance as yf

raw = yf.download(["QQQ", "^VXN"], start="1999-01-01", auto_adjust=True, progress=False)["Close"].dropna()
px, vxn = raw["QQQ"], raw["^VXN"]
lo, hi = vxn.rolling(252).min(), vxn.rolling(252).max()
ivr = ((vxn - lo) / (hi - lo) * 100).dropna()
ivr = ivr.shift(1).iloc[1:]   # VXN settles at 16:15, after the 16:00 QQQ close: act on the prior close's IVR (buy at the next close)
px = px.reindex(ivr.index)
r1 = px.pct_change().shift(-1).fillna(0)  # signal (prior day's IVR) at close, return from next session
sig = ivr <= 10
print(f"{ivr.index[0].date()}..{ivr.index[-1].date()}  days {len(ivr)}  IVR<=10 days {sig.sum()} ({sig.mean():.0%})  "
      f"IVR now {ivr.iloc[-1]:.0f}")


def nonoverlap(mask, h):
    out, nxt = [], 0
    for i, m in enumerate(mask.values):
        if m and i >= nxt:
            out.append(i); nxt = i + h
    return out


ERAS = {"all": (2000, 2100), "02-08": (2000, 2008), "09-19": (2009, 2019), "20+": (2020, 2100)}
for h in (5, 21, 63):
    fwd = px.shift(-h) / px - 1
    for en, (y0, y1) in ERAS.items():
        yr = (ivr.index.year >= y0) & (ivr.index.year <= y1) & fwd.notna().values
        s = fwd.iloc[nonoverlap(sig & yr, h)]
        b = fwd.iloc[nonoverlap(pd.Series(yr, index=ivr.index), h)]
        t = (s.mean() - b.mean()) / np.sqrt(s.var() / len(s) + b.var() / len(b)) if len(s) > 2 else np.nan
        print(f"h {h:2d} {en:5}  IVR<=10 n {len(s):3d} mean {s.mean():+6.2%} win {(s > 0).mean():4.0%}  "
              f"all n {len(b):3d} mean {b.mean():+6.2%} win {(b > 0).mean():4.0%}  t {t:+.2f}")


def stats(r):
    eq = (1 + r).cumprod()
    dd = (eq / eq.cummax().clip(lower=1) - 1).min()
    return eq.iloc[-1] ** (252 / len(r)) - 1, r.mean() / r.std() * np.sqrt(252), dd, (r != 0).mean()


def hold(entries, h):
    on = pd.Series(0.0, index=ivr.index)
    for i in entries:
        on.iloc[i:i + h] = 1
    return on


cagr, shp, dd, _ = stats(r1)
print(f"\nbuy & hold      CAGR {cagr:6.1%} Sharpe {shp:.2f} DD {dd:6.1%}")
rng = np.random.default_rng(0)
for h in (5, 21, 63):
    idx = np.flatnonzero(sig.values)
    on = hold(idx, h)
    cagr, shp, dd, exp = stats(r1 * on)
    # placebo: same number of signal days drawn at random, same hold
    ps = [stats(r1 * hold(rng.choice(len(ivr), len(idx), replace=False), h))[1] for _ in range(200)]
    p = np.mean(np.array(ps) >= shp)
    halves = [stats((r1 * on)[m])[1] for m in (ivr.index.year <= 2012, ivr.index.year > 2012)]
    print(f"IVR<=10 hold {h:2d}  CAGR {cagr:6.1%} Sharpe {shp:.2f} DD {dd:6.1%} in market {on.mean():4.0%}  "
          f"halves Sharpe {halves[0]:.2f}/{halves[1]:.2f}  placebo median {np.median(ps):.2f} p {p:.2f}")

# 3) does the size matter: forward returns by IVR bucket, non-overlapping, vs all days, by era
print("\nIVR bucket   h   all-years mean (n, t)          02-08            09-19            20+")
for h in (21, 63):
    fwd = px.shift(-h) / px - 1
    for b0, b1 in ((0, 2), (2, 5), (5, 10), (10, 20), (20, 40), (40, 70), (70, 101)):
        cells = []
        for y0, y1 in ERAS.values():
            yr = pd.Series((ivr.index.year >= y0) & (ivr.index.year <= y1) & fwd.notna().values, index=ivr.index)
            s = fwd.iloc[nonoverlap(yr & (ivr >= b0) & (ivr < b1), h)]
            b = fwd.iloc[nonoverlap(yr, h)]
            t = (s.mean() - b.mean()) / np.sqrt(s.var() / len(s) + b.var() / len(b)) if len(s) > 2 else np.nan
            cells.append(f"{s.mean() - b.mean():+6.2%} ({len(s):3d},{t:+.1f})")
        print(f"{b0:3d}-{min(b1, 100):3d}  {h:3d}  " + "  ".join(cells))

# 4) shift test: the IVR<=10 day pattern rotated by a random offset (keeps its clustering), how often is the
# mean forward return on signal days >= the real one
print()
for h in (21, 63):
    fwd = (px.shift(-h) / px - 1).dropna()
    m = sig.reindex(fwd.index).values
    real = fwd[m].mean() - fwd.mean()
    sh = [fwd.values[np.roll(m, k)].mean() - fwd.mean() for k in rng.integers(252, len(m) - 252, 2000)]
    print(f"shift test h {h}: excess {real:+.2%}  shifted 95% band {np.percentile(sh, 2.5):+.2%}..{np.percentile(sh, 97.5):+.2%}"
          f"  p {np.mean(np.array(sh) >= real):.2f}")
