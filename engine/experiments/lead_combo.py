"""Post-hoc combo of the two news leads (both picked after seeing their OOS): Investing.com first-mention long
(inv_check, all/63) + ATM-offering 8-K short (atm_short, small/21, borrow 20%/yr on the short book). 50/50 daily
rebalance, 2024+ (both books live); leverage 1-3x with 6%/yr margin. Not a fresh test: a ceiling, not evidence.
  deck-stack exec backend -- python -m engine.experiments.lead_combo"""
import contextlib, io
import pandas as pd
from engine.metrics import stats

with contextlib.redirect_stdout(io.StringIO()):
    from engine.experiments import inv_check, atm_short
a, s = inv_check.r, atm_short.r - .20 / 252
x = pd.concat([a, s], axis=1, keys=["inv", "atm"]).fillna(0)
x0 = x.index[x.index < "2024"][-1]                       # equity from the 2023 close so the first 2024 return counts
x = x["2024":]
print("daily corr", round(x.corr().iloc[0, 1], 2))
for name, r in (("inv", x.inv), ("atm", x.atm), ("50/50", x.mean(axis=1))):
    for lv in (1, 2, 3):
        st = stats(pd.concat([pd.Series([1.0], [x0]), (1 + lv * r - (lv - 1) * .06 / 252).cumprod()]))
        print(f"{name:6} {lv}x CAGR {st['cagr']:+.1%} Sharpe {st['sharpe']:.2f} DD {st['max_dd']:+.1%}")
