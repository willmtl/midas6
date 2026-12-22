"""Intraday dealer-gamma playbook on SPY / QQQ 5-minute bars (the X "gamma flip + walls" day plan), 2020-03 on.
Levels for session d+1, known before its open: GEX profile over spot x (gex_regime's sign convention, calls +, puts -,
<= 60 DTE, expiring after d+1) from d's closing IVs and d+1's open interest; flip = the profile's zero crossing nearest
the prior close (+-inf when none within 5%); call wall = max call OI strike above the close, put wall = max put OI strike below (expiries <= 7 DTE).
Trades on 5-minute bars, entry at the next bar's open, exit at the last bar's close unless stopped, 1 bp a side, % of spot:
  (1) move: first bar close >= 0.3% from the open; fade vs follow, split by regime at entry (above / below the flip);
      the claim is fade wins above the flip and follow wins below. Fade+stop: exit when a bar closes across the flip.
  (2) break: first bar close below the flip after opening above it; short, stop on a bar close back above, target the
      put wall. Mirror: first close above the flip after opening below it, long.
      TP rows: fade targets the open, follow targets 2x the trigger move from the open.
  (3) walls: first touch of the call wall (short) / put wall (long), by regime; stop 0.2% beyond the wall.
Columns n mean t win | IS <= 2023 | OOS 2024+ | best = mean best % reached (bar high / low) | target hit before stop / close.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/gex_flip.py"""
import dataclasses, numpy as np, pandas as pd
from engine import data
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.gex_regime import gamma, stats

COST, MOVE, WALL_STOP = 0.01, 0.3, 0.2      # % per side, % move trigger, % beyond the wall


def levels(t, d, nxt, oi, rate, S):
    """(flip, call wall, put wall) for session nxt from d's surface and nxt's OI; None when data is missing."""
    if nxt not in oi:
        return None
    grid = S * np.linspace(0.95, 1.05, 201)
    prof, walls = np.zeros(len(grid)), {}
    for r in 'PC':
        s = t.surface(d, r, rate)
        if s is None:
            return None
        o = oi[nxt][oi[nxt].right == r]
        m = s.merge(o, on=['expiration', 'strike'])
        m = m[m.expiration > nxt]
        if m.empty:
            return None
        T = np.maximum(m['T'].values - (nxt - d).days / 365, 1 / 365)
        g = gamma(grid[:, None], m.strike.values[None], T[None], m.iv.values[None])
        prof += (1 if r == 'C' else -1) * (g * m.open_interest.values[None] * grid[:, None] ** 2).sum(1)
        near = o[(o.expiration > nxt) & (o.expiration <= nxt + pd.Timedelta(days=7))]
        side = near[near.strike > S] if r == 'C' else near[near.strike < S]
        walls[r] = side.groupby('strike').open_interest.sum().idxmax() if len(side) else np.nan
    cross = np.where(np.diff(np.sign(prof)) != 0)[0]
    if not len(cross):     # no flip within +-5%: the whole day is one regime, no break possible
        return (-np.inf if prof[100] > 0 else np.inf), walls['C'], walls['P']
    flip = grid[cross[np.abs(grid[cross] - S).argmin()]]
    return flip, walls['C'], walls['P']


def run(b, entry, side, stop=None, target=None):
    """(% P&L, best % reached, target hit before the stop) of a trade entered at bar entry+1's open, side +1 long /
    -1 short, exit on a stop bar close, the target (resting limit, fills at it when a bar's high / low touches) or the last close."""
    if entry + 1 >= len(b):
        return None
    px = b.open.iloc[entry + 1]
    out, hit, best = b.close.iloc[-1], False, 0.0
    for j in range(entry + 1, len(b)):
        c, fav = b.close.iloc[j], (b.high.iloc[j] if side > 0 else b.low.iloc[j])
        best = max(best, side * (fav / px - 1) * 100)
        if target is not None and (fav - target) * side >= 0:
            out, hit = target, True
            break
        if stop is not None and (c - stop) * side < 0:
            out = c
            break
    return side * (out / px - 1) * 100 - 2 * COST, best, hit


if __name__ == '__main__':
  bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
  for tk in ('SPY', 'QQQ'):
    t = bt.t[tk]; S = t.close; sess = [d for d in bt.sessions if d in S.index]
    oi = pd.concat([data.open_interest(tk, y) for y in range(2020, 2027)], ignore_index=True)
    oi = {d: g for d, g in oi[oi.expiration <= oi.date + pd.Timedelta(days=60)].groupby('date')}
    rows = []
    for d, nxt in zip(sess, sess[1:]):
        if nxt in t.splits:
            continue
        lv = levels(t, d, nxt, oi, bt.rate[d], S[d])
        b = data.bars_5m(tk, nxt.date())
        if lv is None or b is None or len(b) < 20:
            continue
        flip, cw, pw = lv
        o, c = b.open.iloc[0], b.close
        above = o > flip
        add = lambda kind, regime, x: x is not None and rows.append(dict(tk=tk, d=nxt, kind=kind, regime=regime, pnl=x[0], best=x[1], hit=x[2]))
        mv = np.where(np.abs(c / o - 1) * 100 >= MOVE)[0]
        if len(mv):
            i = mv[0]; up = c.iloc[i] > o; reg = 'above' if c.iloc[i] > flip else 'below'
            add('move fade', reg, run(b, i, -1 if up else 1))
            add('move follow', reg, run(b, i, 1 if up else -1))
            add('move fade+flip stop', reg, run(b, i, -1 if up else 1, stop=flip if reg == 'above' and not up else None))   # only the long fade has the flip below as an adverse level
            add('move fade TP open', reg, run(b, i, -1 if up else 1, target=o))
            add('move follow TP', reg, run(b, i, 1 if up else -1, target=o * (1 + (1 if up else -1) * 2 * MOVE / 100)))
        x = np.where(c < flip)[0] if above else np.where(c > flip)[0]
        if len(x):
            i = x[0]
            if above:
                add('break down short', 'cross', run(b, i, -1, stop=flip, target=pw if pw < flip else None))
            else:
                add('break up long', 'cross', run(b, i, 1, stop=flip, target=cw if cw > flip else None))
        for wall, side, name in ((cw, -1, 'call wall short'), (pw, 1, 'put wall long')):
            if np.isnan(wall) or (o - wall) * side < 0:
                continue
            hit = np.where((b.high >= wall) if side < 0 else (b.low <= wall))[0]
            if len(hit):
                i = hit[0]
                add(name, 'above' if c.iloc[i] > flip else 'below', run(b, i, side, stop=wall * (1 - side * WALL_STOP / 100)))
    r = pd.DataFrame(rows)
    print(f"\n=== {tk}: {r.d.nunique()} sessions with levels; % of spot per trade, 1 bp a side: n mean t win | IS | OOS")
    for (kind, reg), q in r.groupby(['kind', 'regime']):
        print(f"  {kind:20s} {reg:6s} {stats(q.pnl)} | {stats(q[q.d.dt.year <= 2023].pnl)} | {stats(q[q.d.dt.year >= 2024].pnl)}"
              f" | best {q.best.mean():.2f}% | target hit {q.hit.mean() * 100:3.0f}%")
