"""Weekend theta on SPY and QQQ (Jones & Shemesh 2018: option returns are lowest over the weekend): sell an ATM straddle /
0.20d strangle at one close and buy the same contracts back at the next session's close, by entry weekday (Fri = over the
weekend; any gap > 1 calendar day counts as 'weekend'). Expiration nearest 7 or 30 DTE. Three P&Ls per trade in % of
spot: mid to mid, mid to mid delta-hedged (short the legs' BS delta in shares at entry), and quotes (sell at the bid, buy
back at the ask) delta-hedged. Columns all | IS <= 2023 | OOS 2024+ (n mean t win).
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/weekend_theta.py"""
import dataclasses, numpy as np, pandas as pd
from engine.backtest import Backtest, pick
from engine.config import Config

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')


def stats(x):
    x = pd.Series(x, dtype=float)
    return f"{len(x):4d} {x.mean():+.3f} t {x.mean() / x.std() * np.sqrt(len(x)) if len(x) > 1 else 0:+.1f} win {(x > 0).mean() * 100:3.0f}%"


rows = []
for tk in ('SPY', 'QQQ'):
    t = bt.t[tk]; S = t.close; sess = [d for d in bt.sessions if d in S.index]
    for d, n in zip(sess, sess[1:]):
        if d in t.splits or n in t.splits:
            continue
        for dte in (7, 30):
            for delta, name in ((0.50, 'straddle'), (0.20, 'strangle')):
                legs = [pick(t.surface(d, r, bt.rate[d]), delta, dte, (delta - 0.1, delta + 0.1), bt.cfg.costs) for r in 'PC']
                if any(l is None for l in legs) or legs[0].expiration != legs[1].expiration or legs[0].expiration <= n:
                    continue
                q = [t.quote(n, r, l.strike, l.expiration) for r, l in zip('PC', legs)]
                if any(x is None or x[1] <= 0 for x in q):
                    continue
                mid0 = sum((l.bid + l.ask) / 2 for l in legs); mid1 = sum((b + a) / 2 for b, a in q)
                hedge = -sum(l.delta for l in legs) * (S[n] - S[d])     # short options + long their delta in shares
                rows.append(dict(tk=tk, dte=dte, kind=name, d=d, wd=d.day_name()[:3], wkend=(n - d).days > 1,
                                 mid=(mid0 - mid1) / S[d] * 100, hedged=(mid0 - mid1 + hedge) / S[d] * 100,
                                 quotes=(sum(l.bid for l in legs) - sum(a for _, a in q) + hedge) / S[d] * 100,
                                 prem=(mid0 - mid1 + hedge) / mid0 * 100))
r = pd.DataFrame(rows)
for (tk, dte, kind), g in r.groupby(['tk', 'dte', 'kind']):
    print(f"\n=== {tk} {kind} ~{dte} DTE: short 1 session, % of spot (hedged % of premium in brackets)")
    for lab, q in [('gap>1d', g[g.wkend]), ('gap=1d', g[~g.wkend])] + [(w, g[(g.wd == w) & ~g.wkend]) for w in ('Mon', 'Tue', 'Wed', 'Thu', 'Fri')]:
        print(f"  {lab:6s} mid {stats(q.mid)} | hedged {stats(q.hedged)} ({q.prem.mean():+.1f}%) | quotes {stats(q.quotes)} | "
              f"IS {stats(q[q.d.dt.year <= 2023].quotes)} | OOS {stats(q[q.d.dt.year >= 2024].quotes)}")
w = r[r.wkend]
print("\nWeekend-only short at quotes (hedged), %/yr of spot at 1x notional (~52 trades/yr):")
print(w.groupby(['tk', 'dte', 'kind']).quotes.mean().mul(52).round(2).to_string())
print("T-bill:", f"{bt.rate[bt.sessions[0]:].mean() * 100:.2f}%/yr")
