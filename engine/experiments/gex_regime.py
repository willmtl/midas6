"""Dealer gamma (GEX) regime on SPY and QQQ: does it predict the next day's move, and does it time short / long vol?
GEX per session = sum over contracts (expiration > session, DTE <= 60) of BS gamma (the close's mid IV) x OI (OCC count at
that session's open) x 100 x S^2 x 1%, calls +, puts - (dealers long calls / short puts, as fetch_option_gex_theta.py),
divided by the 20-day mean dollar volume. Trades at the same session's close: ATM straddle / 0.20d strangle in the
nearest expiration of 1-3 DTE (7 DTE when none), sell at the bid or buy at the ask, settled at intrinsic on the expiry
close, P&L in % of spot, non-overlapping within each subset. Columns all | IS <= 2023 | OOS 2024+.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/gex_regime.py"""
import dataclasses, numpy as np, pandas as pd
from engine import data
from engine.backtest import Backtest, pick
from engine.config import Config



def gamma(S, K, T, iv):
    d1 = (np.log(S / K) + 0.5 * iv ** 2 * T) / (iv * np.sqrt(T))
    return np.exp(-0.5 * d1 ** 2) / np.sqrt(2 * np.pi) / (S * iv * np.sqrt(T))


def stats(x):
    x = pd.Series(x, dtype=float)
    return f"{len(x):4d} {x.mean():+.3f} t {x.mean() / x.std() * np.sqrt(len(x)) if len(x) > 1 else 0:+.1f} win {(x > 0).mean() * 100:3.0f}%"


def gex_series(bt, tk):
    """GEX / 20d $vol per session (see the docstring), known at that session's close."""
    t = bt.t[tk]; S = t.close; sess = [d for d in bt.sessions if d in S.index]
    oi = pd.concat([data.open_interest(tk, y) for y in range(2020, 2027)], ignore_index=True)
    oi = {d: g for d, g in oi[(oi.expiration > oi.date) & (oi.expiration <= oi.date + pd.Timedelta(days=60))].groupby('date')}
    dvol = (S * t.bars.volume).rolling(20).mean()
    gex = {}
    for d in sess:
        if d not in oi:
            continue
        parts = []
        for r in 'PC':
            s = t.surface(d, r, bt.rate[d])
            if s is None:
                continue
            m = s[s.dte <= 60].merge(oi[d][oi[d].right == r], on=['expiration', 'strike'])
            parts.append((1 if r == 'C' else -1) * (gamma(S[d], m.strike, m['T'], m.iv) * m.open_interest).sum())
        if len(parts) == 2:
            gex[d] = sum(parts) * 100 * S[d] ** 2 * 0.01 / dvol[d]
    g = pd.Series(gex)
    return g


if __name__ == '__main__':
  bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
  for tk in ('SPY', 'QQQ'):
    t = bt.t[tk]; S = t.close; sess = [d for d in bt.sessions if d in S.index]
    g = gex_series(bt, tk)
    ret = np.log(S).diff()
    nxt = pd.DataFrame({'gex': g, 'absret': ret.shift(-1).abs().reindex(g.index) * 100,
                        'rv5': ret.rolling(5).std().shift(-5).reindex(g.index) * np.sqrt(252) * 100})
    print(f"\n=== {tk}: {len(g)} sessions, GEX > 0 on {(g > 0).mean() * 100:.0f}% (GEX / 20d $vol, median {g.median():+.3f})")
    nxt['q'] = pd.qcut(nxt.gex, 5, labels=False) + 1
    print("(a) next-day |ret| % and next-5d RV % by GEX quintile (1 = most negative) and sign:")
    print(nxt.groupby('q')[['absret', 'rv5']].mean().round(2).T.to_string())
    print(nxt.groupby(nxt.gex > 0)[['absret', 'rv5']].mean().round(2).rename(index={True: 'GEX>0', False: 'GEX<0'}).T.to_string())

    rows = []
    for i, d in enumerate(sess):
        if d not in gex or d in t.splits:
            continue
        for delta, name in ((0.50, 'straddle'), (0.20, 'strangle')):
            legs = []
            for r in 'PC':
                s = t.surface(d, r, bt.rate[d])
                short = None if s is None else s[(s.dte >= 1) & (s.dte <= 3)]
                row = pick(short, delta, 1, (delta - 0.1, delta + 0.1), bt.cfg.costs) if short is not None and len(short) else None
                legs.append(row if row is not None else pick(s, delta, 7, (delta - 0.1, delta + 0.1), bt.cfg.costs))
            if any(l is None for l in legs) or legs[0].expiration != legs[1].expiration:
                continue
            k = np.searchsorted(sess, legs[0].expiration, side='right') - 1
            if k <= i:
                continue
            x = S[sess[k]]; intr = max(legs[0].strike - x, 0) + max(x - legs[1].strike, 0)
            credit = legs[0].bid + legs[1].bid
            rows.append(dict(kind=name, d=d, k=k, i=i, gex=gex[d], short=(credit - intr) / S[d] * 100,
                             long=(intr - legs[0].ask - legs[1].ask) / S[d] * 100, prem=(credit - intr) / credit * 100))
    r = pd.DataFrame(rows)
    print("(b) per trade, % of spot: n mean t win | IS | OOS ; short P&L in % of the credit; trades/yr x mean = %/yr at 1x notional")
    for kind in ('straddle', 'strangle'):
        for lab, sel, side in (('sell, every day', None, 'short'), ('sell, GEX>0', True, 'short'), ('sell, GEX<0', False, 'short'),
                               ('buy, GEX<0', False, 'long'), ('buy, every day', None, 'long')):
            q = r[r.kind == kind]
            if sel is not None:
                q = q[(q.gex > 0) == sel]
            keep, last = [], -1
            for j, row in q.iterrows():          # non-overlapping: next entry on or after the last expiry
                if row.i >= last:
                    keep.append(j); last = row.k
            q = q.loc[keep]
            yrs = (q.d.max() - q.d.min()).days / 365.25
            print(f"  {kind:8s} {lab:16s} {stats(q[side])} | {stats(q[q.d.dt.year <= 2023][side])} | "
                  f"{stats(q[q.d.dt.year >= 2024][side])} | prem {q.prem.mean():+.1f}% | {len(q) / yrs * q[side].mean():+.1f}%/yr")
  print("\nT-bill:", f"{bt.rate[bt.sessions[0]:].mean() * 100:.2f}%/yr mean over the window")
