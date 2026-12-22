"""GLD call-spread sleeve next to the final wheel: the session after GLD closes at a 30-session high (optionally only while a wheel
put is open), buy the ~35 DTE call nearest spot at the ask and sell the same-expiry call nearest 1.05 x spot at the bid;
close both 20 sessions later (long at the bid, short at the ask; intrinsic when unquoted). Non-overlapping. The sleeve
spends `k` x wheel equity on the debit; its P&L is booked on the exit day (shortcut: no daily marks, so the sleeve's vol
is understated; fine while it loses). IS <= 2023, OOS 2024+."""
import dataclasses
import numpy as np
import pandas as pd
from engine.backtest import Backtest, pick
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block, quote

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ', 'GLD')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
e, log = wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=208_627,
               puts=~pd.Series(earnings_block(bt.sessions), sess))
e = e.reindex(sess).ffill()
put_open = pd.Series(False, sess)
for l in log:
    if l[1] == 'sold P':
        put_open[l[0]:pd.Timestamp(l[4])] = True
g = bt.t['GLD']
S = g.close.reindex(sess)
high = (S >= S.rolling(30).max()).shift(1, fill_value=False)   # high at the prior close: the spread is bought at d's close


def leg(d, k, x):
    s = g.surface(d, 'C', bt.rate[d])
    m = s[(s.expiration == x) & (s.strike == k)] if s is not None else []
    return m.iloc[0] if len(m) else None


def trades(mask, hold=20, otm=0.05):
    out, busy = [], -1
    for i, d in enumerate(sess):
        if i <= busy or not mask.get(d, False) or i + hold >= len(sess):
            continue
        s = g.surface(d, 'C', bt.rate[d])
        if s is None:
            continue
        s = s[(s.dte - 35).abs() == (s.dte - 35).abs().min()]
        lo = s.iloc[(s.strike - S[d]).abs().argmin()]
        hi = s.iloc[(s.strike - (1 + otm) * S[d]).abs().argmin()]
        if hi.strike <= lo.strike:
            continue
        debit = lo.ask - hi.bid
        x = sess[i + hold]
        a, b = leg(x, lo.strike, lo.expiration), leg(x, hi.strike, hi.expiration)
        val = (a.bid if a is not None else max(S[x] - lo.strike, 0)) - (b.ask if b is not None else max(S[x] - hi.strike, 0))
        out.append((d, x, debit, val - debit, debit / S[d], (val - debit) / S[d]))
        busy = i + hold
    return pd.DataFrame(out, columns=['entry', 'exit', 'debit', 'pnl', 'debit%spot', 'pnl%spot'])


def sleeve(t, k):
    r = e.pct_change().fillna(0)
    for _, x in t.iterrows():
        r[x.exit] += k * x.pnl / x.debit * e[x.entry] / e[x.exit]
    return (1 + r).cumprod() * e.iloc[0]


res = {"final wheel": stats(e)}
for name, mask in (("put open", high & put_open), ("any day", high)):
    t = trades(mask)
    ret = t.pnl / t.debit
    print(f"{name}: n {len(t)}, debit {t['debit%spot'].mean():.2%} of spot, P&L {t['pnl%spot'].mean():+.2%} of spot, "
          f"return on debit {ret.mean():+.1%} t {ret.mean() / ret.std() * len(t) ** .5:.2f}, win {(ret > 0).mean():.0%}; "
          f"IS {ret[t.entry <= '2023-12-31'].mean():+.1%} n {(t.entry <= '2023-12-31').sum()}, OOS {ret[t.entry > '2023-12-31'].mean():+.1%}")
    for k in (0.01, 0.02, 0.05):
        res[f"{name} k={k}"] = stats(sleeve(t, k))
print(pd.DataFrame(res).T.round(3).to_string())
