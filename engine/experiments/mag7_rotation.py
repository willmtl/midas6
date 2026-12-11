"""Mag 7 RSI rotation, one position at a time with all the capital: flat -> on a Mag 7 name whose RSI(14) crossed
down through its EMA signal while below 50, sell a ~30 DTE put (cash-secured; several signals: the highest DD Independent
score); assigned -> hold, sell a ~20-delta ~30 DTE call once RSI(14) >= 70; called away -> flat, the next put must be
on another name. A put that expires worthless -> flat, wait for the next signal. Signal at d's close, fill at the next
session's bid; expiry settles on the close. Cash earns T-bills; no dividends; shorts marked at intrinsic.
Put DTE: 30, 7 (weekly), or "vol" = 7 while the name's 20-day realized vol is above its 1-year median, else 30.
Resell: holding shares (an open call too, if it is in profit), the entry signal fires again on the name and the close is above the assigned
strike minus the put premium -> sell the shares at the next session's close (buy the call back at its ask), go flat and sell a fresh put.
Bear: puts drop to 0.15 delta while SPY's regime is bear/strong_bear. Intra: the signal session must close below its open.
when: a test on the put's fill day (weekday, day of month); a signal then stays armed for 5 sessions until an allowed day.
names: the rotation basket (OTHERS = the non-Mag 7 stocks, an out-of-sample check of rules picked on Mag 7).
Call: "rsi" = sell once RSI(14) >= 70; "dd" = sell while the DD Independent score < 0 (hold while >= 0).
  deck-stack exec backend -- python -m engine.experiments.mag7_rotation"""
import dataclasses
import numpy as np
import pandas as pd
from engine.backtest import Backtest, pick
from engine.config import Config
from engine.experiments.wheel import quote, stats
from engine.run import OUT

