"""Ten options-only ideas on the final QQQ wheel (2026-12-16), the ones this script covers:
  1  puts target the expiry 5 trading sessions out (sess_dte) instead of 7 calendar days (4 sessions around holidays)
  2  deep ITM covered call near expiry (<= n sessions left, close >= (1 + itm) x strike, ask - intrinsic <= tv x spot):
     buy the call back at the next session's ask and sell the shares at that close (croll + cexit), puts resume at once
  4  contract-count boundary: take a put strike up to 1-2% lower when it fits one more cash-secured contract (boundary);
     credit and the loss under an instant 10% QQQ drop per entry
  5  call premium floor: on the call signal, sell only if the 0.50-delta 7d call's bid / spot at the fill clears the
     q-quantile of all earlier signal days' values (expanding, >= 10 earlier)
  6  dividend-aware American deltas (CRR binomial on the escrowed-dividend spot, IV inverted on the mid) in place of
     Black-Scholes: strikes that change on the final wheel's own sale days, then the wheel re-run on them
  7  CPI / FOMC hedge only while a weekly put is open across the release: buy a put debit spread (nearest expiry on or
     after the release) at the prior close, close it at the release day's close (ask in, bid out; intrinsic at expiry)
  8  part of each covered-call credit buys a same-expiry put spread (long/short delta) when its cost <= frac x the call
     bid, held to expiry at intrinsic
Overlays (7, 8) add their dollar P&L to the wheel's equity at exit (compounded, no daily marks). Every variant is also
compared with the plain final wheel at the constant leverage giving the same max drawdown. IS <= 2023, OOS 2024+.
  deck-stack exec backend -- python -m engine.experiments.wheel_ideas10"""
