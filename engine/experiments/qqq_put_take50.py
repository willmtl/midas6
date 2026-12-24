"""Standalone cash-secured QQQ short put, 0.20 delta: take profit at 50% of the credit and/or stop at the breakeven
(QQQ <= strike - credit: buy back at the ask), then sell a new 0.20d put the same close, vs hold to expiry (then sell a new
one at the expiry close). EOD = checked at the close; 5m = checked on cached 5-min NBBO + QQQ 5-min lows (fill at the
ask on the snapshot after the trigger bar; re-sell still at the close; no 5-min file = EOD check, counted).
DAYS=1: on session k after the sale, QQQ move vs the entry close = up (>= +b), down (<= -b) or flat; each class either
closes + re-sells or holds to expiry; band None = price structure of the k sessions since the sale: every day a
higher high + higher low = up, every day a lower high + lower low = down, else flat; grid k / b / actions, ranked on IS Sharpe, OOS shown (best-of-N selection).
MOVE=1: exit on QQQ's close vs the entry close instead (up >= +x% take, down <= -y% stop), grid of x / y. One put at a time, contracts = equity / strike
(fractional, 1x cash-secured), collateral earns the 3m T-bill. Sells at the bid, buys at the ask, $0.65/contract;
settled at intrinsic on the expiry close (cash, no shares). Daily mark at the ask; missing quote = max(intrinsic, last
ask), counted. IS <= 2023, OOS 2024+. Run: python -m engine.experiments.qqq_put_take50"""
import os
import numpy as np
import pandas as pd
from engine import data
from engine.backtest import Backtest, Ticker, pick
from engine.experiments.income_etfs import total_return

bt = Backtest(universe=["QQQ"])
cfg = bt.cfg
fee = cfg.costs.option_per_contract / 100
t = Ticker("QQQ", bt.spy_close, cfg, range(bt.sessions[0].year, bt.sessions[-1].year + 1))
idx = t.close.index[t.close.index >= min(t.chain)]
bars = data.bars("QQQ").reindex(idx)
hh = ((bars.high > bars.high.shift()) & (bars.low > bars.low.shift())).to_numpy()   # raw prices: splits fall outside 2020+
ll = ((bars.high < bars.high.shift()) & (bars.low < bars.low.shift())).to_numpy()


def intraday(d, pos, take, stop):
    """First 5-min exit price (ask) for the held put on day d, None if no trigger, False if no 5-min data."""
    f = data.ROOT / f"chain5m/QQQ/{d:%Y%m%d}_{pos['exp']:%Y%m%d}.parquet"
    if not f.exists():
        return False
    c = pd.read_parquet(f)
    c = c[(c.strike == pos["K"]) & (c.right == "P") & (c.ask > 0)].set_index("timestamp").ask
    low = data.bars_5m("QQQ", d.date().isoformat()).low if stop else pd.Series(dtype=float)
    for ts, a in c.items():
        hit = stop and (low[(low.index < ts) & (low.index >= ts - pd.Timedelta(minutes=5))] <= pos["K"] - pos["credit"]).any()
        if hit or (take and a + fee <= 0.5 * pos["credit"]):
            return a
    return None


def run(dte, take, stop=0, fill="eod", up=0, dn=0, rule=None):
    E, pos, eq, missing, n, ntake, nstop, nofile = 1.0, None, {}, 0, 0, 0, 0, 0
    for i, d in enumerate(idx):
        X = t.close[d]
        if i:
            E += E * bt.rate[idx[i - 1]] * (d - idx[i - 1]).days / 365
        if pos is not None:
            intr = max(pos["K"] - X, 0)
            if d >= pos["exp"] or (i + 1 < len(idx) and idx[i + 1] > pos["exp"]):   # expiry close, or the last session before a holiday expiry
                E -= pos["q"] * intr
                pos = None
            else:
                q = t.quote(d, "P", pos["K"], pos["exp"])
                if q is None or q[1] <= 0:
                    missing += 1
                else:
                    pos["ask"] = q[1]
                a = max(intr, pos["ask"])
                hit = stop and X <= pos["K"] - pos["credit"]
                out = hit or (take and a + fee <= 0.5 * pos["credit"])
                if up or dn:                                   # price-move exits replace the option-price rules
                    hit = bool(dn) and X <= pos["S"] * (1 - dn)
                    out = hit or (bool(up) and X >= pos["S"] * (1 + up))
                if rule:                                       # (k, band, (close if up, if flat, if down))
                    k, b, act = rule
                    r_ = X / pos["S"] - 1
                    if b is None:
                        w = slice(pos["i"] + 1, i + 1)
                        c = 0 if hh[w].all() else 2 if ll[w].all() else 1
                    elif b == "rand":                          # placebo: day-k close with prob act
                        c, act = 2, (0, 0, rng.random() < act)
                    else:
                        c = 0 if r_ >= b else 2 if r_ <= -b else 1
                    out = i - pos["i"] == k and act[c]
                    hit = out and c == 2
                if fill == "5m" and (take or stop):
                    x = intraday(d, pos, take, stop)
                    if x is False:
                        nofile += 1                            # no 5-min file: EOD check
                    else:
                        out = x is not None
                        a, hit = (x, x + fee > 0.5 * pos["credit"]) if out else (a, False)
                if out:
                    E -= pos["q"] * (a + fee)
                    pos, ntake, nstop = None, ntake + (not hit), nstop + bool(hit)
        if pos is None:
            r = pick(t.surface(d, "P", bt.rate[d]), 0.20, dte, (0.10, 0.30), cfg.costs)
            if r is not None:
                q = E / r.strike
                E += q * (r.bid - fee)
                pos, n = dict(i=i, S=X, K=r.strike, exp=r.expiration, q=q, ask=r.ask, credit=r.bid - fee), n + 1
        eq[d] = E - (pos["q"] * max(max(pos["K"] - X, 0), pos["ask"]) if pos else 0)
    return pd.Series(eq), n, ntake, nstop, missing, nofile