MAG7 = ("AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "TSLA")
OTHERS = ("AMD", "AVGO", "MU", "JPM", "GS", "BAC", "V", "XOM", "CVX", "UNH", "LLY", "ABBV", "JNJ", "WMT", "COST", "KO", "CAT", "GE", "HD")


def rotate(bt, pdl=0.25, cd=0.20, ob=70, dte=30, call="rsi", resell=False, names=MAG7, bear=False, intra=False, when=None):
    sig, hv, armed = {}, {}, {}
    weak = bt.regime.isin(("bear", "strong_bear"))
    for k in names:
        x = bt.t[k].ind
        rv = x.adj.pct_change().rolling(20).std()
        hv[k] = rv > rv.rolling(252).median()
        sig[k] = (x.rsi < x.rsi_sig) & (x.rsi.shift() >= x.rsi_sig.shift()) & (x.rsi < 50)
        if intra:
            sig[k] &= x.adj < bt.t[k].bars.adj_open
        armed[k] = sig[k].astype(int).rolling(5, min_periods=1).max().astype(bool) if when else sig[k]
    sess, cash, tk, sh, short, last, eq, log, inv, basis = bt.sessions, 1e6, None, 0, None, None, {}, [], 0, 0
    for i, d in enumerate(sess):
        cash *= 1 + bt.rate.get(d, 0) / 252
        t = bt.t[tk] if tk else None
        if t and d in t.splits:
            r = t.splits[d]; sh = round(sh * r)
            if short:
                short["strike"] /= r; short["n"] *= r
            basis /= r
        S = t.close.get(d) if t else None
        if short and d >= short["exp_s"]:                          # expiry: settle on this close
            k, n = short["strike"], short["n"]
            if short["right"] == "P" and S < k:
                cash -= k * 100 * n; sh += 100 * n; log.append((d, tk, "assigned")); basis = k - short["bid"]
            elif short["right"] == "C" and S > k:
                cash += k * 100 * n; sh -= 100 * n; log.append((d, tk, "called away")); last = tk
            short = None
            if not sh:
                tk = t = None
        if resell and sh and i + 1 < len(sess) and sess[i + 1] not in t.splits and sig[tk].get(d, False) and S > basis:
            q = quote(t, bt, d, short) if short else None
            qf = quote(t, bt, sess[i + 1], short) if q is not None and q.ask < short["bid"] else None   # call in profit
            if short is None or qf is not None:
                cash += sh * t.close[sess[i + 1]] - (qf.ask * 100 * short["n"] if short else 0)
                sh, short = 0, None; log.append((d, tk, "sold")); tk = t = None
        if short is None and i + 1 < len(sess):
            f = sess[i + 1]                                         # fill next session
            if sh:
                right = "C" if (t.ind.rsi.get(d, 0) >= ob if call == "rsi" else t.ind.isortino.get(d, 0) < 0) else None
            else:
                c = [k for k in names if k != last and armed[k].get(d, False) and (when is None or when(f)) and f in bt.t[k].close.index]
                tk = max(c, key=lambda k: bt.t[k].ind.isortino.get(d, -9)) if c else None
                t, right = (bt.t[tk], "P") if tk else (None, None)
            if right and f not in t.splits:                         # no fills on a split day
                dl = (0.15 if bear and weak.get(d, False) else pdl) if right == "P" else cd
                days = 30 if right == "C" else (7 if hv[tk].get(d, False) else 30) if dte == "vol" else dte
                row = pick(t.surface(f, right, bt.rate[f]), dl, days, (dl - 0.1, dl + 0.1), bt.cfg.costs)
                n = 0 if row is None else sh // 100 if right == "C" else int(cash // (row.strike * 100))
                if n:
                    k = np.searchsorted(sess, row.expiration, side="right") - 1
                    short = dict(right=right, strike=row.strike, n=n, bid=row.bid, expiration=row.expiration, exp_s=sess[min(max(k, i + 2), len(sess) - 1)])
                    cash += row.bid * 100 * n
            if not sh and short is None:
                tk = t = None
        S = t.close.get(d) if t else None
        opt = 0.0
        if short:                                                   # mark short at intrinsic (lower bound on liability)
            opt = max(short["strike"] - S, 0) if short["right"] == "P" else max(S - short["strike"], 0)
            opt *= 100 * short["n"]
        eq[d] = cash + (sh * S if sh else 0) - opt
        inv += bool(sh or short)
    return pd.Series(eq), log, inv / len(sess)


if __name__ == "__main__":
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ") + MAG7 + OTHERS), "2020-03-02")
    res, logs = {}, {}
    WHEN = {"any day": None, **{f"fill {n}": (lambda f, w=w: f.weekday() == w) for w, n in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri"))},
            "fill days 1-7": lambda f: f.day <= 7, "fill days 8-21": lambda f: 8 <= f.day <= 21, "fill days 22+": lambda f: f.day >= 22}
    grid = [(u, p, t_, w) for u in ("Mag 7", "others") for p, t_ in ((0.25, 7), (0.40, "vol")) for w in WHEN]
    for u, pdl, dte, w in grid:
        e, log, inv = rotate(bt, pdl, dte=dte, resell=True, names=MAG7 if u == "Mag 7" else OTHERS, when=WHEN[w])
        name = f"{u}: put {pdl:.2f}d {dte}DTE; call RSI>=70; resell; {w}"
        res[name] = stats(e) | {k: sum(1 for l in log if l[2] == k) for k in ("assigned", "called away", "sold")} | dict(invested=inv)
        logs[name] = log
    for u, nm in (("Mag 7", MAG7), ("others", OTHERS)):
        adj = pd.DataFrame({k: bt.t[k].ind.adj for k in nm}).reindex(bt.sessions)
        res[f"{u} equal weight (daily)"] = stats((1 + adj.pct_change().mean(axis=1).fillna(0)).cumprod())
    res["QQQ buy-hold"] = stats(bt.t["QQQ"].ind.adj.reindex(bt.sessions).dropna())
    df = pd.DataFrame(res).T
    out = OUT / "mag7_rotation"; out.mkdir(parents=True, exist_ok=True)
    df.to_csv(out / "results.csv")
    pd.DataFrame([(n,) + l for n, lg in logs.items() for l in lg], columns=["variant", "day", "tk", "event"]).to_csv(out / "trades.csv", index=False)
    print(df.round(3).to_string())
