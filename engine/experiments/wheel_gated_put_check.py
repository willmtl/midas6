"""Pre-adoption checks of the candidate: while the final wheel holds shares with no call open, sell 7-day 0.20-delta puts,
k per 100 shares of equity, only when ATM put IV > ATM call IV (wheel_overlay_mtm survivor). Marked daily at mid; never
assigned: an ITM put is bought back at its ask at the expiry close (intrinsic when not quoted); a loss is financed on
margin at T-bill + 1.5% until the held stretch ends. Margin per IBKR Reg T: shares 25% maintenance / 50% initial, short put
premium + max(20% of spot - OTM amount, 10% of strike). Then threshold/size robustness and 100 random-day placebos."""
import os
import time
import numpy as np
import pandas as pd
from engine.backtest import pick
from engine.experiments.wheel_overlay_mtm import bt, sess, t, S, SIT, GATE, IS, OOS, E0, edge, fs
from engine.experiments.wheel_overlay_grid import IVS, held, TR, chain, overlay

T0, HN = time.time(), SIT['held no call']


def quote(d, r, k, x, f):
    s = t.surface(d, r, bt.rate.get(d, 0))
    q = s[(s.strike == k) & (s.expiration == x)] if s is not None else []
    if len(q):
        return f(q.iloc[0])
    raw = t.quote(d, r, k, x)   # the surface drops expiry-day (T=0) rows: use the raw chain
    return f(pd.Series({"bid": raw[0], "ask": raw[1]})) if raw else np.nan


TIE = float(os.environ.get('STACK_TIE', 0))   # >0: short legs take the lowest strike within TIE |delta| of the nearest (off = live)


def pick_low(surf, de, dte, rng, costs, tie):
    """pick(), but among the same expiry's strikes whose |delta| is within `tie` of the best distance to target, the lowest."""
    row = pick(surf, de, dte, rng, costs)
    if row is None or not tie:
        return row
    g = surf[(surf.expiration == row.expiration) & (surf.bid > 0) & (surf.ask >= surf.bid) & np.isfinite(surf.ask)]
    g = g[(g.ask - g.bid <= costs.max_spread_pct * (g.bid + g.ask) / 2 + 0.05) & g.delta.abs().between(*rng)]
    return g[(g.delta.abs() - de).abs() <= abs(abs(row.delta) - de) + tie].sort_values('strike').iloc[0]


LOG = []   # (entry, exit, short put strike, long put strike or None, shares) of the last path() run


