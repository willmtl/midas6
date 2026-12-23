"""Bull call spread as a sleeve next to the live stack + pullback10 swing sleeve (stack_sleeve_shells.py base), goal
Sharpe 3 (user, 2026-12-22). The sleeve is its own account: each back-to-back trade of a bull_call_all variant spends
f of the sleeve's equity on the debit (long at the ask, short at the bid), is marked daily at mid and exits at bid/ask
(or intrinsic at expiry) as in bull_call_all; the rest of the sleeve is cash at 0. Blend = (1 - w) base + w sleeve,
rebalanced daily. Variants: the ungated base pair and the grid's best passing rows (engine/live/state/bull_call_cache1550/
grid.csv). full | IS 2020-23 | OOS 2024+ as CAGR / Sharpe / DD. Usage: QUOTE=15:50 python -m engine.experiments.bull_call.bull_call_sleeve"""
import numpy as np
import pandas as pd
from engine.backtest import pick
from engine.experiments.bull_call.bull_call_all import bt, sess, marks, gates, chain, cached, CACHE

src = open('engine/experiments/swing_wheel/swing_sleeve.py').read()
exec(src[:src.index('print(')])
E = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait']
sr = E.pct_change().fillna(0).reindex(sess).fillna(0)
R, N = sleeve(T[T.entry == 'pullback10'], 5); base = (1 - .3 * N) * sr + .3 * R
eq = lambda r: CAP * (1 + r).cumprod()


def sleeve_returns(tk, ld, sd, dte, ex, gate, f, M, G):
    t = bt.t[tk]; S = t.close.reindex(sess)
    tr = cached(f"tr {tk} {ld}-{sd} {dte}", lambda: None)
    A, out = 1.0, pd.Series(0.0, sess)
    for d, xd, _, _ in chain(tr, G[gate], ex):
        surf = t.surface(d, 'C', bt.rate.get(d, 0))
        lo = pick(surf, ld, dte, (ld - 0.05, ld + 0.05), bt.cfg.costs)
        so = pick(surf, sd, dte, (max(sd - 0.05, 0.01), sd + 0.05), bt.cfg.costs)
        debit, width = lo.ask - so.bid, so.strike - lo.strike
        n, prev = f * A / debit, debit
        for dd in sess[(sess >= d) & (sess <= xd)]:
            if dd == xd:                                    # exit value exactly as the grid booked it
                q = M.get(dd, {}); a, b = q.get((lo.strike, lo.expiration)), q.get((so.strike, so.expiration))
                v = a[0] - b[1] if ex != 'hold' and dd < pd.Timestamp(lo.expiration) and a and b else min(max(S[dd] - lo.strike, 0), width)
                v = debit * (1 + tr[d][ex][1]) if ex != 'hold' else v
            else:
                q = M.get(dd, {}); a, b = q.get((lo.strike, lo.expiration)), q.get((so.strike, so.expiration))
                v = (a[0] + a[1]) / 2 - (b[0] + b[1]) / 2 if a and b else prev
            pnl = n * (v - prev); out[dd] += pnl / A; A += pnl; prev = v
    return out


if __name__ == "__main__":
    grid = pd.read_csv(f"{CACHE}/grid.csv")
    big = grid[grid.n >= 20]
    ok = big[(big.IS > 0) & (big.OOS > 0) & (big.trim > 0) & (big.exc > 0)].sort_values('t', ascending=False)
    pick_rows = pd.concat([grid[(grid.gate == 'all') & (grid.exit == 'hold') & (grid.pair == '0.50/0.25') & (grid.dte == 7)],
                           ok.drop_duplicates(['tk', 'gate']).head(8),
                           grid[(grid.gate == 'ATM put IV > call IV') & (grid.exit == 'hold') & (grid.pair == '0.50/0.15') & (grid.dte == 14)]])
    MS, GS = {}, {}
    print(f"{'stack + sleeve (base)':70s} {st(eq(base))}")
    for _, r in pick_rows.iterrows():
        if r.tk not in MS:
            MS[r.tk], GS[r.tk] = marks(bt.t[r.tk]), gates(r.tk)
        ld, sd = map(float, r.pair.split('/'))
        for f in (0.1, 0.25):
            s = sleeve_returns(r.tk, ld, sd, int(r.dte), r.exit, r.gate, f, MS[r.tk], GS[r.tk])
            lbl = f"{r.tk} {r.pair} {r.dte}d {r.exit} | {r.gate} f{f:.0%}"
            print(f"{lbl:70s} {st(eq(s))}  corr {s.corr(base):+.2f}", flush=True)
            for w in (.1, .2, .3):
                print(f"{'  blend w' + f'{w:.0%}':70s} {st(eq((1 - w) * base + w * s))}", flush=True)
