"""2026-12-16 list of 10, wheel re-runs (final QQQ wheel and the standalone weekly put-write, see wheel_batch16_common):
  1  put stop at ask >= m x credit: raw vs confirmed only when the put re-priced at today's spot / time left with the
     IV at the sale is also >= m x credit (price-driven loss, not an IV spike); per-stop outcome vs holding to expiry
  2  put strike by implied miss size: digital P(ITM) from neighbouring strikes' mids (dP/dK), miss = mid / digital
     (expected loss given ITM); among 4-10 DTE puts with digital 0.17-0.25 take the smallest or largest miss / strike
  3  covered calls by upside budget: lots and strike with the most credit whose give-up at a +10% rally
     (max(1.1 S - K, 0) x 100 x n) stays <= b x share value; vs covering a fixed fraction of lots at 0.50 delta
  4  put spread (wing) closed on expiry day when the spot sits between the strikes (short leg bought back at the close
     ask, long settles at intrinsic) instead of taking the shares
  7  one exit target for the covered-call position: shares + call bought back together once S - call ask >= (1 + tgt)
     x (spot - credit) at the call's sale; puts resume at once
  8  stock-price floor on the resting put order: paused (no fill, retried next session) when QQQ trades below
     (1 - x) x the signal close during the fill session (wheel pcancel: puts filled at an expiry close are not affected)
 10  leftover shares below one lot (USO 1:8 reverse split 2020-04-28): sell them or top up to a lot vs the old stall
Edge = CAGR over the same strategy at the constant leverage with the same max DD. IS <= 2023, OOS 2024+.
  deck-stack exec backend -- python -m engine.experiments.wheel_batch16a"""
import dataclasses
import numpy as np
import pandas as pd
from engine import vol
from engine.backtest import Backtest, pick
from engine.config import Config
from engine.experiments.wheel import wheel, rules, quote
from engine.experiments.wheel_batch16_common import (bt, t, sess, S, LO, IS, OOS, blk, calls0, run, alone, row, sales,
                                                     exp_session, tstat, every, CAP, miss_table, budget, frac)

H = f"  {'variant':36s} {'all CAGR / Shp / DD':>22s} | {'IS <= 2023':>22s} | {'OOS 2024+':>22s} |     n | matched | edge"
e0, log0 = run()
a0, la0 = alone()
print("=== base"); print(H)
row("final wheel", e0, len(sales(log0)), run); row("standalone put-write", a0, len(sales(la0)), alone)


def iv_at(f, k, exp):
    s = t.surface(f, "P", bt.rate[f])
    m = s[(s.strike == k) & (s.expiration == pd.Timestamp(exp))] if s is not None else []
    return m.iv.iloc[0] if len(m) else np.nan


# ---------------------------------------------------------------- 1
print("\n=== 1 put stop: raw ask trigger vs IV-at-sale confirmation"); print(H)
T = lambda d, o: max((pd.Timestamp(o["expiration"]) - d).days, 0.5) / 365
conf = lambda m: lambda d, o, s: vol.bs_price(s, o["strike"], T(d, o), o["iv"], "P", bt.rate[d]) >= m * o["bid"]
raw = lambda d, o, s: True
for name, fn in (("wheel", run), ("standalone", alone)):
    for m in (2, 3):
        for lab, c in (("raw", raw), ("IV-confirmed", conf(m)), ("below strike (old)", None)):
            e, lg = fn(pstop=(m, False, c) if c else (m, False))
            row(f"{name} {m}x {lab}", e, sum(1 for l in lg if l[1] == "stopped P"), fn)
        # each raw stop: expiry intrinsic - buy-back ask (> 0: the stop saved money), split by whether IV confirms
        e, lg = fn(pstop=(m, False, raw)); o = None; rec = []
        for l in lg:
            if l[1] == "sold P":
                o = dict(strike=l[2], bid=l[3], expiration=l[4], iv=iv_at(l[0], l[2], l[4]))
            elif l[1] == "stopped P" and o:
                d = l[0]; q = t.quote(sess[sess.get_loc(d) + 1], "P", o["strike"], o["expiration"])
                if q and pd.Timestamp(o["expiration"]) <= sess[-1]:   # expiry past the data: no intrinsic to compare
                    rec.append(dict(saved=max(o["strike"] - S[exp_session(o["expiration"])], 0) - q[1], prem=o["bid"],
                                    ok=bool(conf(m)(d, o, S[d]))))
        r = pd.DataFrame(rec)
        for ok, g in r.groupby("ok") if len(r) else ():
            print(f"     {name} {m}x raw stops IV-confirmed={ok}: n {len(g)}, (expiry intrinsic - ask) $/sh {g.saved.mean():+.3f} "
                  f"t {tstat(g.saved):.2f}, / credit {(g.saved / g.prem).mean():+.2f}; recovered (stop cost money) {(g.saved < 0).mean():.0%}")

