"""VIX call spread vs QQQ put spread as a hedge for the final wheel's weekly short put, same dollar cost. On each 'sold P'
fill day f a budget of `frac` x the put credit buys either
  QQQ: put spread in the wheel put's expiry, long nearest 0.98 x short strike, short nearest 0.93 x;
  VIX: call spread in the nearest VIX expiry >= the QQQ put's expiry, long nearest lo x F, short nearest hi x F
       (F = VIX forward from put-call parity at the strike where |C - P| is smallest, no discounting).
Buy at the ask, sell at the bid, fractional spread counts. Exit at the QQQ put's expiry session close: QQQ spread at
intrinsic; VIX spread at that close's quotes (long at the bid, short at the ask), or, if the VIX expiry is on/before
that day, at intrinsic on the official settlement (tv CBOE:VRO; VIX open if missing). Contracts n ~ wheel equity on f /
(strike x 100) (lev 1, puts sold when flat). P&L overlaid as cash at exit on the wheel equity; compared with the
plain wheel at the constant leverage giving the same max DD. IS <= 2023, OOS 2024+.
  deck-stack exec backend -- python -m engine.experiments.wheel_vix_hedge"""
import dataclasses
import numpy as np
import pandas as pd
from engine import data, tv
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess, t = pd.DatetimeIndex(bt.sessions), bt.t['QQQ']
S = t.close.reindex(sess)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
lev = lambda L: wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=208_627,
                      puts=~pd.Series(earnings_block(bt.sessions), sess), lev=L)
e, log = lev(1.0)[:2]
e = e.reindex(sess).ffill()
vix = pd.concat([data.chain_eod('VIX', y) for y in range(2020, 2027)], ignore_index=True)
# vendor gap (2020-11..2021, a few later days): bid/ask 0 all day; fill traded strikes from the last trade +- median quoted half-spread
qd = vix[vix.ask > 0]
hs = ((qd.ask - qd.bid) / (qd.ask + qd.bid)).median()
gap = (vix.ask <= 0) & ~vix.date.isin(qd.date.unique()) & (vix.volume > 0) & (vix.close > 0)
vix.loc[gap, 'bid'], vix.loc[gap, 'ask'] = vix.close[gap] * (1 - hs), vix.close[gap] * (1 + hs)
print(f"VIX quote gap: {vix[gap].date.nunique()} days filled from last trade, half-spread {hs:.1%} of mid")
vix = {d: g for d, g in vix[(vix.bid >= 0) & (vix.ask > 0)].groupby('date')}
qch = {d: g for d, g in pd.concat([data.chain_eod('QQQ', y) for y in range(2020, 2027)], ignore_index=True).groupby('date')}
vopen = tv.bars('CBOE:VIX', 'D').open
vopen.index = vopen.index.normalize()
vro = tv.bars('CBOE:VRO', 'D').close           # official VIX settlement (SOQ), one bar per settlement day
vro.index = vro.index.normalize()
vopen = vro.combine_first(vopen)


def near(g, k):
    return g.iloc[(g.strike - k).abs().argmin()]


def forward(g):
    c, p = g[g.right == 'C'].set_index('strike'), g[g.right == 'P'].set_index('strike')
    j = c.index.intersection(p.index)
    if not len(j):
        return None
    df = ((c.bid + c.ask) / 2)[j] - ((p.bid + p.ask) / 2)[j]
    k = df.abs().idxmin()
    return k + df[k]


