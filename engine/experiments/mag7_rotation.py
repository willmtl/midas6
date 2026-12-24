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
ath: distance below the all-time high (adj close since 2019): "near" = puts only within 10% of it, "far" = only 20%+
below, "rank" = pick the candidate closest to it (instead of the best DD score), "delta" = 0.40-delta put when 20%+ below.
same: fill on the signal session's close (as if the signal were read at ~15:45 and traded before the bell; slightly
optimistic: assumes the 15:45 reading matches the close) instead of the next session.
names: the rotation basket (OTHERS = the non-Mag 7 stocks, an out-of-sample check of rules picked on Mag 7).
Call: "rsi" = sell once RSI(14) >= 70; "dd" = sell while the DD Independent score < 0 (hold while >= 0).
  deck-stack exec backend -- python -m engine.experiments.mag7_rotation"""
import os
import dataclasses
import numpy as np
import pandas as pd
from engine.backtest import Backtest, pick
from engine.config import Config
from engine.experiments.wheel import fquote, quote, stats
from engine.run import OUT

MAG7 = ("AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "TSLA")
OTHERS = ("AMD", "AVGO", "MU", "JPM", "GS", "BAC", "V", "XOM", "CVX", "UNH", "LLY", "ABBV", "JNJ", "WMT", "COST", "KO", "CAT", "GE", "HD")


def _exp_s(sess, exp, lo):
    """Settlement session of an option expiring `exp` opened so it settles no earlier than sess[lo]. An expiry past the data
    end returns the expiry itself, so `d >= exp_s` never fires: left open (marked at intrinsic), never settled at the last close."""
    xe = pd.Timestamp(exp)
    if xe > sess[-1]:
        return xe
    return sess[min(max(np.searchsorted(sess, xe, side="right") - 1, lo), len(sess) - 1)]


def rotate(bt, pdl=0.25, cd=0.20, ob=70, dte=30, call="rsi", resell=False, names=MAG7, bear=False, intra=False, when=None, ath=None, same=False):
    sig, hv, armed, off = {}, {}, {}, {}
    weak = bt.regime.isin(("bear", "strong_bear"))
    for k in names:
        x = bt.t[k].ind
        rv = x.adj.pct_change().rolling(20).std()
        hv[k] = rv > rv.rolling(252).median()
        sig[k] = (x.rsi < x.rsi_sig) & (x.rsi.shift() >= x.rsi_sig.shift()) & (x.rsi < 50)
        if intra:
            sig[k] &= x.adj < bt.t[k].bars.adj_open
        off[k] = 1 - x.adj / x.adj.cummax()
        sig[k] &= {"near": off[k] <= 0.10, "far": off[k] >= 0.20}.get(ath, True)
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
        g = sess[min(i + (not same), len(sess) - 1)]                # fill session
        pre = (cash, sh, short, t) if g != d else None              # fills land on g's close: mark d without them
        if resell and sh and i + 1 < len(sess) and g not in t.splits and sig[tk].get(d, False) and S > basis:
            q = quote(t, bt, d, short) if short else None
            qf = fquote(t, bt, g, short) if q is not None and q.ask < short["bid"] else None   # call in profit
            if short is None or qf is not None:
                cash += sh * t.close[g] - (qf.ask * 100 * short["n"] if short else 0)
                sh, short = 0, None; log.append((g, tk, "sold")); tk = t = None      # logged on the fill session, like the expiries
        if short is None and i + 1 < len(sess):
            f = g
            if sh:
                right = "C" if (t.ind.rsi.get(d, 0) >= ob if call == "rsi" else t.ind.isortino.get(d, 0) < 0) else None
            else:
                c = [k for k in names if (k != last or len(names) == 1) and armed[k].get(d, False) and (when is None or when(f)) and f in bt.t[k].close.index]
                tk = max(c, key=lambda k: np.nan_to_num(-off[k].get(d, 1) if ath == "rank" else bt.t[k].ind.isortino.get(d, -9), nan=-9)) if c else None   # NaN (warmup) never wins
                t, right = (bt.t[tk], "P") if tk else (None, None)
            if right and f not in t.splits:                         # no fills on a split day
                dl = (0.15 if bear and weak.get(d, False) else 0.40 if ath == "delta" and off[tk].get(d, 0) >= 0.20 else pdl) if right == "P" else cd
                days = 30 if right == "C" else (7 if hv[tk].get(d, False) else 30) if dte == "vol" else dte
                row = pick(t.surface(f, right, bt.rate[f]), dl, days, (dl - 0.1, dl + 0.1), bt.cfg.costs)
                n = 0 if row is None else sh // 100 if right == "C" else int(cash // (row.strike * 100))
                if n:
                    short = dict(right=right, strike=row.strike, n=n, bid=row.bid, expiration=row.expiration, exp_s=_exp_s(sess, row.expiration, i + 1 + (not same)))
                    cash += row.bid * 100 * n
            if not sh and short is None:
                tk = t = None
        c_, sh_, short_, t_ = pre or (cash, sh, short, t)
        S = t_.close.get(d) if t_ else None
        opt = 0.0
        if short_:                                                  # mark short at intrinsic (lower bound on liability)
            opt = max(short_["strike"] - S, 0) if short_["right"] == "P" else max(S - short_["strike"], 0)
            opt *= 100 * short_["n"]
        eq[d] = c_ + (sh_ * S if sh_ else 0) - opt
        inv += bool(sh_ or short_)
    return pd.Series(eq), log, inv / len(sess)



def _mark(p, S):
    """Shares at S minus the short at intrinsic."""
    sh, o = p["sh"] * S if p["sh"] else 0, p["short"]
    return sh - (100 * o["n"] * (max(o["strike"] - S, 0) if o["right"] == "P" else max(S - o["strike"], 0)) if o else 0)


def book(bt, names, slots=5, pdl=0.25, cd=0.20, ob=70, dte=7, same=False, park=False, adapt=None, entry=None, calls=None, exit=None, exit_puts=True, exit_profit=False, exit_armed=None, rank=None, hold_under=False, roll=0):
    """exit_armed: exit only after RSI reached this level while the name was held.
    exit_profit: exit only if shares + open short together are in profit at d (else log "exit loss").
    exit: {tk: bool Series} -> buy back the open short (puts only if exit_puts) and sell the shares at the fill session.
    hold_under: no calls while the close is under the assigned cost basis (strike - put premium).
    roll: max rolls per put position (ITM the session before expiry: buy back at the ask, sell ~.25 delta ~35 DTE).
    rank: {tk: Series} ranks the put candidates instead of isortino (highest first).
    entry / calls: {tk: bool Series} replace the put signal (also used to resell) / the RSI>=ob call trigger.
    adapt(tk, d) -> (put delta or None = no put, put days, call RSI threshold) overrides pdl/dte/ob per name-day.
    park: cash not securing a put earns SPY's return instead of T-bills (rebalanced daily at the close, no costs)."""
    spy, free = bt.spy_close.pct_change().fillna(0), 0
    """rotate's rules (call at RSI>=70, resell) on up to `slots` names at once, each put sized to ~1/slots of equity
    and secured by the cash not already backing open puts."""
    sig, hv = {}, {}
    att, held = dict(interest=0.0, shares=0.0), {}                  # P&L split: T-bill interest, share moves; options = the rest
    for k in names:
        x = bt.t[k].ind
        rv = x.adj.pct_change().rolling(20).std()
        hv[k] = rv > rv.rolling(252).median()
        sig[k] = (x.rsi < x.rsi_sig) & (x.rsi.shift() >= x.rsi_sig.shift()) & (x.rsi < 50) if entry is None else entry[k]
    sess, cash, pos, last, eq, log, inv, e0 = bt.sessions, 1e6, {}, None, {}, [], 0, 1e6
    for i, d in enumerate(sess):
        att["interest"] += cash * bt.rate.get(d, 0) / 252
        att["shares"] += sum(n * (bt.t[tk].splits.get(d, 1) * bt.t[tk].close.get(d, S0) - S0) for tk, (n, S0) in held.items())
        cash *= 1 + bt.rate.get(d, 0) / 252
        if park:
            cash += max(free, 0) * (spy.get(d, 0) - bt.rate.get(d, 0) / 252)
        g = sess[min(i + (not same), len(sess) - 1)]                # fill session
        adj = 0.0                                                   # value the g fills add, marked at d: kept out of eq[d]
        for tk, p in list(pos.items()):
            t = bt.t[tk]
            if d in t.splits:
                r = t.splits[d]; p["sh"] = round(p["sh"] * r); p["basis"] /= r
                if p["short"]:
                    p["short"]["strike"] /= r; p["short"]["n"] *= r
            S, short = t.close.get(d), p["short"]
            c0, v0 = cash, _mark(p, S)
            if roll and short and short["right"] == "P" and g >= short["exp_s"] > d and S < short["strike"] and p.get("rolls", 0) < roll:
                q = fquote(t, bt, g, short)                         # ITM put on d's close, session before expiry: at the fill session buy back, sell ~.25d ~35 DTE
                row = pick(t.surface(g, "P", bt.rate[g]), 0.25, 35, (0.15, 0.35), bt.cfg.costs) if q is not None else None
                if row is not None and row.expiration > short["expiration"]:
                    cash += (row.bid - q.ask) * 100 * short["n"]; p["rolls"] = p.get("rolls", 0) + 1
                    # shortcut: the roll debit is not added to the cost basis on a later assignment (only hold_under / resell use it)
                    p["short"] = short = dict(right="P", strike=row.strike, n=short["n"], bid=row.bid, expiration=row.expiration, exp_s=_exp_s(sess, row.expiration, 0))
                    log.append((g, tk, "rolled", row.strike, row.expiration, row.bid, short["n"]))
            adj += cash - c0 + _mark(p, S) - v0
            if short and d >= short["exp_s"]:                      # expiry: settle on this close
                k, n = short["strike"], short["n"]
                if short["right"] == "P" and S < k:
                    cash -= k * 100 * n; p["sh"] += 100 * n; log.append((d, tk, "assigned")); p["basis"] = k - short["bid"]
                elif short["right"] == "C" and S > k:
                    cash += k * 100 * n; p["sh"] -= 100 * n; log.append((d, tk, "called away")); last = tk
                p["short"] = short = None
            c0, v0 = cash, _mark(p, S)
            if p["sh"] and i + 1 < len(sess) and g not in t.splits and sig[tk].get(d, False) and S > p["basis"]:
                q = quote(t, bt, d, short) if short else None
                qf = fquote(t, bt, g, short) if q is not None and q.ask < short["bid"] else None   # call in profit
                if short is None or qf is not None:
                    cash += p["sh"] * t.close[g] - (qf.ask * 100 * short["n"] if short else 0)
                    p["sh"], p["short"] = 0, None; log.append((g, tk, "sold"))     # fill-session date, like put/call/rolled
            p["armed"] = p.get("armed", False) or (exit_armed is not None and t.ind.rsi.get(d, 0) >= exit_armed)
            if exit and (exit_armed is None or p["armed"]) and (p["sh"] or exit_puts) and i + 1 < len(sess) and g not in t.splits and exit[tk].get(d, False):
                short = p["short"]                                  # may have been cleared by the resell above
                qf = fquote(t, bt, g, short) if short else None
                q = quote(t, bt, d, short) if short and exit_profit else None
                pnl = p["sh"] * (S - p["basis"]) + ((short["bid"] - q.ask) * 100 * short["n"] if q is not None else 0)
                if exit_profit and (p["sh"] or short) and pnl <= 0:
                    log.append((d, tk, "exit loss"))
                elif (p["sh"] or short) and (short is None or qf is not None) and not (exit_profit and short and q is None):
                    cash += p["sh"] * t.close[g] - (qf.ask * 100 * short["n"] if short else 0)
                    p["sh"], p["short"] = 0, None; log.append((g, tk, "exit"))
            if p["sh"] and p["short"] is None and i + 1 < len(sess) and g not in t.splits and not (hold_under and S < p["basis"]) and (calls[tk].get(d, False) if calls else t.ind.rsi.get(d, 0) >= (adapt(tk, d)[2] if adapt else ob)):
                row = pick(t.surface(g, "C", bt.rate[g]), cd, 30, (cd - 0.1, cd + 0.1), bt.cfg.costs)
                if row is not None and p["sh"] >= 100:
                    p["short"] = dict(right="C", strike=row.strike, n=p["sh"] // 100, bid=row.bid, expiration=row.expiration,
                                      exp_s=_exp_s(sess, row.expiration, i + 1 + (not same)))
                    cash += row.bid * 100 * p["short"]["n"]; log.append((g, tk, "call", row.strike, row.expiration, row.bid, p["short"]["n"]))
            adj += cash - c0 + _mark(p, S) - v0
            if not p["sh"] and p["short"] is None:
                del pos[tk]
        if i + 1 < len(sess):                                       # new puts on the best-scored signals
            free = cash - sum(p["short"]["strike"] * 100 * p["short"]["n"] for p in pos.values() if p["short"] and p["short"]["right"] == "P")
            for tk in sorted((k for k in names if k not in pos and k != last and sig[k].get(d, False) and g in bt.t[k].close.index
                              and g not in bt.t[k].splits), key=lambda k: -np.nan_to_num((rank[k] if rank else bt.t[k].ind.isortino).get(d, -9), nan=-9))[:slots - len(pos)]:   # NaN (warmup) sorts last
                t = bt.t[tk]
                dl, days, _ = adapt(tk, d) if adapt else (pdl, (7 if hv[tk].get(d, False) else 30) if dte == "vol" else dte, ob)
                row = pick(t.surface(g, "P", bt.rate[g]), dl, days, (dl - 0.1, dl + 0.1), bt.cfg.costs) if dl else None
                n = 0 if row is None else int(min(free, e0 / slots) // (row.strike * 100))
                if n:
                    pos[tk] = dict(sh=0, basis=0, short=dict(right="P", strike=row.strike, n=n, bid=row.bid, expiration=row.expiration,
                                                             exp_s=_exp_s(sess, row.expiration, i + 1 + (not same))))
                    cash += row.bid * 100 * n; free -= row.strike * 100 * n; log.append((g, tk, "put", row.strike, row.expiration, row.bid, n))
                    adj += row.bid * 100 * n + _mark(pos[tk], t.close.get(d, row.strike))
        free = cash - sum(p["short"]["strike"] * 100 * p["short"]["n"] for p in pos.values() if p["short"] and p["short"]["right"] == "P")
        e0 = cash
        for tk, p in pos.items():                                   # mark shorts at intrinsic
            S, short = bt.t[tk].close.get(d), p["short"]
            e0 += p["sh"] * S
            if short:
                e0 -= 100 * short["n"] * (max(short["strike"] - S, 0) if short["right"] == "P" else max(S - short["strike"], 0))
        eq[d] = e0 - (adj if g != d else 0)
        held = {tk: (p["sh"], bt.t[tk].close.get(d)) for tk, p in pos.items() if p["sh"]}
        inv += sum(p["sh"] * bt.t[tk].close.get(d) + (p["short"]["strike"] * 100 * p["short"]["n"] if p["short"] and p["short"]["right"] == "P" else 0)
                   for tk, p in pos.items()) / e0
    eq = pd.Series(eq); eq.attrs = att
    return eq, log, inv / len(sess)

if __name__ == "__main__":
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ") + MAG7 + OTHERS), "2020-03-02")
    res, logs = {}, {}
    grid = [(u, p, t_, a) for u in ("Mag 7", "others") for p, t_ in ((0.25, 7), (0.40, "vol")) for a in (None, "near", "far", "rank", "delta")]
    for u, pdl, dte, a in grid:
        e, log, inv = rotate(bt, pdl, dte=dte, resell=True, names=MAG7 if u == "Mag 7" else OTHERS, ath=a)
        name = f"{u}: put {pdl:.2f}d {dte}DTE; call RSI>=70; resell; ATH {a or '-'}"
        res[name] = stats(e) | {k: sum(1 for l in log if l[2] == k) for k in ("assigned", "called away", "sold")} | dict(invested=inv)
        logs[name] = log
    for u, nm in (("Mag 7", MAG7), ("others", OTHERS)):
        adj = pd.DataFrame({k: bt.t[k].ind.adj for k in nm}).reindex(bt.sessions)
        res[f"{u} equal weight (daily)"] = stats((1 + adj.pct_change().mean(axis=1).fillna(0)).cumprod())
    res["QQQ buy-hold"] = stats(bt.t["QQQ"].ind.adj.reindex(bt.sessions).dropna())
    df = pd.DataFrame(res).T
    out = OUT / "mag7_rotation"; out.mkdir(parents=True, exist_ok=True)
    _dst = out / "results.csv"
    _tmp = str(_dst) + ".tmp"
    df.to_csv(_tmp)
    os.replace(_tmp, _dst)
    _dst = out / "trades.csv"
    _tmp = str(_dst) + ".tmp"
    pd.DataFrame([(n,) + l for n, lg in logs.items() for l in lg], columns=["variant", "day", "tk", "event"]).to_csv(_tmp, index=False)
    os.replace(_tmp, _dst)
    print(df.round(3).to_string())