# ---------------------------------------------------------------- 2
print("\n=== 2 put strike by implied miss size (digital 0.17-0.25, 4-10 DTE)"); print(H)





def by_miss(mode):
    def ch(f, right, surf, sh, cash):
        if right != "P" or surf is None:
            return None
        g = miss_table(surf)
        if not len(g):
            return None
        r = g.loc[g.mk.idxmin()] if mode == "small" else g.loc[g.mk.idxmax()] if mode == "big" else \
            g.loc[((g.dte - 7).abs() * 10 + (g.dig - 0.21).abs()).idxmin()]
        return r, int(cash // (r.strike * 100))
    return ch


for name, fn in (("wheel", run), ("standalone", alone)):
    for mode in ("small", "big", "control 7d dig 0.21"):
        e, lg = fn(choose=by_miss(mode.split()[0]))
        row(f"{name} miss {mode}", e, len(sales(lg)), fn)

# ---------------------------------------------------------------- 3
print("\n=== 3 covered calls: upside budget at +10% vs fixed fraction of lots"); print(H)








for lab, c in [(f"budget {b:.0%}", budget(b)) for b in (0.01, 0.02, 0.03, 0.05)] + [(f"fixed {x:.0%} at 0.50", frac(x)) for x in (0.25, 0.5, 0.75)]:
    e, lg = run(choose=c)
    row(f"wheel {lab}", e, sum(1 for l in lg if l[1] == "sold C"), run)

# ---------------------------------------------------------------- 4
print("\n=== 4 wing put spread: close between strikes on expiry day vs assignment"); print(H)
for w in (0.02, 0.03, 0.05):
    for name, fn in (("wheel", run), ("standalone", alone)):
        for lab, p in (("assign", None), ("close between", (1.0, 0, True))):
            e, lg = fn(wing=(w, every), part=p)
            row(f"{name} wing {w:.0%} {lab}", e, sum(1 for l in lg if l[1] in ("part", "assigned")), fn)
e, lg = run(part=(1.0, 0))
row("wheel no wing, close every ITM put", e, sum(1 for l in lg if l[1] == "part"), run)

# ---------------------------------------------------------------- 7
print("\n=== 7 covered-call position: one net exit target (shares + call together)"); print(H)
for tgt in (0.01, 0.02, 0.03, 0.05):
    def hit(i, d, o, tgt=tgt):
        q = quote(t, bt, d, o)
        return q is not None and S[d] - q.ask >= (1 + tgt) * (o["spot"] - o["bid"])
    e, lg = run(croll=hit, cexit=True)
    row(f"wheel exit at +{tgt:.0%} net", e, sum(1 for l in lg if l[1] == "sold"), run)

# ---------------------------------------------------------------- 8
print("\n=== 8 stock-price floor on the resting put order"); print(H)
# pcancel, not a puts mask: the mask also blocked puts filled at the expiry close (exp_same) with the next session's low
# (look-ahead, RESEARCH_LOG (90)); pcancel only cancels next-session fills, as the resting order would be
nlow = LO.shift(-1)                                         # low of the fill session, indexed on the signal day
for name, fn in (("wheel", run), ("standalone", alone)):
    for x in (None, 0.005, 0.01, 0.015, 0.02):
        c = None if x is None else nlow < S * (1 - x)
        e, lg = fn(pcancel=c)
        s = sales(lg); a = sum(1 for l in lg if l[1] == "assigned")
        row(f"{name} floor {'none' if x is None else f'-{x:.1%}'}", e, len(s), fn)
        print(f"     credit/strike {(s.bid / s.K).mean() * 1e4:.1f} bp, assigned {a} ({a / len(s):.1%}), "
              f"floor days {int(c.sum()) if x else 0}")

# ---------------------------------------------------------------- 10
print("\n=== 10 leftover shares below a lot: USO from 2020-03-02 (1:8 reverse split 2020-04-28)")
bu = Backtest(dataclasses.replace(Config(), universe=('SPY', 'USO')), '2020-03-02')
cu, su = rules(bu, 'USO')['down+intra'], pd.DatetimeIndex(bu.sessions)
from engine.experiments.wheel import stats
for odd in (None, "sell", "top"):
    e, lg = wheel(bu, 'USO', cu, True, 0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, odd=odd)
    s = stats(e.reindex(su).ffill()); st = e.attrs["days_in_shares"]
    print(f"  USO odd={odd!s:5s} {s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}  puts {sum(1 for l in lg if l[1] == 'sold P')}, "
          f"calls {sum(1 for l in lg if l[1] == 'sold C')}, odd fixes {[l for l in lg if str(l[1]).startswith('odd')][:4]}")
bh = bu.t['USO'].ind.adj.reindex(su).dropna()
print(f"  USO buy-hold {stats(bh)['cagr'] * 100:6.2f} / {stats(bh)['sharpe']:.2f} / {stats(bh)['max_dd'] * 100:6.2f}")
