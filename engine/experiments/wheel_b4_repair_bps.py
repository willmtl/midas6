"""Two replacements for the final QQQ wheel's covered call (2020-03 to 2026-12; 7d 0.50-delta call on "down+intra" days):
  repair  shares under the cost basis (strike - put premium): buy 1 call nearest spot, sell 2 higher calls per 100
          shares; upper strike = cheapest zero-cost one ("zero") or nearest (spot + basis) / 2 ("mid"); ~7d or ~30d.
          trig "sig": on the call-signal days only (replaces the call); "any": every underwater day with nothing open.
          Above the upper strike one short is covered by the long call, the other calls the shares away.
  bps     on every call-signal day buy a put spread instead (shares uncapped): long/short legs by delta 0.50/0.20,
          or ATM / 5% OTM; ~7d or ~30d.
Fills as the wheel: fill=0.5 (mid) on every leg, settle at the expiry close; options marked at intrinsic.
The loop re-implements wheel.wheel for the final settings only (checked against it: same equity).
  deck-stack exec backend -- python -m engine.experiments.wheel_b4_repair_bps"""
import dataclasses

import numpy as np
import pandas as pd

from engine.backtest import Backtest, pick
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied

FILL = 0.5


def sell_px(r):
    return r.bid + FILL * (r.ask - r.bid)


def buy_px(r):
    return r.ask - FILL * (r.ask - r.bid)


def expiry(sess, i, e):
    return sess[min(max(np.searchsorted(sess, e, side="right") - 1, i + 2), len(sess) - 1)]


def run(bt, calls, puts, alt=None, trig="sig", dte_alt=7, k2="zero", legs=(0.50, 0.20)):
    """alt None = final wheel; "repair" / "bps" as in the module doc. Returns equity, alt-trade list."""
    t = bt.t["QQQ"]
    S, sess = t.close, [d for d in bt.sessions if d in t.close.index]
    cash, sh, short, basis, eq, trades = 1e6, 0, None, 0.0, {}, []
    sp = None                               # alt structure: dict(kind, legs=[(right, strike, qty)], n, exp_s, ...)
    for i, d in enumerate(sess):
        xp = False
        cash += cash * (bt.rate.get(d, 0) + (0.01 if cash < 0 else 0)) / 252
        if d in t.splits:
            r = t.splits[d]; sh = round(sh * r); basis /= r
            for o in (short, sp):
                if o:
                    o["n"] *= r
                    if "strike" in o:
                        o["strike"] /= r
                    if "legs" in o:
                        o["legs"] = [(a, k / r, q) for a, k, q in o["legs"]]
        if short and d >= short["exp_s"]:
            k, n = short["strike"], short["n"]
            xp = True
            if short["right"] == "P" and S[d] < k:
                cash -= k * 100 * n; sh += 100 * n; basis = k - short["bid"]; xp = False
            elif short["right"] == "C" and S[d] > k:
                cash += k * 100 * n; sh -= 100 * n; xp = False
            short = None
        if sp and d >= sp["exp_s"]:
            n, s = sp["n"], S[d]
            pay = sum(q * max((s - k) if a == "C" else (k - s), 0) for a, k, q in sp["legs"])
            called = False
            if sp["kind"] == "repair" and s > sp["legs"][1][1]:          # one short covered via the long, one calls the shares away
                k1, k2_ = sp["legs"][0][1], sp["legs"][1][1]
                cash += (k2_ - k1) * 100 * n + k2_ * 100 * n; sh -= 100 * n; called = True
            else:
                cash += pay * 100 * n
            sp["out"] = (pay if not called else (k2_ - k1) - (s - k2_)) + sp["net"]   # per share, vs holding naked
            sp["s_end"] = s; trades.append(sp); sp = None; xp = True
        if short and short["right"] == "P" and i + 1 < len(sess) and sess[i + 1] not in t.splits and S[d] < short["spot"]:   # +roll
            q = WH.quote(t, bt, d, short)
            if q is not None and q.ask < short["bid"]:
                qf = WH.fquote(t, bt, sess[i + 1], short)
                if qf is not None:
                    cash -= buy_px(qf) * 100 * short["n"]; short = None
        if short is None and sp is None and i + 1 < len(sess) and sess[i + 1] not in t.splits:
            sig = calls.get(d, False)
            under = sh and S[d] < basis
            use_alt = sh and ((alt == "repair" and under and (sig if trig == "sig" else True)) or (alt == "bps" and sig))
            right = None if use_alt else ("C" if sig else None) if sh else ("P" if puts.get(d, False) else None)
            f = sess[i + (not xp)]
            if use_alt:
                sp = alt_open(t, bt, f, i, sess, sh, basis, alt, dte_alt, k2, legs)
                if sp:
                    cash += sp["net"] * 100 * sp["n"]
            elif right:
                dl = 0.20 if right == "P" else 0.50
                row = pick(t.surface(f, right, bt.rate[f]), dl, 7, (dl - 0.1, dl + 0.1), bt.cfg.costs)
                if row is not None:
                    n = sh // 100 if right == "C" else int(cash // (row.strike * 100))
                    if n:
                        short = dict(right=right, strike=row.strike, expiration=row.expiration, n=n,
                                     exp_s=expiry(sess, i, row.expiration), bid=row.bid, spot=S[f])
                        cash += sell_px(row) * 100 * n
                        if right == "C":
                            trades.append(dict(kind="call", f=f, spot=S[f], net=sell_px(row), strike=row.strike, exp_s=short["exp_s"]))
        opt = 0.0
        if short:
            opt = 100 * short["n"] * (max(short["strike"] - S[d], 0) if short["right"] == "P" else max(S[d] - short["strike"], 0))
        if sp:
            opt -= 100 * sp["n"] * sum(q * max((S[d] - k) if a == "C" else (k - S[d]), 0) for a, k, q in sp["legs"])
        eq[d] = cash + sh * S[d] - opt
    return pd.Series(eq), trades


