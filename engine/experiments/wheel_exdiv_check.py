"""Ex-dividend part of wheel_gated_put_check alone (its first run found no ex-dates: adj_close is split-adjusted only).
Does the close-surface 'ATM put IV > call IV' gate just flag weeks with a QQQ ex-date before expiry, and does the gated
put's edge come from those weeks?"""
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.wheel_gated_put_check import IVS, S, sess, HN, gate, TR, chain

exd = pd.DatetimeIndex(pd.to_datetime(data.dividends('QQQ').ex_dividend_date))
xin = pd.Series([((exd > d) & (exd <= d + pd.Timedelta(days=9))).any() for d in sess], sess)
gt = IVS.atm > 0
print(f"ex-dates in sample {exd.intersection(sess).size} | sessions with one within 9 days {xin.mean():.0%}")
print(f"gate rate: ex-date week {gt[xin].mean():.0%} (n {xin.sum()}) vs other {gt[~xin].mean():.0%} | ATM gap "
      f"{IVS.atm[xin].mean() * 100:+.2f} vs {IVS.atm[~xin].mean() * 100:+.2f} pts")
tr = TR['short put 0.20', 7]
a = pd.Series({d: p / S[d] * 100 for d, _, p in chain(tr, gate(0))})
x = xin.reindex(a.index).values
print(f"gated put per trade: ex-date week {a[x].mean():+.3f}% n {x.sum()} | other {a[~x].mean():+.3f}% n {(~x).sum()}")
print(f"held-no-call gate days that are ex-date weeks {xin[gate(0)].mean():.0%}")
