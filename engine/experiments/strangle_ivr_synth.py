"""Synthetic 45 DTE 0.16d short strangle by IV rank, long history (tasty "sell high IVR" vs our 2020+ chain result).

Chains (2020+) said IVR < 30 beats IVR > 50 on SPY/IWM/QQQ. Check eras with a Black-Scholes strangle priced at the
vol index (VIX/VXN/RVX, no skew), entered every 21 sessions, held 31 sessions (~45 calendar days) to expiry.
Return = (credit - payoff) / spot. Prices are total-return adjusted (yfinance). Skew-free pricing understates put credit,
so levels are off; the IVR bucket comparison is the point.
"""
import numpy as np
import pandas as pd
import yfinance as yf
from statistics import NormalDist

norm = NormalDist()

PAIRS = {"SPY": "^VIX", "QQQ": "^VXN"}  # ^RVX is gone from Yahoo
ERAS = {"93-08": (1993, 2008), "09-19": (2009, 2019), "20-26": (2020, 2026)}
T, D = 45 / 365, 0.16

raw = yf.download(list(PAIRS) + list(PAIRS.values()), start="1993-01-01", auto_adjust=True, progress=False)["Close"]
for tk, vx in PAIRS.items():
    df = raw[[tk, vx]].dropna()
    s, iv = df[tk], df[vx] / 100
    ivr = (df[vx] - df[vx].rolling(252).min()) / (df[vx].rolling(252).max() - df[vx].rolling(252).min()) * 100
    rows = []
    for i in range(252, len(df) - 31, 21):
        S, v = s.iloc[i], iv.iloc[i]
        sd = v * np.sqrt(T)
        kp, kc = S * np.exp(norm.inv_cdf(D) * sd + sd * sd / 2), S * np.exp(-norm.inv_cdf(D) * sd + sd * sd / 2)
        bs = lambda k, cp: cp * (S * norm.cdf(cp * (np.log(S / k) / sd + sd / 2)) - k * norm.cdf(cp * (np.log(S / k) / sd - sd / 2)))
        credit = bs(kp, -1) + bs(kc, 1)
        ST = s.iloc[i + 31]
        rows.append(dict(i=i, d=df.index[i], ivr=ivr.iloc[i], ret=(credit - max(kp - ST, 0) - max(ST - kc, 0)) / S))
    r = pd.DataFrame(rows)
    # 31-session holds entered every 21 sessions overlap: effective n capped at the non-overlapping 31-session windows spanned
    ne = lambda x: min(len(x), max((r.i[x.index].max() - r.i[x.index].min() + 31) / 31, 1))
    print(f"\n{tk} ({vx}) {r.d.iloc[0]:%Y}-{r.d.iloc[-1]:%Y}, n {len(r)}: mean return per trade % [t] by IVR bucket and era")
    for era, (a, b) in ERAS.items():
        e = r[(r.d.dt.year >= a) & (r.d.dt.year <= b)]
        if len(e) < 20:
            continue
        cells = []
        for name, m in [("all", e.ivr >= 0), ("<30", e.ivr < 30), ("30-50", (e.ivr >= 30) & (e.ivr <= 50)), (">50", e.ivr > 50)]:
            x = e.ret[m]
            cells.append(f"{name} {100 * x.mean():+.2f} [{x.mean() / x.std() * np.sqrt(ne(x)) if len(x) else np.nan:+.1f}] n{len(x)}")
        lo, hi = e.ret[e.ivr < 30], e.ret[e.ivr > 50]
        diff_t = (lo.mean() - hi.mean()) / np.sqrt(lo.var() / ne(lo) + hi.var() / ne(hi))
        print(f"  {era}: " + " | ".join(cells) + f" | <30 minus >50 t {diff_t:+.1f}")