def path(mask, k=2, delta=0.20, real=True, legs=(('P', None, -1),), dte=7, roll=None, fee=0.0, slip=0.0):
    """legs: (right, delta or None for `delta`, qty), same expiry; at expiry short ITM legs are bought back at the ask, long
    ITM legs sold at the bid (intrinsic when not quoted). Margin: a put spread needs its width, a naked short put Reg T.
    roll: 'out' = when the short put ends ITM a new one is sold at that close whatever the gate; 'wheel' = on a down day
    with the short put still in profit (ask < entry bid) close at ask/bid and sell again that close (the final wheel's
    +roll); 'take50' = close once the short put's mid is half the entry bid; 'stopN' = close all legs
    once QQQ closes N% under the entry close. fee = $ per contract per leg traded (expiring worthless is free); slip =
    fills that much of the bid/ask spread worse than bid/ask. k and delta may be functions of the entry day."""
    ret, req, busy, force = E0.pct_change().fillna(0), pd.Series(0.0, sess), None, set(); LOG.clear()
    ask = lambda q: q.ask + slip * (q.ask - q.bid); bid = lambda q: q.bid - slip * (q.ask - q.bid)
    for d in sess:
        if not (mask[d] or (d in force and HN[d])) or (busy is not None and d <= busy):   # forced re-entry only while held, no call
            continue
        dl = delta(d) if callable(delta) else delta
        ls = [(r, de or dl, n) for r, de, n in legs]
        o = [pick_low(t.surface(d, r, bt.rate.get(d, 0)), de, dte, (max(de - 0.05, 0.01), de + 0.05), bt.cfg.costs,
                      TIE if n < 0 else 0) for r, de, n in ls]
        if any(x is None for x in o) or len({x.expiration for x in o}) > 1 or pd.Timestamp(o[0].expiration) > sess[-1]:
            continue
        xs = busy = sess[sess.searchsorted(pd.Timestamp(o[0].expiration))]
        size, prev = (k(d) if callable(k) else k) * E0[d] / S[d], d
        last = [ask(x) if n > 0 else bid(x) for (_, _, n), x in zip(ls, o)]
        ret[d] -= size * len(ls) * fee / 100 / E0[d]
        v0 = pv = sum(n * m for (_, _, n), m in zip(ls, last))
        si = next(j for j, (r, _, n) in enumerate(ls) if r == 'P' and n < 0)
        sp, lp = o[si], next((x for (r, _, n), x in zip(ls, o) if r == 'P' and n > 0), None)
        req[d] = size * ((sp.strike - lp.strike) if lp is not None else sp.bid + max(0.2 * S[d] - max(S[d] - sp.strike, 0), 0.1 * sp.strike)) / E0[d]
        for day in sess[(sess > d) & (sess <= xs)]:
            for j, ((r, _, n), x) in enumerate(zip(ls, o)):
                intr = max(S[day] - x.strike, 0) if r == 'C' else max(x.strike - S[day], 0)
                m = quote(day, r, x.strike, x.expiration, lambda q: (q.bid + q.ask) / 2) if day < xs else \
                    (np.nan_to_num(quote(day, r, x.strike, x.expiration, ask if n < 0 else bid), nan=intr)
                     if real and intr > 0 else intr)
                last[j] = m if np.isfinite(m) else max(last[j], intr)   # unquoted (deep ITM rows lack an IV): never below intrinsic
            early = day < xs and ((roll == 'take50' and last[si] <= 0.5 * sp.bid) or
                    (str(roll).startswith('stop') and S[day] < S[d] * (1 - int(roll[4:]) / 100)) or (roll == 'wheel' and S[day] < S[prev] and
                    np.nan_to_num(quote(day, 'P', sp.strike, sp.expiration, lambda q: q.ask), nan=np.inf) < sp.bid))
            if early:
                last = [np.nan_to_num(quote(day, r, x.strike, x.expiration, ask if n < 0 else bid), nan=last[j])
                        for j, ((r, _, n), x) in enumerate(zip(ls, o))]
            v = sum(n * m for (_, _, n), m in zip(ls, last))
            ret[day] += size * (v - pv) / E0[prev]
            pv, prev = v, day
            req[day] = size * ((sp.strike - lp.strike) if lp is not None else last[si] + max(0.2 * S[day] - max(S[day] - sp.strike, 0), 0.1 * sp.strike)) / E0[day]
            if early:
                busy = xs if str(roll).startswith('stop') else sess[sess.get_loc(day) - 1]   # a stop sits out until the old expiry
                force.add(day) if roll == 'wheel' else None
                break
        closed = len(ls) if prev < xs else sum((S[xs] > x.strike) if r == 'C' else (S[xs] < x.strike) for (r, _, _), x in zip(ls, o))
        ret[prev] -= size * closed * fee / 100 / E0[prev]
        LOG.append((d, prev, sp.strike, lp.strike if lp is not None else None, size))
        if roll == 'out' and prev == xs and S[xs] < sp.strike:
            force.add(xs); busy = sess[sess.get_loc(xs) - 1]
        loss = -size * (pv - v0)
        if real and loss > 0:
            nxt = sess[(sess > prev) & ~held.reindex(sess).fillna(False).values]
            days = ((nxt[0] if len(nxt) else sess[-1]) - prev).days
            ret[prev] -= loss * (bt.rate.get(prev, 0) + 0.015) * days / 365 / E0[prev]
    return E0.iloc[0] * (1 + ret).cumprod(), req