def alt_open(t, bt, f, i, sess, sh, basis, alt, dte_alt, k2, legs):
    right = "C" if alt == "repair" else "P"
    s = t.surface(f, right, bt.rate[f])
    if s is None or s.empty:
        return None
    s = s[(s.bid > 0) & (s.ask >= s.bid)]
    e = s.expiration.iloc[(s.dte - dte_alt).abs().argmin()]
    g = s[s.expiration == e].set_index("strike").sort_index()
    spot, n = t.close[f], sh // 100
    if not n or g.empty:
        return None
    if alt == "repair":
        k1 = g.index[np.abs(g.index - spot).argmin()]
        hi = g[g.index > k1]
        net = 2 * hi.apply(sell_px, axis=1) - buy_px(g.loc[k1])
        if k2 == "zero":
            ok = net[net >= 0]
            if ok.empty:
                return None
            ku = ok.index.max()                 # highest-strike pair that still costs nothing
        else:
            ku = hi.index[np.abs(hi.index - (spot + basis) / 2).argmin()] if len(hi) else None
            if ku is None:
                return None
        return dict(kind="repair", f=f, spot=spot, basis=basis, n=n, net=net[ku], legs=[("C", k1, 1), ("C", ku, -2)],
                    exp_s=expiry(sess, i, e))
    if legs == "pct":
        kl = g.index[np.abs(g.index - spot).argmin()]; ks = g.index[np.abs(g.index - 0.95 * spot).argmin()]
    else:
        dd = g.delta.abs()
        kl, ks = (dd - legs[0]).abs().idxmin(), (dd - legs[1]).abs().idxmin()
    if ks >= kl:
        return None
    return dict(kind="bps", f=f, spot=spot, n=n, net=sell_px(g.loc[ks]) - buy_px(g.loc[kl]),
                legs=[("P", kl, 1), ("P", ks, -1)], exp_s=expiry(sess, i, e))