import dataclasses
import numpy as np
import pandas as pd
from engine import vol
from engine.backtest import Backtest, pick
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block, quote
from engine.experiments.event_straddles import EVENTS

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess, t = pd.DatetimeIndex(bt.sessions), bt.t['QQQ']
S, sl = t.close.reindex(sess), list(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
calls0 = rules(bt, 'QQQ')['down+intra']
run = lambda L=1.0, calls=calls0, **kw: wheel(bt, 'QQQ', calls, True, 0.20, dte=7, exp_same=True, cd=0.5, cap=208_627,
                                             puts=~pd.Series(earnings_block(bt.sessions), sess), lev=L, **kw)
fs = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
grid = {L: stats(run(L)[0].reindex(sess).ffill()) for L in np.round(np.arange(0.6, 1.61, 0.1), 2)}
dds, cg = np.array([-grid[L]['max_dd'] for L in grid]), np.array([grid[L]['cagr'] for L in grid])
o = np.argsort(dds); dds, cg = dds[o], cg[o]   # np.interp needs ascending x
e0, log0 = run()
e0 = e0.reindex(sess).ffill()


def row(name, g, n=""):
    s, L = stats(g), np.interp(-stats(g)['max_dd'], dds, cg)
    print(f"  {name:34s} {fs(g)} | {fs(g[IS])} | {fs(g[OOS])} | {n!s:>5} | {L * 100:6.2f} | {(s['cagr'] - L) * 100:+.2f}", flush=True)


def overlay(pnl):
    """pnl: [(exit session, dollars)] added to the final wheel's equity from that session on."""
    f = pd.Series(1.0, sess)
    for xs, p in pnl:
        f[xs:] *= 1 + p / e0[xs]
    return e0 * f


def exp_session(x):
    return sess[min(np.searchsorted(sess, x, side="right") - 1, len(sess) - 1)]


def intrinsic(k, d):
    return max(k - S[d], 0)


def leg(d, exp, k):
    """Closing quote (bid, ask) of the QQQ put (exp, strike k) on d, None if not quoted."""
    q = t.quote(d, "P", k, exp)
    return q if q and np.isfinite(q[0]) else None


# ---------------------------------------------------------------- 6: American, dividend-aware deltas
def crr(Sx, K, T, sig, r, right, n=100):
    """CRR American prices and deltas, vectorized over strikes K / vols sig (arrays) for one expiry."""
    dt = T / n; u = np.exp(sig * np.sqrt(dt)); dn = 1 / u; p = (np.exp(r * dt) - dn) / (u - dn); disc = np.exp(-r * dt)
    j = np.arange(n + 1)
    ST = Sx * u[:, None] ** (n - j) * dn[:, None] ** j
    pay = lambda s: np.maximum(K[:, None] - s, 0) if right == "P" else np.maximum(s - K[:, None], 0)
    V = pay(ST)
    for i in range(n - 1, -1, -1):
        ST = ST[:, :i + 1] * dn[:, None]
        V = np.maximum(disc * (p[:, None] * V[:, :i + 1] + (1 - p[:, None]) * V[:, 1:i + 2]), pay(ST))
        if i == 1:
            V1, S1 = V, ST
    return V[:, 0], (V1[:, 0] - V1[:, 1]) / (S1[:, 0] - S1[:, 1])


orig = t._surface


def amer_surface(day, right, rate):
    g = orig(day, right, rate)
    if g is None:
        return g
    g = g.copy()
    for x, h in g[(g.dte <= 12) & (g.delta.abs().between(0.03, 0.8))].groupby("expiration"):
        T, Sx = h["T"].iloc[0], h.spot.iloc[0]
        Sx -= sum(a * np.exp(-rate * (x2 - day).days / 365) for x2, a in t.divs.items() if day < x2 <= x)   # escrowed dividends
        K, mid = h.strike.to_numpy(), ((h.bid + h.ask) / 2).to_numpy()
        lo, hi = np.full(len(K), 0.01), np.full(len(K), 3.0)
        for _ in range(30):                                     # bisection on the American price
            m = (lo + hi) / 2
            v = crr(Sx, K, T, m, rate, right)[0]
            lo, hi = np.where(v < mid, m, lo), np.where(v < mid, hi, m)
        g.loc[h.index, "delta"] = crr(Sx, K, T, (lo + hi) / 2, rate, right)[1]
    return g


if __name__ == "__main__":
    print("leverage frontier: " + "  ".join(f"{L} {grid[L]['cagr'] * 100:.2f}/{grid[L]['max_dd'] * 100:.2f}" for L in grid))
    print("variant | [all | IS | OOS] cagr / sharpe / max dd | n | lev at same DD: cagr | edge cagr pts")
    row("final wheel", e0, sum(l[1] == "sold P" for l in log0))

    print("\n1. puts 5 sessions out")
    sold = [l for l in log0 if l[1] == "sold P"]
    ns = [np.searchsorted(sess, l[4], side="right") - 1 - sl.index(l[0]) for l in sold]
    print("  final wheel puts by sessions to expiry:", pd.Series(ns).value_counts().sort_index().to_dict(),
          "| 7 calendar days:", sum((l[4] - l[0]).days == 7 for l in sold), "of which 4 sessions:",
          sum((l[4] - l[0]).days == 7 and k == 4 for l, k in zip(sold, ns)))
    for k in (4, 5, 6):
        e, log = run(sess_dte=k)
        row(f"sess_dte {k}", e.reindex(sess).ffill(), sum(l[1] == "sold P" for l in log))

    print("\n2. deep ITM call: close call + sell shares before expiry")
    sidx = {d: i for i, d in enumerate(sl)}
    calls_sold = [l for l in log0 if l[1] == "sold C"]
    cnt = 0
    for l in calls_sold:
        xs = exp_session(l[4]); j = sidx[xs] - 2
        cnt += j >= 0 and S[sl[j]] >= 1.01 * l[2] and S[xs] > l[2]
    print(f"  final wheel: {len(calls_sold)} calls, {sum(S[exp_session(l[4])] > l[2] for l in calls_sold)} called away, "
          f"{cnt} >= 1% ITM 2 sessions before and called away")

    def deep(n, itm, tv):
        def f(i, d, short):
            if sidx[short["exp_s"]] - i > n or S[d] < (1 + itm) * short["strike"]:
                return False
            q = quote(t, bt, d, short)
            return q is not None and q.ask - (S[d] - short["strike"]) <= tv * S[d]
        return f
    for n in (1, 2, 3):
        for itm in (0.0, 0.01, 0.02):
            for tv in (0.001, 0.002, 1.0):
                e, log = run(croll=deep(n, itm, tv), cexit=True)
                row(f"<= {n} sess, itm {itm:.0%}, tv <= {tv:.1%}", e.reindex(sess).ffill(), sum(l[1] == "rolled C" for l in log))

    print("\n4. contract-count boundary")
    for b in (0.01, 0.02):
        e, log = run(boundary=b)
        row(f"boundary {b:.0%}", e.reindex(sess).ffill(), sum(l[1] == "sold P" for l in log))
        n0, n1 = e0.attrs["n"], e.attrs["n"]
        for nm, lg, nn in (("final", log0, n0), (f"b {b:.0%}", log, n1)):
            ps = [l for l in lg if l[1] == "sold P" and l[0] >= pd.Timestamp("2025-01-01")]
            cr = sum(l[3] * 100 * nn[l[0]] for l in ps)
            st = sum(max(l[2] - 0.9 * S[l[0]], 0) * 100 * nn[l[0]] - l[3] * 100 * nn[l[0]] for l in ps)
            print(f"    2025+ {nm:8s} puts {len(ps)}, contracts {sum(nn[l[0]] for l in ps)}, credit ${cr:,.0f}, "
                  f"sum of 10%-drop losses ${st:,.0f}, worst ${max(max(l[2] - 0.9 * S[l[0]], 0) * 100 * nn[l[0]] - l[3] * 100 * nn[l[0]] for l in ps):,.0f}")
        moved = [l for l in log if l[1] == "sold P" and l[0] in n0 and n1[l[0]] > n0[l[0]]]
        print(f"    entries with one more contract (same day as final): {len(moved)}")

    print("\n5. call premium floor")
    prem = {}
    for d in sess[calls0.reindex(sess).fillna(False).values][:-1]:
        f = sl[sidx[d] + 1]
        r = pick(t.surface(f, "C", bt.rate[f]), 0.5, 7, (0.4, 0.6), bt.cfg.costs)
        if r is not None:
            prem[d] = r.bid / r.spot
    prem = pd.Series(prem)
    for q in (0.25, 0.5):
        fl = prem.expanding().quantile(q).shift(1).where(pd.Series(np.arange(len(prem)), prem.index) >= 10)
        ok = (prem >= fl) | fl.isna()
        e, log = run(calls=calls0 & ok.reindex(calls0.index).fillna(True))
        row(f"floor q{q}", e.reindex(sess).ffill(), f"{(~ok).sum()}sk")

    print("\n6. dividend-aware American deltas")
    t._surf, t._surface = {}, amer_surface
    ch = [(l[0], l[1], l[2], getattr(pick(t.surface(l[0], l[1][-1], bt.rate[l[0]]), 0.20 if l[1] == "sold P" else 0.5, 7,
                                          (0.1, 0.3) if l[1] == "sold P" else (0.4, 0.6), bt.cfg.costs), "strike", None))
          for l in log0 if l[1] in ("sold P", "sold C")]
    for r in ("P", "C"):
        c = [x for x in ch if x[1][-1] == r]
        diff = [x for x in c if x[3] != x[2]]
        print(f"  {r}: {len(diff)} of {len(c)} strikes change; moves: {pd.Series([x[3] - x[2] for x in diff if x[3]]).value_counts().head(6).to_dict()}")
    e, log = run()
    row("American delta wheel", e.reindex(sess).ffill(), sum(l[1] == "sold P" for l in log))
    t._surf, t._surface = {}, orig

    print("\n7. CPI / FOMC put spread while a weekly put is open")
    open_p, cur = {}, None                                      # session -> (strike, n, expiration) of the open put
    nn = e0.attrs["n"]
    for d in sl:
        for l in [l for l in log0 if l[0] == d]:
            if l[1] == "sold P":
                cur = (l[2], nn[d], l[4], exp_session(l[4]))
            elif l[1] in ("rolled", "assigned"):
                cur = None
        if cur and d > cur[3]:
            cur = None
        open_p[d] = cur
    for ev in ("CPI", "FOMC", "both"):
        evs = sorted(set(EVENTS["CPI"]) | set(EVENTS["FOMC"])) if ev == "both" else sorted(EVENTS[ev])
        for at in ("short K", "ATM"):
            for w in (0.03, 0.05):
                pnl, rows_ = [], []
                for E in evs:
                    if E not in sidx or sidx[E] == 0:
                        continue
                    d0 = sl[sidx[E] - 1]; o = open_p.get(d0)
                    if not o or o[2] < E or o[3] < E:
                        continue
                    g = t.chain.get(d0)
                    g = g[(g.right == "P") & (g.expiration >= E)]
                    if g.empty:
                        continue
                    x = g.expiration.min(); g = g[g.expiration == x]
                    k1 = g.strike.iloc[(g.strike - (o[0] if at == "short K" else S[d0])).abs().argmin()]
                    k2 = g.strike.iloc[(g.strike - k1 * (1 - w)).abs().argmin()]
                    a, b = leg(d0, x, k1), leg(d0, x, k2)
                    if not a or not b or k2 >= k1:
                        continue
                    if x <= E:
                        out = intrinsic(k1, E) - intrinsic(k2, E)
                    else:
                        a1, b1 = leg(E, x, k1), leg(E, x, k2)
                        out = (a1[0] if a1 else intrinsic(k1, E)) - (b1[1] if b1 else intrinsic(k2, E))
                    p = (out - (a[1] - b[0])) * 100 * o[1]
                    pnl.append((E, p)); rows_.append((E, S[E] / S[d0] - 1, p, (a[1] - b[0]) * 100 * o[1]))
                g2 = overlay(pnl)
                df = pd.DataFrame(rows_, columns=["E", "qqq", "pnl", "cost"])
                row(f"{ev} {at} {w:.0%} wide", g2, len(pnl))
                if len(df):
                    bad = df[df.qqq < -0.015]
                    print(f"     cost ${df.cost.sum():,.0f}, net ${df.pnl.sum():,.0f}; QQQ < -1.5% events {len(bad)}: net ${bad.pnl.sum():,.0f}; "
                          f"worst QQQ event {df.qqq.min():.1%} pnl ${df.pnl[df.qqq.idxmin()]:,.0f}")

    print("\n8. covered-call credit buys a put spread")
    for ld, sd_ in ((0.30, 0.10), (0.25, 0.10), (0.40, 0.15), (0.20, 0.05)):
        for frac in (0.25, 0.5, 1.0, None):
            pnl, cost, pay = [], 0.0, 0.0
            for l in [l for l in log0 if l[1] == "sold C"]:
                f, n = l[0], nn[l[0]]
                s = t.surface(f, "P", bt.rate[f])
                s = s[s.expiration == l[4]] if s is not None else []
                if not len(s) or pd.Timestamp(l[4]) > sess[-1]:   # expiry past the data end: no settlement close
                    continue
                a = s.iloc[(s.delta.abs() - ld).abs().argmin()]; b = s.iloc[(s.delta.abs() - sd_).abs().argmin()]
                c = a.ask - b.bid
                if b.strike >= a.strike or (frac is not None and c > frac * l[3]):
                    continue
                xs = exp_session(l[4]); o = intrinsic(a.strike, xs) - intrinsic(b.strike, xs)
                pnl.append((xs, (o - c) * 100 * n)); cost += c * 100 * n; pay += o * 100 * n
            row(f"long {ld:.2f} / short {sd_:.2f}, <= {frac or 'any'} x call", overlay(pnl), len(pnl))
            print(f"     cost ${cost:,.0f} payout ${pay:,.0f}")
