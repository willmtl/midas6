"""Do index ETFs reverse after an extreme run-up? Several "overbought" definitions, forward 5/20/60d excess vs all days
of the same era, by 200d trend, and a standalone rule: hold the ETF, step aside (cash) H days after the signal.
Events are de-clustered (first signal per 5 sessions; for t, also non-overlapping per horizon: next event >= h sessions
later); t = excess mean / (sd / sqrt n).
  cp to backend/ then: deck-stack exec backend -- python -W ignore _ob.py"""
import numpy as np
import pandas as pd
import yfinance as yf

TICKERS = ["QQQ", "SPY", "IWM", "DIA"]
ERAS = [("1993", "2008"), ("2009", "2020"), ("2021", "2100")]


def rsi(c, n):
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn)


def signals(c):
    r = c.pct_change()
    z3 = (c / c.shift(3) - 1) / (r.rolling(60).std() * np.sqrt(3))
    return {
        "3d >6%": c / c.shift(3) - 1 > 0.06,
        "3d z>2.5": z3 > 2.5,
        "3d z>3": z3 > 3,
        "RSI2>97": rsi(c, 2) > 97,
        "RSI14>75": rsi(c, 14) > 75,
        "20dMA+6%": c / c.rolling(20).mean() - 1 > 0.06,
        "7of8 up": (r > 0).rolling(8).sum() >= 7,
        "3x>1%": (r > 0.01).rolling(3).sum() == 3,
    }


def declust(idx, gap=5):
    out = []
    for i in idx:
        if not out or i - out[-1] > gap:
            out.append(i)
    return np.array(out, dtype=int)


def stats(v, idx, base_mask, h):
    idx = declust(idx[idx + h < len(v)], h - 1)   # non-overlapping h-day windows, else t is inflated
    fwd = v[idx + h] / v[idx] - 1
    allf = v[h:] / v[:-h] - 1
    b = allf[base_mask[:-h]].mean()
    ex = fwd - b
    t = ex.mean() / (ex.std(ddof=1) / np.sqrt(len(ex))) if len(ex) > 2 else np.nan
    return len(idx), ex.mean(), t


def perf(ret):
    ret = ret.dropna()
    cagr = (1 + ret).prod() ** (252 / len(ret)) - 1
    eq = (1 + ret).cumprod()
    return cagr, ret.mean() / ret.std() * np.sqrt(252), (eq / eq.cummax().clip(lower=1) - 1).min()


for tk in TICKERS:
    c = yf.download(tk, period="max", auto_adjust=True, progress=False)["Close"].squeeze().dropna()
    v = c.values
    up200 = (c > c.rolling(200).mean()).values
    print(f"\n===== {tk} {c.index[0].date()}+  excess fwd return vs all days of era (t)")
    print(f"  {'signal':10} {'era':9} {'n':>4}  {'5d':>14} {'20d':>14} {'60d':>14}")
    for name, s in signals(c).items():
        sv = s.fillna(False).values
        for lo, hi in ERAS + [("1993", "2100")]:
            em = (c.index >= lo) & (c.index < str(int(hi) + 1) if hi != "2100" else c.index >= lo)
            idx = declust(np.where(sv & em)[0])
            if len(idx) < 3:
                continue
            cells = []
            for h in (5, 20, 60):
                n, m, t = stats(v, idx, em, h)
                cells.append(f"{m:+6.2%} ({t:+4.1f})")
            era = f"{lo}-{hi[2:]}" if hi != "2100" else f"{lo}+"
            print(f"  {name:10} {era:9} {len(idx):4d}  " + " ".join(cells))
        # trend split, full history, 20d
        idx = declust(np.where(sv)[0])
        for lab, msk in (("above200", up200), ("below200", ~up200)):
            k = idx[msk[idx]]
            if len(k) > 2:
                n, m, t = stats(v, k, msk, 20)
                print(f"  {'':10} {lab:9} {n:4d}  20d vs same-trend days {m:+6.2%} ({t:+4.1f})")
    # standalone: step aside H days after each signal (signal known at close, out from next day)
    r = c.pct_change()
    bh = perf(r[c.index >= "2000"])
    print(f"  step-aside (2000+), B&H CAGR {bh[0]:.1%} Sharpe {bh[1]:.2f} DD {bh[2]:.1%}")
    for name in ("3d z>2.5", "RSI2>97", "20dMA+6%", "3x>1%"):
        s = signals(c)[name].fillna(False)
        for H in (5, 20):
            out = s.astype(int).rolling(H, min_periods=1).max().shift(1).fillna(0).astype(bool)
            p = perf(r.where(~out, 0.0)[c.index >= "2000"])
            p21 = perf(r.where(~out, 0.0)[c.index >= "2021"])
            b21 = perf(r[c.index >= "2021"])
            print(f"    {name:9} H{H:<2}: {p[0]:.1%} / {p[1]:.2f} / {p[2]:.1%}  out {out[c.index >= '2000'].mean():.0%}"
                  f" | 2021+ {p21[0]:.1%} / {p21[1]:.2f} vs B&H {b21[0]:.1%} / {b21[1]:.2f}")