def stats(eq):
    r = eq.pct_change().dropna()
    yrs = (eq.index[-1] - eq.index[0]).days / 365.25
    return (f"CAGR {((eq.iloc[-1] / eq.iloc[0]) ** (1 / yrs) - 1) * 100:5.1f}%  Sharpe {r.mean() / r.std() * np.sqrt(252):5.2f}  "
            f"DD {(eq / eq.cummax() - 1).min() * 100:6.1f}%")


def oos(eq):   # OOS from the last IS close, so the first 2024 session's return counts
    return eq[eq.index >= eq.index[eq.index < "2024-01-01"][-1]]


qqq = total_return("QQQ", "2019-01-01")[0].reindex(idx)   # with dividends (ind.adj is split-only)
print(f"QQQ cash-secured 0.20d short put, {idx[0].date()}..{idx[-1].date()}  [all | IS <=2023 | OOS 2024+]")
print(f"  QQQ buy & hold          {stats(qqq)} | {stats(qqq[:'2023-12-31'])} | {stats(oos(qqq))}")
if os.environ.get("DAYS"):
    import itertools
    hold = run(7, 0)[0]
    print(f"   7 DTE hold to expiry        {stats(hold)} | {stats(hold[:'2023-12-31'])} | {stats(oos(hold))}")
    res = []
    for k, b, act in itertools.product((1, 2, 3, 4), (0.005, 0.01, 0.02, 0.03, 0.05, None), itertools.product((0, 1), repeat=3)):
        if any(act):
            eq, n, nt, ns, m, nf = run(7, 0, rule=(k, b, act))
            r = eq.pct_change().dropna()
            sr = lambda x: x.mean() / x.std() * np.sqrt(252)
            res.append((sr(r[:'2023-12-31']), sr(r['2024-01-01':]), k, b, act, eq, nt + ns))
    res.sort(key=lambda x: -x[0])
    rng = np.random.default_rng(0)
    real = [x for x in res if x[2:5] == (1, 0.01, (0, 0, 1))][0]
    null = []
    for _ in range(100):                                      # same exit rate as the day-1 -1% rule, random days
        r = run(7, 0, rule=(1, "rand", real[6] / 363))[0].pct_change().dropna()
        null.append(r.mean() / r.std() * np.sqrt(252))
    rr = real[5].pct_change().dropna()
    print(f"  day-1 -1% close placebo: Sharpe {rr.mean() / rr.std() * np.sqrt(252):.2f} vs random median {np.median(null):.2f}"
          f" p {np.mean(np.array(null) >= rr.mean() / rr.std() * np.sqrt(252)):.2f}")
    for si, so, k, b, act, eq, ex in res:                     # structure rules on their own
        if b is None and si >= sorted(x[0] for x in res if x[3] is None)[-5]:
            print(f"   structure day {k} {act} IS {si:.2f} OOS {so:.2f} exits {ex}")
    print(f"  {len(res)} rules; OOS Sharpe of the IS-best 10 vs all: median {np.median([x[1] for x in res]):.2f}")
    for si, so, k, b, act, eq, ex in res[:10]:
        a = "/".join(f"{c}:{'close' if v else 'hold'}" for c, v in zip(("up", "flat", "down"), act))
        print(f"   day {k} band {'HH/LL' if b is None else f'{b * 100:.1f}%'} {a:28s} {stats(eq)} | {stats(eq[:'2023-12-31'])} | {stats(oos(eq))} | exits {ex}")
    raise SystemExit
if os.environ.get("MOVE"):
    for dte in (7, 14, 30):
        for up in (0, 0.01, 0.02, 0.03, 0.05):
            for dn in (0, 0.01, 0.02, 0.03, 0.05):
                if not (up or dn):
                    continue
                eq, n, nt, ns, m, nf = run(dte, 0, 0, "eod", up, dn)
                print(f"  {dte:2d} DTE up +{up * 100:.0f}% down -{dn * 100:.0f}%  {stats(eq)} | {stats(eq[:'2023-12-31'])} | "
                      f"{stats(oos(eq))} | puts {n} takes {nt} stops {ns}", flush=True)
    raise SystemExit
modes = {"hold to expiry": (0, 0, "eod"), "take 50% EOD": (1, 0, "eod"), "stop EOD": (0, 1, "eod"),
         "take + stop EOD": (1, 1, "eod"), "take 50% 5m": (1, 0, "5m"), "stop 5m": (0, 1, "5m"), "take + stop 5m": (1, 1, "5m")}
for dte in (7, 14, 30, 45):
    for name, v in modes.items():
        eq, n, nt, ns, m, nf = run(dte, *v)
        print(f"  {dte:2d} DTE {name:16s} {stats(eq)} | {stats(eq[:'2023-12-31'])} | {stats(oos(eq))} | "
              f"puts {n} takes {nt} stops {ns} missing {m} no5m {nf}", flush=True)
