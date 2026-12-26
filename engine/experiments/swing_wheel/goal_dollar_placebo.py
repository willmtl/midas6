"""Is the dollar rule (goal_dollar.md: BTC legs x0 / x0.5 while UUP 63d > +2%) a coincidence? (user 2026-12-26: "could be a
coincidence"). Placebo: the same on/off mask shifted circularly by a random offset (>= 126 days from the real one), so the share of
days and the length of the streaks stay the same but the link to the dollar is gone. Main weights fixed (no refit), so the real rule
and the placebos get the same treatment. Reports where the real rule ranks among 200 placebos on full / IS / OOS Sharpe, ex best 10
Sharpe and max DD, and P(placebo beats the real rule on all of full Sharpe, OOS Sharpe and ex10).
Usage: python -W ignore engine/experiments/swing_wheel/goal_dollar_placebo.py > engine/reports/goal_dollar_placebo.txt"""
src = open('engine/experiments/swing_wheel/goal_dollar.py').read()
exec(src[:src.index('print("\\n== 1.')])

dd = lambda e: (np.cumprod(1 + e + bv) / np.maximum.accumulate(np.cumprod(1 + e + bv)) - 1).min()
stat = lambda e: np.r_[np.array(st(e))[[1, 3, 5, 6]], dd(e)]                     # full, IS, OOS Sharpe, ex10 Sharpe, DD
import time; t0 = time.time()
print(f"main (fixed weights): full / IS / OOS Sharpe, ex10, DD {np.round(stat(e0), 3)}")
rng = np.random.default_rng(0)
g = c63 > .02
offs = rng.integers(126, len(ix) - 126, 200)
for m in (0, .5):
    real = stat(evp(W6, Gv, legs(g, m)))
    P = np.array([stat(evp(W6, Gv, legs(np.roll(g, k), m))) for k in offs]); print(f"  ({time.time() - t0:.0f}s)", flush=True)
    rank = (P >= real).mean(0)
    allb = ((P[:, 0] >= real[0]) & (P[:, 2] >= real[2]) & (P[:, 3] >= real[3])).mean()
    print(f"\nBTC legs x{m} while UUP 63d > +2%: real {np.round(real, 3)}")
    print(f"  placebo median {np.round(np.median(P, 0), 3)}, 90th pct {np.round(np.quantile(P, .9, 0), 3)}")
    print(f"  share of placebos >= real: full Sharpe {rank[0]:.1%}, IS {rank[1]:.1%}, OOS {rank[2]:.1%}, ex10 {rank[3]:.1%}, DD {rank[4]:.1%}")
    print(f"  placebos beating real on full Sharpe, OOS Sharpe and ex10 together: {allb:.1%}")
    print(f"  placebos beating main on full Sharpe, OOS Sharpe and ex10 together: "
          f"{((P[:, 0] >= stat(e0)[0]) & (P[:, 2] >= stat(e0)[2]) & (P[:, 3] >= stat(e0)[3])).mean():.1%}")
