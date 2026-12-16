"""Daily mark-to-market check of wheel_overlay_grid's best variants: the grid books each structure's P&L only at expiry,
which hides losses inside a 30-day trade from the max drawdown. Here every leg is marked at the mid of each session's
close (last mark carried when not quoted), entered at ask/bid and settled at intrinsic as in the grid, and the daily
change in value is added to the final wheel's daily return (k structures per 100 shares of equity at entry). Edge =
CAGR points vs the final wheel at the constant leverage with the same max drawdown, on all, IS <= 2023 and OOS 2024+."""
import numpy as np
import pandas as pd
from engine.backtest import pick
from engine.experiments.wheel import stats
from engine.experiments.wheel_overlay_grid import (bt, sess, t, S, STRUCT, TR, SIT, GATE, EQ, E0, IS, OOS, chain, frontier, df,
                                                    overlay)

FR = {'all': frontier(slice(None)), 'is': frontier(IS), 'oos': frontier(OOS)}
edge = lambda v, per: (stats(v)['cagr'] - np.interp(-stats(v)['max_dd'], *FR[per])) * 100
fs = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f}/{s['sharpe']:.2f}/{s['max_dd'] * 100:6.2f}")(stats(v))


def mark(d, r, k, x):
    s = t.surface(d, r, bt.rate.get(d, 0))
    q = s[(s.strike == k) & (s.expiration == x)] if s is not None else []
    return (q.bid.iloc[0] + q.ask.iloc[0]) / 2 if len(q) else np.nan


def mtm(legs, dte, sp, k):
    ret = E0.pct_change().fillna(0)
    for d, xs, _ in sp:
        q = [pick(t.surface(d, r, bt.rate.get(d, 0)), de, dte, (max(de - 0.05, 0.01), de + 0.05), bt.cfg.costs) for r, de, n in legs]
        v0 = sum(n * (o.ask if n > 0 else o.bid) for (_, _, n), o in zip(legs, q))
        last = [o.ask if n > 0 else o.bid for (_, _, n), o in zip(legs, q)]
        size = k * E0[d] / S[d]
        for day in sess[(sess > d) & (sess <= xs)]:
            for j, ((r, _, n), o) in enumerate(zip(legs, q)):
                m = (max(S[day] - o.strike, 0) if r == 'C' else max(o.strike - S[day], 0)) if day == xs else mark(day, r, o.strike, o.expiration)
                last[j] = m if np.isfinite(m) else last[j]
            v = sum(n * m for (_, _, n), m in zip(legs, last))
            ret[day] += size * (v - v0) / E0[sess[sess.get_loc(day) - 1]]
            v0 = v
    return E0.iloc[0] * (1 + ret).cumprod()


if __name__ == "__main__":
    top = df.sort_values('edge', ascending=False).drop_duplicates(['struct', 'dte', 'sit']).head(15)
    print("variant | expiry-booked all edge | daily-marked: all cagr/sharpe/dd edge | IS edge | OOS edge")
    for _, r in top.iterrows():
        sp = chain(TR[r.struct, r.dte], SIT[r.sit] & GATE[r.gate])
        v = mtm(STRUCT[r.struct], r.dte, sp, r.k)
        print(f"  {r.struct} {r.dte}d | {r.sit} | {r.gate} x{r.k} n {len(sp)}: booked {r.edge:+.2f} | marked {fs(v)} {edge(v, 'all'):+.2f} | "
              f"IS {edge(v[IS], 'is'):+.2f} | OOS {edge(v[OOS], 'oos'):+.2f}", flush=True)
