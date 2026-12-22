"""Managed QQQ short strangle (tastytrade-style) vs hold to expiry, with and without an IV-rank gate.
Entry at the month's last close: put + call at DELTA, expiry nearest DTE. Daily at the close:
  take  = buy back both legs when the debit <= 50% of the credit
  time  = close at 21 DTE
  roll  = when one leg's |delta| >= 2x the other's, buy the untested leg back and sell a new one in the same expiry at
          the tested leg's |delta| (max 0.50, strike never crosses the tested strike: no inverted strangle)
  stop  = close both legs when the close touches a strike;  touch = roll the untested leg (as above) at a strike touch
  out   = at a touch, close both and open a fresh DELTA strangle ~DTE out (max 3);  both = at 2x delta, re-centre both
          legs at DELTA in the same expiry
Sells at the bid, buys at the ask, $0.65/contract. Missing quote: max(intrinsic, last ask seen), counted (missing deep
ITM legs are the big-move days). Settles at intrinsic on the expiry close. Return per trade on entry spot, 1x notional.
IS <= 2023, OOS 2024+. Run: DTE=45 DELTA=0.16 python -m engine.experiments.qqq_strangle_managed
TK=SPY|IWM|GLD|TLT runs another underlying (IV rank from its Cboe index); DELTA=0.5 = straddle, TAKE=0.25 tasty's straddle exit."""
import os
import numpy as np
import pandas as pd
from engine import data
from engine.backtest import Backtest, Ticker, pick
from engine.experiments.income_etfs import total_return

DTE, DELTA = int(os.environ.get("DTE", 45)), float(os.environ.get("DELTA", 0.16))
TK, TAKE = os.environ.get("TK", "QQQ"), float(os.environ.get("TAKE", 0.5))
IVX = {"QQQ": "VXNCLS", "SPY": "VIXCLS", "IWM": "RVXCLS", "GLD": "GVZCLS", "TLT": "VXTLTCLS"}[TK]
bt = Backtest(universe=[TK])
cfg = bt.cfg
fee = cfg.costs.option_per_contract / 100
t = Ticker(TK, bt.spy_close, cfg, range(bt.sessions[0].year, bt.sessions[-1].year + 1))
idx = t.close.index
vxn = data.fred(IVX).squeeze().astype(float).dropna()
lo, hi = vxn.rolling(252).min(), vxn.rolling(252).max()
ivr = ((vxn - lo) / (hi - lo) * 100).reindex(idx).ffill()
missing = [0]


def row(d, right, strike, exp):
    s = t.surface(d, right, bt.rate.get(d, 0))
    if s is None:
        return None
    m = s[(s.strike == strike) & (s.expiration == exp)]
    return None if m.empty else m.iloc[0]


def ask(d, leg):
    q = t.quote(d, leg["right"], leg["strike"], leg["exp"])
    X = t.close[d]
    intr = max(leg["strike"] - X, 0) if leg["right"] == "P" else max(X - leg["strike"], 0)
    if q is None or q[1] <= 0:
        missing[0] += 1
        return max(intr, leg["ask"])
    leg["ask"] = q[1]
    return q[1]


def sell(d, right, delta, exp=None, limit=None):
    s = t.surface(d, right, bt.rate.get(d, 0))
    if s is None:
        return None
    if exp is not None:
        s = s[s.expiration == exp]
        if limit is not None:                              # never cross the tested strike
            s = s[s.strike >= limit] if right == "P" else s[s.strike <= limit]
    r = pick(s, delta, DTE if exp is None else int((exp - d).days), (0.03, 0.55), cfg.costs)
    if r is None:
        return None
    return dict(right=right, strike=r.strike, exp=r.expiration, ask=r.ask), r.bid - fee


