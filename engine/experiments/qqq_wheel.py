"""QQQ wheel: in cash, sell a ~25-delta ~30 DTE put (all cash, secured) when `trigger`; assigned -> sell ~20-delta
~30 DTE calls until called away. Signal at d's close, fill at the next session's bid. Cash earns T-bills. No
dividends on the shares (QQQ ~0.6%/yr), no fees beyond the spread.
  deck-stack exec backend -- python -m engine.experiments.qqq_wheel"""
import dataclasses
import numpy as np
import pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest, pick
from engine.config import Config
from engine.experiments.income_etfs import total_return

bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
t, S = bt.t["QQQ"], bt.t["QQQ"].close
sess = [d for d in bt.sessions if d in S.index]
r10, r5 = ind.rsi(t.ind.adj, 10), ind.rsi(t.ind.adj, 5)
x = t.ind
mom = (x.isortino > 0) & (x.rsi > x.rsi_sig)                          # DD score positive, RSI(14) over its signal
dn5, up5 = (r5 < 30) & (r5.shift() >= 30), (r5 > 30) & (r5.shift() <= 30)


def wheel(trigger, run=False, buy=False, pd_=0.25, cd=0.20):
    cash, sh, short, eq, log, inv, pend, fill = 1e6, 0, None, {}, [], 0, False, None
    hold = mom if run is True else run                              # run: True = momentum, or a Series of no-call days
    for i, d in enumerate(sess):
        cash *= 1 + bt.rate.get(d, 0) / 252
        if fill:                                                    # yesterday's order fills now: credit on f, the chain's day
            short, fill = fill, None
            cash += short["bid"] * 100 * short["n"]
        if short and d >= short["exp_s"]:                          # expiry: settle on this close
            k, n = short["strike"], short["n"]
            if short["right"] == "P" and S[d] < k:
                cash -= k * 100 * n; sh += 100 * n; log.append((d, "assigned", k))
            elif short["right"] == "C" and S[d] > k:
                cash += k * 100 * n; sh -= 100 * n; log.append((d, "called away", k))
            short = None
        if pend and not sh and short is None:                       # yesterday's no-signal buy fills at this close
            n = int(cash // (S[d] * 100)) * 100
            cash -= n * S[d]; sh += n
        pend = buy and not sh and short is None and i + 1 < len(sess) and not trigger(d)   # no signal: hold QQQ, never cash
        if short is None and i + 1 < len(sess):
            right = ("C" if not (run is not False and hold.get(d, False)) else None) if sh else ("P" if trigger(sess[i]) else None)
            if right:
                f = sess[i + 1]                                     # fill next session
                dl = (pd_(d) if callable(pd_) else pd_) if right == "P" else cd
                row = pick(t.surface(f, right, bt.rate[f]), dl, 30, (dl - 0.1, dl + 0.1), bt.cfg.costs)
                if row is not None:
                    n = sh // 100 if right == "C" else int(cash // (row.strike * 100))
                    if n:
                        k = np.searchsorted(sess, row.expiration, side="right") - 1
                        fill = dict(right=right, strike=row.strike, n=n, exp_s=xe if (xe := pd.Timestamp(row.expiration)) > sess[-1] else sess[min(max(k, i + 2), len(sess) - 1)], bid=row.bid)   # past the data end: left open (marked), never settled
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
                sharpe=r.mean() / r.std() * 252 ** .5, max_dd=(e / e.cummax().clip(lower=e.iloc[0]) - 1).min())


half = lambda s, a, b: pd.concat([s[s.index < a].iloc[-1:], s[a:b]])   # window from the prior year-end close


if __name__ == "__main__":
  res = {}
  for name, trig in {"RSI10<30 wheel": lambda d: r10.get(d, 50) < 30, "RSI5 crosses under 30": lambda d: bool(dn5.get(d, False)),
                    "RSI5 crosses back over 30": lambda d: bool(up5.get(d, False)), "always wheel": lambda d: True}.items():
    for run, buy in ((False, False), (True, False), (True, True)):
      name_ = name + (" +let run" if run else "") + (" +shares when no signal" if buy else "")
      e, log, inv = wheel(trig, run, buy)
      res[name_] = stats(e) | dict(assigned=sum(1 for x in log if x[1] == "assigned"), invested=inv)
      for h, (a, b) in {"2020-22": ("2020", "2022"), "2023+": ("2023", "2026")}.items():
          res[name_][f"cagr {h}"] = stats(half(e, a, b))["cagr"]
  for lo, hi in ((0.15, 0.40), (0.25, 0.40), (0.50, 0.50), (0.60, 0.60), (0.70, 0.70), (0.50, 0.70)):  # always a short put; delta follows RSI(10); >=0.5 = let it assign
      for run in (False, True):
          name_ = f"put {hi:.2f}d if RSI10<30 else {lo:.2f}d" + (" +let run" if run else "")
          e, log, inv = wheel(lambda d: True, run, pd_=lambda d, lo=lo, hi=hi: hi if r10.get(d, 50) < 30 else lo)
          res[name_] = stats(e) | dict(assigned=sum(1 for x in log if x[1] == "assigned"), invested=inv)
          for h, (a, b) in {"2020-22": ("2020", "2022"), "2023+": ("2023", "2026")}.items():
              res[name_][f"cagr {h}"] = stats(half(e, a, b))["cagr"]
  down = (x.adj < x.ema50) & (x.isortino < 0)                       # calls only in a downtrend
  never = pd.Series(True, x.index)
  for dl, hold, lbl in [(dl, h, l) for dl in (0.25, 0.50, 0.70) for h, l in ((~down, "calls only below EMA50 & DD<0"), (never, "never calls"))]:
      e, log, inv = wheel(lambda d: True, hold, pd_=dl)
      name_ = f"put {dl:.2f}d, {lbl}"
      res[name_] = stats(e) | dict(assigned=sum(1 for x_ in log if x_[1] == "assigned"), invested=inv)
      for h, (a, b) in {"2020-22": ("2020", "2022"), "2023+": ("2023", "2026")}.items():
          res[name_][f"cagr {h}"] = stats(half(e, a, b))["cagr"]
  bh = total_return("QQQ", "2019-01-01")[0].reindex(sess)   # buy-hold with dividends (ind.adj is split-only)
  res["QQQ buy-hold"] = stats(bh) | {f"cagr {h}": stats(half(bh, a, b))["cagr"] for h, (a, b) in {"2020-22": ("2020", "2022"), "2023+": ("2023", "2026")}.items()}
  print(pd.DataFrame(res).T.round(3).to_string())
