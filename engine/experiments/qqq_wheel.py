"""QQQ wheel: in cash, sell a ~25-delta ~30 DTE put (all cash, secured) when `trigger`; assigned -> sell ~20-delta
~30 DTE calls until called away. Signal at d's close, fill at the next session's bid. Cash earns T-bills. No
dividends on the shares (QQQ ~0.6%/yr), no fees beyond the spread."""
  deck-stack exec backend -- python -m engine.experiments.qqq_wheel
import dataclasses
import numpy as np
import pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest, pick
from engine.config import Config

bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
t, S = bt.t["QQQ"], bt.t["QQQ"].close
sess = [d for d in bt.sessions if d in S.index]
r10, r5 = ind.rsi(t.ind.adj, 10), ind.rsi(t.ind.adj, 5)
x = t.ind
mom = (x.isortino > 0) & (x.rsi > x.rsi_sig)                          # DD score positive, RSI(14) over its signal
dn5, up5 = (r5 < 30) & (r5.shift() >= 30), (r5 > 30) & (r5.shift() <= 30)


def wheel(trigger, run=False, buy=False, pd_=0.25, cd=0.20):
    cash, sh, short, eq, log, inv = 1e6, 0, None, {}, [], 0
    for i, d in enumerate(sess):
        cash *= 1 + bt.rate.get(d, 0) / 252
        if short and d >= short["exp_s"]:                          # expiry: settle on this close
            k, n = short["strike"], short["n"]
            if short["right"] == "P" and S[d] < k:
                cash -= k * 100 * n; sh += 100 * n; log.append((d, "assigned", k))
            elif short["right"] == "C" and S[d] > k:
                cash += k * 100 * n; sh -= 100 * n; log.append((d, "called away", k))
            short = None
        if buy and not sh and short is None and i + 1 < len(sess) and not trigger(d):   # no signal: hold QQQ, never cash
            f = sess[i + 1]; n = int(cash // (S[f] * 100)) * 100
            cash -= n * S[f]; sh += n
        if short is None and i + 1 < len(sess):
            right = ("C" if not (run and mom.get(d, False)) else None) if sh else ("P" if trigger(sess[i]) else None)
            if right:
                f = sess[i + 1]                                     # fill next session
                row = pick(t.surface(f, right, bt.rate[f]), pd_ if right == "P" else cd, 30,
                           (pd_ - 0.1, pd_ + 0.1) if right == "P" else (cd - 0.1, cd + 0.1), bt.cfg.costs)
                if row is not None:
                    n = sh // 100 if right == "C" else int(cash // (row.strike * 100))
                    if n:
                        k = np.searchsorted(sess, row.expiration, side="right") - 1
                        short = dict(right=right, strike=row.strike, n=n, exp_s=sess[max(k, i + 2)], bid=row.bid)
                        cash += row.bid * 100 * n
        opt = 0.0
        if short:                                                   # mark short at intrinsic (lower bound on liability)
            opt = max(short["strike"] - S[d], 0) if short["right"] == "P" else max(S[d] - short["strike"], 0)
            opt *= 100 * short["n"]
        inv += bool(short or sh)
        eq[d] = cash + sh * S[d] - opt
    return pd.Series(eq), log, inv / len(sess)


def stats(e):
    r = e.pct_change().dropna(); yrs = len(r) / 252
    return dict(cagr=(e.iloc[-1] / e.iloc[0]) ** (1 / yrs) - 1, vol=r.std() * 252 ** .5,
                sharpe=r.mean() / r.std() * 252 ** .5, max_dd=(e / e.cummax() - 1).min())


res = {}
for name, trig in {"RSI10<30 wheel": lambda d: r10.get(d, 50) < 30, "RSI5 crosses under 30": lambda d: bool(dn5.get(d, False)),
                  "RSI5 crosses back over 30": lambda d: bool(up5.get(d, False)), "always wheel": lambda d: True}.items():
  for run, buy in ((False, False), (True, False), (True, True)):
    name_ = name + (" +let run" if run else "") + (" +shares when no signal" if buy else "")
    e, log, inv = wheel(trig, run, buy)
    res[name_] = stats(e) | dict(assigned=sum(1 for x in log if x[1] == "assigned"), invested=inv)
    for h, (a, b) in {"2020-22": ("2020", "2022"), "2023+": ("2023", "2026")}.items():
        res[name_][f"cagr {h}"] = stats(e[a:b])["cagr"]
bh = t.ind.adj.reindex(sess)
res["QQQ buy-hold"] = stats(bh) | {f"cagr {h}": stats(bh[a:b])["cagr"] for h, (a, b) in {"2020-22": ("2020", "2022"), "2023+": ("2023", "2026")}.items()}
print(pd.DataFrame(res).T.round(3).to_string())