trades = []                     # (f, exit session, wheel P&L over the week, n, credit $, qqq legs, vix legs per (lo, hi))
for l in log:
    if l[1] != 'sold P':
        continue
    f, k, bid, xp = pd.Timestamp(l[0]), l[2], l[3], pd.Timestamp(l[4])
    xs = sess[np.searchsorted(sess, xp, side='right') - 1]
    if xs > sess[-1] or xs <= f or f not in qch:
        continue
    n = int(e[f] // (k * 100))
    q = qch[f]; q = q[(q.right == 'P') & (q.expiration == xp) & (q.bid > 0)]
    if q.empty:
        continue
    ql, qs = near(q, 0.98 * k), near(q, 0.93 * k)
    qcost, qpay = ql.ask - qs.bid, max(ql.strike - S[xs], 0) - max(qs.strike - S[xs], 0)
    vx = {}
    g = vix.get(f)
    if g is not None:
        ex = np.sort(g.expiration[g.expiration >= xp].unique())
        if len(ex):
            ge = g[g.expiration == ex[0]]
            F = forward(ge)
            gc = ge[(ge.right == 'C') & (ge.ask > 0)]
            for lo, hi in ((1.15, 1.6), (1.0, 1.3)):
                if F is None or gc.empty:
                    continue
                vl, vs = near(gc, lo * F), near(gc, hi * F)
                if vl.strike >= vs.strike:
                    continue
                cost = vl.ask - vs.bid
                if ex[0] <= xs:
                    v = vopen.get(pd.Timestamp(ex[0]))
                    pay = None if v is None else max(v - vl.strike, 0) - max(v - vs.strike, 0)
                else:
                    h = vix.get(xs)
                    m = lambda x: h[(h.right == 'C') & (h.expiration == ex[0]) & (h.strike == x.strike)] if h is not None else []
                    a, b = m(vl), m(vs)
                    pay = a.bid.iloc[0] - b.ask.iloc[0] if len(a) and len(b) else None
                if pay is not None and cost > 0:
                    vx[(lo, hi)] = (cost, pay)
    trades.append((f, xs, e[xs] - e[f], n, bid * 100 * n, (qcost, qpay), vx))
T = pd.DataFrame(trades, columns=['f', 'xs', 'wpnl', 'n', 'credit', 'q', 'v'])


def pnl(kind, frac):
    """$ hedge P&L per trade (NaN where the hedge has no quote)."""
    out = []
    for r in T.itertuples():
        c, p = r.q if kind == 'QQQ' else r.v.get(kind, (np.nan, np.nan))
        out.append(frac * r.credit / (c * 100) * (p - c) * 100 if c > 0 else np.nan)
    return pd.Series(out, T.index)


def overlay(p):
    f = pd.Series(1.0, sess)
    for r, x in zip(T.itertuples(), p.fillna(0)):
        f[r.xs:] *= 1 + x / e[r.xs]
    return e * f


if __name__ == "__main__":
    fs = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
    grid = {L: stats(lev(L)[0].reindex(sess).ffill()) for L in np.round(np.arange(0.5, 2.01, 0.1), 2)}
    dds, cg = np.array([-grid[L]['max_dd'] for L in grid]), np.array([grid[L]['cagr'] for L in grid])
    o = np.argsort(dds); dds, cg = dds[o], cg[o]   # np.interp needs ascending x
    print("leverage frontier: " + "  ".join(f"{L} {grid[L]['cagr'] * 100:.2f}/{grid[L]['max_dd'] * 100:.2f}" for L in grid))
    print(f"put sales {len(T)}, with VIX 1.15/1.6 quote {sum((1.15, 1.6) in v for v in T.v)}, 1.0/1.3 {sum((1.0, 1.3) in v for v in T.v)}")
    print(f"base wheel [all | IS | OOS] {fs(e)} | {fs(e[IS])} | {fs(e[OOS])}")
    worst = T.wpnl.nsmallest(10).index
    print("hedge (budget) | cost $ | net P&L $ | payoff per $ premium | worst-10 weeks: wheel $ / hedge $ | "
          "[all | IS | OOS] cagr / sharpe / max dd | lev at same DD cagr | edge")
    for kind in ('QQQ', (1.15, 1.6), (1.0, 1.3)):
        for frac in (0.10, 0.25):
            p = pnl(kind, frac)
            ok = p.notna()
            cost = (frac * T.credit[ok]).sum()
            g = overlay(p); s = stats(g)
            L = np.interp(-s['max_dd'], dds, cg)
            name = kind if kind == 'QQQ' else f"VIX {kind[0]}/{kind[1]}"
            print(f"  {name:12s} {frac:.2f} | {cost:9,.0f} | {p.sum():+9,.0f} | {(p.sum() + cost) / cost:5.2f} | "
                  f"{T.wpnl[worst].sum():+9,.0f} / {p[worst].sum():+8,.0f} | {fs(g)} | {fs(g[IS])} | {fs(g[OOS])} | "
                  f"{L * 100:6.2f} | {(s['cagr'] - L) * 100:+.2f}", flush=True)
    print("\nworst 10 wheel put-weeks: f, exit, wheel $, QQQ move %, hedge $ at 25%: QQQ / VIX 1.15-1.6 / VIX 1.0-1.3")
    pq, p1, p2 = pnl('QQQ', 0.25), pnl((1.15, 1.6), 0.25), pnl((1.0, 1.3), 0.25)
    for i in worst:
        r = T.loc[i]
        print(f"  {r["f"].date()} {r["xs"].date()} {r.wpnl:+9,.0f} {(S[r["xs"]] / S[r["f"]] - 1) * 100:+6.2f} | "
              f"{pq[i]:+8,.0f} / {p1[i]:+8,.0f} / {p2[i]:+8,.0f}")
