"""ATM-offering 8-K short (buyback_8k phrase "at-the-market offering", side -1, small $1-10M dollar volume, hold 21):
lead found in the 8-K phrase batch after seeing 2021+, so this is a cost / robustness check, not a fresh test.
By-year returns, and borrow from today's IBKR short-stock file for events in the last 120 days (no fee history):
median fee charged on full exposure (an upper bound), plus the share with no shares to borrow.
  deck-stack exec backend -- python -m engine.experiments.atm_short"""
import contextlib, io
import pandas as pd
from engine.metrics import stats
from engine.experiments import buyback_8k
from engine.experiments.auditor_scan import ibkr_borrow

with contextlib.redirect_stdout(io.StringIO()):
    b, spy, e = buyback_8k.main(-1, '"at-the-market offering"')
r = b[("small", 21)]
eqb = lambda z: pd.concat([pd.Series(1.0, [z.index[0] - pd.Timedelta(days=1)]), (1 + z).cumprod()])   # base 1.0 before day one: keep its return and DD
print("by year:", (1 + r).groupby(r.index.year).prod().sub(1).round(3).to_dict())
y = e[(e.dvol <= 1e7) & (e.filed >= pd.Timestamp.today() - pd.Timedelta(days=120))]
f = ibkr_borrow().set_index("ticker").reindex(y.ticker)
print(f"recent small events {len(y)}: on IBKR list {f.fee.notna().mean():.0%}, fee median {f.fee.median():.1f}%/yr,"
      f" >50% {(f.fee > 50).mean():.0%}, 0 shares available {(f.available.fillna(0) == 0).mean():.0%}")
for fee in (f.fee.median(), 20, 50):
    x = r - fee / 100 / 252
    for k, sl in (("2017-20", slice("2017", "2020")), ("2021+", slice("2021", None))):
        s = stats(eqb(x[sl]))
        print(f"fee {fee:.0f}% {k}: CAGR {s['cagr']:+.1%} Sharpe {s['sharpe']:.2f} DD {s['max_dd']:+.0%}")
x = 2 * (r - f.fee.median() / 100 / 252)                   # 2x short, borrow fee on both units
print("2x by year:", (1 + x).groupby(x.index.year).prod().sub(1).round(2).to_dict())
for k, sl in (("2017-20", slice("2017", "2020")), ("2021+", slice("2021", None))):
    s = stats(eqb(x[sl]))
    print(f"2x {k}: CAGR {s['cagr']:+.1%} Sharpe {s['sharpe']:.2f} DD {s['max_dd']:+.0%}")