gate = lambda th: HN & (IVS.atm > th)
if __name__ == '__main__':
    v0, _ = path(gate(0), real=False)
    v, req = path(gate(0))
    h = held.reindex(sess).fillna(False).astype(float)
    maint, init = 0.25 * h + req, 0.5 * h + req
    print(f"cash-settled (grid): {fs(v0)} edge {edge(v0, 'all'):+.2f}")
    print(f"buyback at ask + loan interest: {fs(v)} edge {edge(v, 'all'):+.2f} IS {edge(v[IS], 'is'):+.2f} OOS {edge(v[OOS], 'oos'):+.2f}")
    print(f"margin (fraction of equity, Reg T): maintenance max {maint.max():.2f} median on put days {maint[req > 0].median():.2f} | "
          f"initial max {init.max():.2f} | days maintenance > 1 (margin call): {(maint > 1).sum()} | put days {(req > 0).sum()}", flush=True)
    # 0) what the gate is: the close-surface IV ignores dividends, so an ex-date before expiry makes puts look rich; and the
    # spot vs option-quote timing at the close.
    from engine import data  # adj_close is split-adjusted only, so ex-dates come from Polygon's dividend list
    exd = pd.DatetimeIndex(pd.to_datetime(data.dividends('QQQ').ex_dividend_date))
    xin = pd.Series([((exd > d) & (exd <= d + pd.Timedelta(days=9))).any() for d in sess], sess)
    gt, rt = IVS.atm > 0, S.pct_change()
    print(f"gate rate: ex-date within 9 days {gt[xin].mean():.0%} (n {xin.sum()}) vs none {gt[~xin].mean():.0%} | ATM gap mean ex-date "
          f"{IVS.atm[xin].mean() * 100:+.2f} vs {IVS.atm[~xin].mean() * 100:+.2f} pts | corr with same-day return {IVS.atm.corr(rt):+.2f}, "
          f"next day {IVS.atm.corr(rt.shift(-1)):+.2f}", flush=True)
    # is the gate a coincidence? 1) per-trade P&L (% of spot, back-to-back, expiry-booked) on gate vs non-gate held-no-call days
    tr = TR['short put 0.20', 7]
    pnl = lambda m: pd.Series({d: p / S[d] * 100 for d, _, p in chain(tr, m)})
    a, b = pnl(gate(0)), pnl(HN & ~gate(0))
    se = np.sqrt(a.var() / len(a) + b.var() / len(b))
    print(f"per trade, gate days {a.mean():+.3f}% (n {len(a)}, win {(a > 0).mean():.0%}) vs non-gate {b.mean():+.3f}% (n {len(b)}, win {(b > 0).mean():.0%}) t {(a.mean() - b.mean()) / se:+.2f}")
    print(f"  gate trades with an ex-date in the week {a[xin.reindex(a.index).values].mean():+.3f}% n {xin.reindex(a.index).sum()} | without {a[~xin.reindex(a.index).values].mean():+.3f}%")
    for y in sorted(set(a.index.year)):
        print(f"  {y}: gate {a[a.index.year == y].mean():+.3f}% n {(a.index.year == y).sum()} | non-gate {b[b.index.year == y].mean():+.3f}% n {(b.index.year == y).sum()}")
    # 2) selection-aware: best of 34 random gates (at the real gates' rates) vs the real gate, same structure and situation, x2
    rates = [(HN & GATE[g]).sum() / HN.sum() for g in GATE]
    bk = lambda m: edge(overlay(chain(tr, m), 2), 'all')
    real, rs = bk(gate(0)), np.random.default_rng(2)
    mx = np.array([max(bk(HN & pd.Series(rs.random(len(sess)) < q, sess)) for q in rates) for _ in range(200)])
    print(f"best of {len(rates)} random gates, 200 reps (expiry-booked): mean {mx.mean():+.2f} 95th {np.percentile(mx, 95):+.2f} | real {real:+.2f} p {(mx >= real).mean():.3f}", flush=True)
    for th in (-0.01, -0.005, 0.005, 0.01, 0.02):
        g, _ = path(gate(th)); print(f"  ATM put - call IV > {th * 100:+.1f} pts x2: {fs(g)} edge {edge(g, 'all'):+.2f} OOS {edge(g[OOS], 'oos'):+.2f}", flush=True)
    for k in (1, 3):
        g, _ = path(gate(0), k=k); print(f"  size x{k}: {fs(g)} edge {edge(g, 'all'):+.2f} OOS {edge(g[OOS], 'oos'):+.2f}", flush=True)
    g, _ = path(gate(0), delta=0.30); print(f"  delta 0.30 x2: {fs(g)} edge {edge(g, 'all'):+.2f} OOS {edge(g[OOS], 'oos'):+.2f}", flush=True)
    g, _ = path(HN); print(f"  no gate (every held-no-call day) x2: {fs(g)} edge {edge(g, 'all'):+.2f} OOS {edge(g[OOS], 'oos'):+.2f}", flush=True)
    rng, e, rate, pl = np.random.default_rng(1), edge(v, 'all'), gate(0).sum() / HN.sum(), []
    while len(pl) < 100 and time.time() - T0 < 3000:
        pl.append(edge(path(HN & pd.Series(rng.random(len(sess)) < rate, sess))[0], 'all'))
    pl = np.array(pl)
    print(f"placebo {len(pl)} random-day draws: mean {pl.mean():+.2f} 95th {np.percentile(pl, 95):+.2f} max {pl.max():+.2f} p {(pl >= e).mean():.3f}")