def fmt(e, base=None):
    s = WH.stats(e)
    r = (f"CAGR {s['cagr'] * 100:6.2f}% Sharpe {s['sharpe']:.2f} DD {s['max_dd'] * 100:6.1f}% | 2020-22 {s['cagr 2020-22'] * 100:6.2f}% 2023+ {s['cagr 2023+'] * 100:6.2f}%")
    if base is not None:
        b = WH.stats(base)
        r += f" | edge {100 * (s['cagr'] - b['cagr']):+.2f} ({100 * (s['cagr 2020-22'] - b['cagr 2020-22']):+.2f} / {100 * (s['cagr 2023+'] - b['cagr 2023+']):+.2f})"
    return r


def trade_summary(tr, S):
    df = pd.DataFrame(tr)
    if df.empty:
        return "  no trades"
    if (df.kind == "call").all():
        df["s_end"] = [S[x] for x in df.exp_s]
        given = (df.s_end - df.strike).clip(lower=0)
        return (f"  calls n {len(df)}: premium {(df.net / df.spot).mean() * 100:.2f}% of spot, upside given up {(given / df.spot).mean() * 100:.2f}%, "
                f"net {((df.net - given) / df.spot).mean() * 100:+.3f}%/trade, called {(given > 0).mean() * 100:.0f}%")
    out = df.out / df.spot
    k2 = np.array([l[1][1] for l in df.legs])
    msg = (f"  {df.kind.iloc[0]} n {len(df)}: net credit {(df.net / df.spot).mean() * 100:+.2f}% of spot, P&L vs naked shares {out.mean() * 100:+.3f}%/trade "
           f"(median {out.median() * 100:+.3f}%, helps {(out > 0).mean() * 100:.0f}%)")
    if df.kind.iloc[0] == "repair":
        cap = df.s_end > k2
        lost = ((df.s_end - k2).clip(lower=0) / df.spot)
        msg += (f"\n    above upper strike {cap.sum()} ({cap.mean() * 100:.0f}%), upside past it given up {lost[cap].mean() * 100 if cap.any() else 0:.2f}% of spot when hit; "
                f"top-10% rebounds P&L {out[df.s_end / df.spot >= (df.s_end / df.spot).quantile(0.9)].mean() * 100:+.2f}%; "
                f"reached basis {(df.s_end >= df.basis).mean() * 100:.0f}%")
    else:
        prot = np.array([max(l[0][1] - s, 0) - max(l[1][1] - s, 0) for l, s in zip(df.legs, df.s_end)])
        msg += f"\n    paid out {(prot > 0).mean() * 100:.0f}% of trades, mean payout {(prot / df.spot).mean() * 100:.2f}% of spot vs debit {(-df.net / df.spot).mean() * 100:.2f}%"
    return msg


def main():
    global pick
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    WH.pick = pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    blk = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
    calls = WH.rules(bt, "QQQ")["down+intra"]
    ref, _ = WH.wheel(bt, "QQQ", calls, True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=1e6, puts=~blk, fill=0.5)
    base, bt_calls = run(bt, calls, ~blk)
    print(f"wheel.wheel     {fmt(ref)}")
    print(f"re-implemented  {fmt(base)}  (max |diff| {(base - ref).abs().max() / 1e6 * 100:.3f}% of start)")
    S = bt.t["QQQ"].close
    print(trade_summary(bt_calls, S), flush=True)
    for trig in ("sig", "any"):
        for k2 in ("zero", "mid"):
            for dte in (7, 30):
                e, tr = run(bt, calls, ~blk, "repair", trig, dte, k2)
                print(f"\nrepair {trig:3s} {k2:4s} {dte:2d}d  {fmt(e, base)}")
                print(trade_summary([x for x in tr if x["kind"] == "repair"], S), flush=True)
    for legs in ((0.50, 0.20), (0.50, 0.30), "pct"):
        for dte in (7, 30):
            e, tr = run(bt, calls, ~blk, "bps", dte_alt=dte, legs=legs)
            print(f"\nbps {str(legs):11s} {dte:2d}d  {fmt(e, base)}")
            print(trade_summary(tr, S), flush=True)


if __name__ == "__main__":
    main()