def run(d0, take, time, roll):
    S0 = t.close[d0]
    P, C = sell(d0, "P", DELTA), sell(d0, "C", DELTA)
    if P is None or C is None or P[0]["exp"] != C[0]["exp"]:
        return None
    legs, cash = {"P": P[0], "C": C[0]}, P[1] + C[1]
    exp, rolls = P[0]["exp"], 0
    for d in idx[idx.get_loc(d0) + 1:]:
        if d >= exp:                                       # settle at the expiry close (or the last close before it)
            X = t.close[d] if d == exp else t.close[idx[idx.get_loc(d) - 1]]
            cash -= max(legs["P"]["strike"] - X, 0) + max(X - legs["C"]["strike"], 0)
            return cash / S0, rolls, "expiry"
        debit = ask(d, legs["P"]) + ask(d, legs["C"]) + 2 * fee
        if take and debit <= (1 - TAKE) * cash:          # cash = net credit incl. rolls
            return (cash - debit) / S0, rolls, "take"
        if time and (exp - d).days <= 21:
            return (cash - debit) / S0, rolls, "21dte"
        if not roll:
            continue
        X = t.close[d]
        touch = "P" if X <= legs["P"]["strike"] else "C" if X >= legs["C"]["strike"] else None
        if roll == "stop" and touch:                       # close both legs at the touch
            return (cash - debit) / S0, rolls, "stop"
        if roll == "out" and touch and rolls < 3:          # close both, re-open a fresh DELTA strangle ~DTE out
            P, C = sell(d, "P", DELTA), sell(d, "C", DELTA)
            if P and C and P[0]["exp"] == C[0]["exp"] and P[0]["exp"] > exp:
                cash += P[1] + C[1] - debit
                legs, exp, rolls = {"P": P[0], "C": C[0]}, P[0]["exp"], rolls + 1
            continue
        rp, rc = row(d, "P", legs["P"]["strike"], exp), row(d, "C", legs["C"]["strike"], exp)
        if rp is None or rc is None:
            continue
        dp, dc = abs(rp.delta), abs(rc.delta)
        if roll == "both" and max(dp, dc) >= 2 * min(dp, dc):  # re-centre both legs at DELTA, same expiry
            P, C = sell(d, "P", DELTA, exp), sell(d, "C", DELTA, exp)
            if P and C and (P[0]["strike"], C[0]["strike"]) != (legs["P"]["strike"], legs["C"]["strike"]):
                cash += P[1] + C[1] - debit
                legs, rolls = {"P": P[0], "C": C[0]}, rolls + 1
            continue
        trig = touch if roll == "touch" else ("P" if dp > dc else "C") if roll == "delta2x" and max(dp, dc) >= 2 * min(dp, dc) and min(dp, dc) < 0.5 else None
        if trig:                                           # roll the untested leg to the tested leg's delta
            u = "C" if trig == "P" else "P"
            new = sell(d, u, min(max(dp, dc), 0.5), exp, legs[trig]["strike"])
            if new is not None and new[0]["strike"] != legs[u]["strike"]:
                cash -= ask(d, legs[u]) + fee
                legs[u], cash, rolls = new[0], cash + new[1], rolls + 1
    return None


entries = [d for d, n in zip(idx[:-1], idx[1:]) if n.month != d.month and d in t.chain and not np.isnan(ivr.get(d, np.nan))]
variants = {"hold to expiry": (0, 0, 0), f"take {TAKE:.0%}": (1, 0, 0), "take + 21 DTE": (1, 1, 0), "roll only": (0, 0, "delta2x"),
            "take + 21 DTE + roll": (1, 1, "delta2x")} | {f"{k}{n}": (tk, 0, k) for k in ("stop", "touch", "out", "both")
                                                           for n, tk in (("", 0), (" + take", 1))}
rows = []
for d in entries:
    for name, v in variants.items():
        r = run(d, *v)
        if r is not None:
            rows.append(dict(d=d, v=name, ret=r[0], rolls=r[1], exit=r[2], ivr=ivr[d]))
df = pd.DataFrame(rows)
_dst = data.ROOT / f"{TK.lower()}_strangle_managed_{DTE}_{DELTA}_{TAKE}.csv"
_tmp = str(_dst) + ".tmp"
df.to_csv(_tmp, index=False)
os.replace(_tmp, _dst)


def stats(r):
    eq = (1 + r).cumprod()
    return (f"CAGR {(eq.iloc[-1] ** (12 / len(r)) - 1) * 100:5.1f}%  Sharpe {r.mean() / r.std() * np.sqrt(12):5.2f}  "
            f"DD {(eq / eq.cummax().clip(lower=1) - 1).min() * 100:6.1f}%")


print(f"{TK} {DELTA}d strangle {DTE} DTE, monthly, {df.d.min().date()}..{df.d.max().date()}; missing quotes priced: {missing[0]}"
      f"\n  [book: month return, 0 when gated out | IS <=2023 | OOS 2024+]")
for gate, m in [("all", lambda g: g.ivr > -1), ("IVR > 50", lambda g: g.ivr > 50), ("IVR < 30", lambda g: g.ivr < 30)]:
    print(f" {gate}")
    for name in variants:
        g = df[df.v == name].set_index("d")
        r = g.ret.where(m(g), 0.0)
        IS = r.index <= "2023-12-31"
        k = g[m(g)]
        print(f"  {name:22s} n {len(k):3d} mean {k.ret.mean() * 100:+.2f}% win {(k.ret > 0).mean() * 100:3.0f}% worst {k.ret.min() * 100:5.1f}%"
              f" rolls {k.rolls.mean():.1f} | {stats(r)} | IS {stats(r[IS])} | OOS {stats(r[~IS])}")
q = total_return(TK, "2019-01-01")[0].reindex([d for d in entries])   # with dividends (ind.adj is split-only).pct_change().shift(-1).dropna()
print(f" {TK} buy & hold monthly: {stats(q)}")
print(" exits (all):", df.groupby("v").exit.value_counts().unstack(fill_value=0).to_dict("index"))
