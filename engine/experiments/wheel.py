"""Wheel per name, never idle: flat -> sell a ~25-delta ~30 DTE put (cash-secured); assigned -> keep the shares and
sell a ~20-delta ~30 DTE call only on days the rule says (else let it run). Signal at d's close, fill at the next
session's bid (buy-backs at the ask); expiry settles on the close; splits rescale shares and strikes. Cash earns
T-bills. No dividends (buy-hold is total return, dividends reinvested, so it is favoured), no fees beyond the spread.
Shorts marked at intrinsic. Calls when:
  never       keep the assigned shares for good
  down        adj close below EMA50 and DD Independent score < 0
  down20/100  same with EMA20 / EMA100
  down+vol    down and the name's 20-day realized vol above its 1-year median (calls richer)
  down+intra  down and the signal session closed below its open (intraday selling)
  +roll       stock below its level at the put's sale but the put still worth less than its premium: buy it back
              and sell a fresh ~25-delta put (avoid assignment on the way down)
  adaptive    calls on down100 and high vol; put delta 0.50 in an uptrend (above EMA50, DD score > 0: get assigned,
              ride it), 0.25 otherwise
  adaptive+wom  same, no calls opened in the month's first 7 days (calls worst in week 1, event study)
  adaptive2   adaptive plus SPY regime and the intraday move: in a bear/strong_bear regime puts drop to 0.15 delta and
              calls also go out below EMA50 on a session that closed below its open
  adaptive+rsi   adaptive; put 0.50 also when RSI(10) < 30; calls also need RSI(14) below its signal
  adaptive+srsi  adaptive; calls also need the DD score's RSI below its signal, the 0.50 put needs it above
  adaptive3   one rule for all names: adaptive2, but the bear-regime parts (0.15 put, intraday-down calls) only while
              the name's rolling 1-year beta to SPY <= 1.2 (high-beta names rebound too hard to sell at dips)
  --quotes    mark open shorts at the quoted ask (intrinsic when no quote) instead of intrinsic
  deck-stack exec backend -- python -m engine.experiments.wheel [--tickers QQQ SPY]"""
import os
import argparse
import dataclasses
import numpy as np
import pandas as pd
from engine import data, indicators as ind
from engine.backtest import Backtest, pick
from engine.config import Config, UNIVERSE
from engine.run import OUT, md_table

HALVES = {"2020-22": ("2020", "2022"), "2023+": ("2023", None)}   # open-ended: "2023+" keeps 2027+ sessions


def quote(t, bt, d, sh):
    s = t.surface(d, sh["right"], bt.rate[d])
    m = s[(s.strike == sh["strike"]) & (s.expiration == sh["expiration"])] if s is not None else []
    return m.iloc[0] if len(m) else None


def fquote(t, bt, d, sh):
    """Fill quote: the surface drops expiry-day (T=0) and bid==0 rows, so fall back to the raw chain's bid/ask."""
    q = quote(t, bt, d, sh)
    r = t.quote(d, sh["right"], sh["strike"], sh["expiration"]) if q is None else None
    return pd.Series({"bid": r[0], "ask": r[1]}) if r else q


def wheel(bt, tk, calls, roll=False, pd_=0.25, cd=0.20, marks=False, same=False, hold_under=False, dte=30, exp_same=False, roll_same=False, puts=None, roll_sig=None, sig_same=False, exit=None, lev=1.0, borrow=0.01, cash_spread=0.0, cash_free=0, fill=0.0, switch=None, roll_exp=None, roll_dte=None, roll_pd=None, roll_th=0.0, roll_cap=1.0, roll_if=None, cdte=None, stop=None, take=None, take_rights="PC", croll=None, croll_to=None, cap=1e6, wing=None, ncap=None, part=None, sess_dte=None, cexit=False, boundary=0.0, pstop=None, choose=None, odd=None, ccancel=None, pcancel=None, cfloor=None):
    """hold_under: after assignment no calls while the close is under the cost basis (strike - put premium); a bool
    Series applies it only on its True days.
    roll, cd: bool / delta, or a Series per day.
    roll_exp: (lo, hi): a +roll whose closed put had lo..hi calendar days left resells in that same expiration.
    roll_dte: the put sold right after a +roll buy-back gets this DTE instead of `dte` (roll further out); roll_pd: that put gets this delta instead of `pd_`.
    roll_cap: +roll while the put's ask < roll_cap x its premium (1 = only in profit; higher allows rolling at a loss).
    roll_th: +roll only once the stock is this fraction below its level at the put's sale (0 = any drop).
    roll_if: callable (d, short, spot) -> bool, an extra +roll condition (days left, distance to the strike...).
    cdte: calls get this DTE instead of `dte` (puts keep `dte`).
    roll_same: an early close and its new put both fill at this close (last minute of the session).
    puts: bool Series, sell a put when flat only on these days (default: always).
    roll_sig: bool Series, on these days close an open put in profit if the new put's expiry is later, and sell the new one
        (next session; sig_same: both at this close).
    stop: (frac, wait): assigned shares closing frac below the cost basis are sold at the next close (open call bought
        back first); no new put for wait sessions after.
    exit: bool Series, sell the shares (no open call) at the next close on these days.
    lev: puts sized on lev x cash (float or Series per day) (margin); negative cash pays the T-bill rate + borrow.
    cash_spread: added to the T-bill rate on positive cash (IBKR pays the benchmark - 0.5% on USD; SGOV ~ -0.0009); cash_free: dollars paid no interest (IBKR: 10,000).
    fill: share of the bid-ask spread won by limit orders (0: sell at the bid, buy back at the ask; 0.5: at mid).
    switch: (ticker, bool Series): when flat, the next put goes on that ticker on its True days (same sessions), else on tk.
    take: buy back a short of a right in take_rights at the next session once its close ask <= take x the premium (take profit).
    croll: buy back the call at the next session: "itm" close above the strike, "up" close above the sale spot and ask < premium,
        a bool Series, or a callable (i, d, short) -> bool; a new call follows on the call signal as usual.
    cexit: a croll buy-back also sells the shares at that next close (flat: puts resume at once).
    sess_dte: puts target the expiry nearest this many sessions after the fill instead of `dte` calendar days.
    boundary: a put strike up to this fraction lower is taken when it fits one more cash-secured contract.
    croll_to: (delta, dte): after a croll buy-back, sell that call at once whatever the signal (roll out / up).
    pstop: (mult, wait): a put closing below its strike with its close ask >= mult x the premium is bought back at the next
        session's ask; wait=True: no new put until the old expiry session (cooldown), False: replaced as usual; an optional
        third item cond(d, short, spot) -> bool replaces the below-strike test (short["iv"] = the IV at the sale).
    cfloor: bool Series: on its True days a call's strike is at least the cost basis (lowest listed strike at or above
        it, same expiry as the delta pick; kept when the pick is already above).
    choose: callable (f, right, surface, sh, cash) -> (row, n) or None: picks the contract and count instead of pick().
    odd: shares left below a whole lot (split, partial call-away) with no open short: "sell" sells them at the next close,
        "top" buys up to the next whole lot there.
    wing: (frac, bool Series): a put sold on its True days also buys the same-expiry put nearest (1 - frac) x strike, held
        to expiry and paid out at intrinsic there (a put spread; the short leg still gets assigned as usual).
    ncap: cap on a new put's strike notional (live --max): dollars, or "q" = equity at each quarter's first session.
    part: (frac, lag): a put in the money at the close lag sessions before its expiry buys back round(frac x n) contracts
        at that close's ask; the rest settles as usual (partial assignment); a third item: only at or above the wing strike.
    ccancel: bool Series, a call signalled on these days is not sold at the next session (order cancelled before the fill).
    pcancel: the same for puts: a put signalled on these days is not sold at the next session (retried on the next signal);
        a put filled at this close (same, or exp_same after an expiry) never sees it (no same-close look-ahead)."""
    t = bt.t[tk]
    S, sess = t.close, [d for d in bt.sessions if d in t.close.index]
    cash, sh, short, eq, log, basis, long, cool = cap, 0, None, {}, [], 0, None, 0
    att = dict(interest=0.0, shares=0.0, days_in_shares=0, idle={}, n={})        # P&L split; options = the rest
    for i, d in enumerate(sess):
        xp = rt = False; rx = None
        if ncap == "q" and (i == 0 or d.quarter != sess[i - 1].quarter):
            qcap = eq[sess[i - 1]] if i else cash
        rr = bt.rate.get(d, 0) + (borrow if cash < 0 else cash_spread)
        paid = cash - min(cash, cash_free) if cash > 0 else cash             # IBKR pays nothing on the first cash_free dollars
        att["interest"] += paid * rr / 252; cash += paid * rr / 252
        if i and sh:
            att["shares"] += sh * (t.splits.get(d, 1) * S[d] - S[sess[i - 1]]); att["days_in_shares"] += 1
        if d in t.splits:
            r = t.splits[d]; sh = round(sh * r); basis /= r
            for o in (short, long):
                if o:
                    o["strike"] /= r; o["n"] *= r
                    if "bid" in o:                                  # short: premium and entry spot per share too
                        o["bid"] /= r; o["spot"] /= r
        if long and d >= long["exp_s"]:
            cash += max(long["strike"] - S[d], 0) * 100 * long["n"]; long = None
        if part and short and short["right"] == "P" and S[d] < short["strike"] and i + part[1] < len(sess) and sess[i + part[1]] == short["exp_s"] and (len(part) < 3 or long is None or S[d] >= long["strike"]):
            q, nb = quote(t, bt, d, short), round(part[0] * short["n"])
            qa = q.ask if q is not None else (t.quote(d, "P", short["strike"], short["expiration"]) or (None, None))[1]  # expiry day: no surface row
            if qa is not None and nb:
                cash -= qa * 100 * nb; short["n"] -= nb; log.append((d, "part", nb))
                if not short["n"]:
                    short = None
        if short and d >= short["exp_s"]:                          # expiry: settle on this close
            k, n = short["strike"], short["n"]
            xp = exp_same                                           # expired in profit: the next one fills at this close
            if short["right"] == "P" and S[d] < k:
                cash -= k * 100 * n; sh += 100 * n; log.append((d, "assigned")); basis = k - short["bid"]; xp = False
            elif short["right"] == "C" and S[d] > k:
                cash += k * 100 * n; sh -= 100 * n; log.append((d, "called away")); xp = False
            short = None
        opt = 0.0                                                   # book this close before the fills below at the next session's prices
        if short:                                                   # mark short at intrinsic (lower bound on liability)
            opt = max(short["strike"] - S[d], 0) if short["right"] == "P" else max(S[d] - short["strike"], 0)
            q = quote(t, bt, d, short) if marks and d not in t.splits else None
            opt = 100 * short["n"] * (q.ask if q is not None and np.isfinite(q.ask) else opt)
        eq[d] = cash + sh * S[d] - opt + (max(long["strike"] - S[d], 0) * 100 * long["n"] if long else 0)
        att["idle"][d] = cash - (short["strike"] * 100 * short["n"] if short and short["right"] == "P" else 0)   # cash not securing a put
        if (roll.get(d, False) if isinstance(roll, pd.Series) else roll) and short and short["right"] == "P" and i + 1 < len(sess) and sess[i + 1] not in t.splits and S[d] < short["spot"] * (1 - roll_th) and short["n"] == int(short["n"]) and (roll_if is None or roll_if(d, short, S[d])) and (roll_same or sess[i + (not same)] != short["exp_s"]):   # buy-back would land on expiry day: let it expire (user 2026-12-22)
            q = quote(t, bt, d, short)
            if q is not None and q.ask < roll_cap * short["bid"]:      # still in profit (roll_cap 1) while the stock falls: close it
                qf = q if roll_same else fquote(t, bt, sess[i + (not same)], short)
                if qf is not None:
                    cash -= (qf.ask - fill * (qf.ask - qf.bid)) * 100 * short["n"]; rx = short["expiration"]; short = None; log.append((d, "rolled")); xp = xp or roll_same
        if roll_sig is not None and short and short["right"] == "P" and roll_sig.get(d, False) and i + 1 < len(sess) and sess[i + 1] not in t.splits:
            q, f = quote(t, bt, d, short), d if sig_same else sess[i + 1]
            row = pick(t.surface(f, "P", bt.rate[f]), pd_, dte, (pd_ - 0.1, pd_ + 0.1), bt.cfg.costs)
            qf = fquote(t, bt, f, short) if q is not None and q.ask < short["bid"] and row is not None and row.expiration > short["expiration"] else None
            if qf is not None:
                cash -= qf.ask * 100 * short["n"]; short = None; log.append((d, "rolled")); xp = xp or sig_same
        if pstop and short and short["right"] == "P" and (pstop[2](d, short, S[d]) if len(pstop) > 2 else S[d] < short["strike"]) and i + 1 < len(sess) and sess[i + 1] not in t.splits:
            q = quote(t, bt, d, short)
            qf = fquote(t, bt, sess[i + 1], short) if q is not None and q.ask >= pstop[0] * short["bid"] else None
            if qf is not None:
                cash -= qf.ask * 100 * short["n"]; log.append((d, "stopped P"))
                cool = max(cool, int(np.searchsorted(sess, short["exp_s"])) if pstop[1] else 0); short = None   # exp_s past the data end -> len(sess)
        if take and short and short["right"] in take_rights and i + 1 < len(sess) and sess[i + 1] not in t.splits:
            q = quote(t, bt, d, short)
            qf = fquote(t, bt, sess[i + 1], short) if q is not None and q.ask <= take * short["bid"] else None
            if qf is not None:
                cash -= qf.ask * 100 * short["n"]; short = None; log.append((d, "took"))
        if croll is not None and short and short["right"] == "C" and i + 1 < len(sess) and sess[i + 1] not in t.splits and (
                S[d] > short["strike"] if isinstance(croll, str) and croll == "itm" else
                S[d] > short["spot"] and getattr(quote(t, bt, d, short), "ask", np.inf) < short["bid"] if isinstance(croll, str) else
                croll(i, d, short) if callable(croll) else croll.get(d, False)):
            qf = fquote(t, bt, sess[i + 1], short)
            if qf is not None:
                cash -= qf.ask * 100 * short["n"]; short = None; log.append((d, "rolled C")); rt = croll_to is not None
                if cexit:
                    cash += sh * S[sess[i + 1]]; sh = 0; log.append((d, "sold"))
        if exit is not None and sh and short is None and exit.get(d, False) and i + 1 < len(sess) and sess[i + 1] not in t.splits:
            cash += sh * S[sess[i + 1]]; sh = 0; log.append((d, "sold"))
        if stop and sh and S[d] < basis * (1 - stop[0]) and i + 1 < len(sess) and sess[i + 1] not in t.splits:
            qf = fquote(t, bt, sess[i + 1], short) if short else None
            if short is None or qf is not None:                       # buy back the open call, sell the shares next close
                cash += sh * S[sess[i + 1]] - (qf.ask * 100 * short["n"] if short else 0); sh = 0; short = None
                cool = i + 1 + stop[1]; log.append((d, "stopped"))
        if odd and sh % 100 and short is None and i + 1 < len(sess) and sess[i + 1] not in t.splits:
            x = -(sh % 100) if odd == "sell" else 100 - sh % 100
            cash -= x * S[sess[i + 1]]; sh += x; log.append((d, "odd " + odd, x))
        if switch is not None and not sh and short is None:
            t = bt.t[switch[0] if switch[1].get(d, False) else tk]; S = t.close
        if short is None and i + 1 < len(sess) and sess[i + 1] not in t.splits:   # no fills on a split day
            right = ("C" if (rt or calls.get(d, False)) and not ((hold_under.get(d, False) if isinstance(hold_under, pd.Series) else hold_under) and S[d] < basis) else None) if sh else ("P" if (puts is None or puts.get(d, False)) and i >= cool else None)
            if right == "C" and ccancel is not None and not (same or xp) and ccancel.get(d, False):
                right = None
            if right == "P" and pcancel is not None and not (same or xp) and pcancel.get(d, False):
                right = None
            if right:
                f = sess[i + (not (same or xp))]                             # fill next session (same: this close)
                dl = (roll_pd if roll_pd and rx is not None else pd_.get(d, 0.25) if isinstance(pd_, pd.Series) else pd_) if right == "P" else croll_to[0] if rt else (cd.get(d, 0.20) if isinstance(cd, pd.Series) else cd)
                rd = (pd.Timestamp(rx) - f).days if rx is not None else None   # +roll: calendar days left on the closed put
                same_x = roll_exp is not None and rd is not None and roll_exp[0] <= rd <= roll_exp[1]
                row = pick(t.surface(f, right, bt.rate[f]), dl, rd if same_x else roll_dte if roll_dte and rx is not None else croll_to[1] if rt else cdte if cdte and right == "C" else
                           (sess[min(sess.index(f) + sess_dte, len(sess) - 1)] - f).days if sess_dte and right == "P" else dte, (dl - 0.1, dl + 0.1), bt.cfg.costs)
                ch = choose(f, right, t.surface(f, right, bt.rate[f]), sh, cash) if choose else None
                if ch is not None:
                    row = ch[0]
                if right == "C" and cfloor is not None and cfloor.get(d, False) and row is not None and row.strike < basis:
                    g = t.surface(f, right, bt.rate[f]); g = g[(g.expiration == row.expiration) & (g.strike >= basis) & (g.bid > 0)]
                    row = g.loc[g.strike.idxmin()] if len(g) else None
                if row is not None:
                    n = ch[1] if ch is not None else sh // 100 if right == "C" else int((lev.get(d, 1.0) if isinstance(lev, pd.Series) else lev) * cash // (row.strike * 100))
                    if n and boundary and right == "P":
                        s = t.surface(f, "P", bt.rate[f]); L = lev.get(d, 1.0) if isinstance(lev, pd.Series) else lev
                        s = s[(s.expiration == row.expiration) & (s.strike >= row.strike * (1 - boundary)) & (s.ask - s.bid <= bt.cfg.costs.max_spread_pct * (s.ask + s.bid) / 2 + 0.05)]
                        s = s[(L * cash // (s.strike * 100)) > n]
                        if len(s):
                            row = s.loc[s.strike.idxmax()]; n = int(L * cash // (row.strike * 100))
                    if right == "P" and ncap is not None:
                        n = min(n, int((qcap if ncap == "q" else ncap) // (row.strike * 100)))
                    if n:
                        k = np.searchsorted(sess, row.expiration, side="right") - 1
                        xe = pd.Timestamp(row.expiration)               # expiry past the data end: left open (marked), never settled at the last close
                        short = dict(right=right, strike=row.strike, expiration=row.expiration, n=n,
                                     exp_s=xe if xe > sess[-1] else sess[min(max(k, sess.index(f) + 1), len(sess) - 1)], bid=row.bid, spot=S[f], iv=row.iv, day=f)
                        cash += (row.bid + fill * (row.ask - row.bid)) * 100 * n; log.append((f, "sold " + right, row.strike, row.bid, row.expiration)); att["n"][f] = n
                        w = t.surface(f, "P", bt.rate[f]) if right == "P" and wing and wing[1].get(d, False) else None
                        w = w[w.expiration == row.expiration] if w is not None else []
                        if len(w):
                            w = w.iloc[(w.strike - (1 - wing[0]) * row.strike).abs().argmin()]
                            if long:                                 # a roll left the old wing open: cash it at intrinsic (shortcut: no bid)
                                cash += max(long["strike"] - S[f], 0) * 100 * long["n"]
                            cash -= w.ask * 100 * n; long = dict(strike=w.strike, n=n, exp_s=short["exp_s"])
    eq = pd.Series(eq); eq.attrs = att
    return eq, log


def stats(e):
    r = e.pct_change().dropna(); yrs = len(r) / 252
    out = dict(cagr=(e.iloc[-1] / e.iloc[0]) ** (1 / yrs) - 1, sharpe=r.mean() / r.std() * 252 ** .5,
               max_dd=(e / e.cummax() - 1).min())
    half = lambda s: (s.iloc[-1] / s.iloc[0]) ** (252 / (len(s) - 1)) - 1 if len(s) > 1 else np.nan
    return out | {f"cagr {h}": half(pd.concat([e[e.index < a].iloc[-1:], e[a:b]]))   # from the prior year-end close
                  for h, (a, b) in HALVES.items()}


def earnings_block(sessions, days=10, names=("AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL")):
    """True on sessions where one of the mega caps reports within the next `days` calendar days (report day or the day
    after, for after-close reports): no new put then (puts=~earnings_block(...)), RESEARCH_LOG 2026-12-13."""
    ev = pd.to_datetime(pd.concat([data.earnings(k).report_date for k in names]))
    ev = np.sort(pd.concat([ev, ev + pd.Timedelta(days=1)]).values)
    s = pd.DatetimeIndex(sessions)
    return pd.Series(np.searchsorted(ev, (s + pd.Timedelta(days=days)).values, "right") > np.searchsorted(ev, s.values, "right"), s)


def rules(bt, tk):
    x, b = bt.t[tk].ind, bt.t[tk].bars
    down = lambda n: (x.adj < ind.ema(x.adj, n)) & (x.isortino < 0)
    rv = x.adj.pct_change().rolling(20).std()
    d50, hv = down(50), rv > rv.rolling(252).median()
    bear = bt.regime.reindex(x.index).isin(("bear", "strong_bear"))
    pd2 = pd.Series(np.where(bear, 0.15, np.where((x.adj > x.ema50) & (x.isortino > 0), 0.50, 0.25)), x.index)
    beta = ind.rolling_beta(x.adj.pct_change(), bt.spy_close.pct_change().reindex(x.index), 252)
    lowb = bear & ~(beta > 1.2)
    pd3 = pd.Series(np.where(lowb, 0.15, np.where((x.adj > x.ema50) & (x.isortino > 0), 0.50, 0.25)), x.index)
    up = pd.Series(np.where((x.adj > x.ema50) & (x.isortino > 0), 0.50, 0.25), x.index)
    r10, srsi = ind.rsi(x.adj, 10), x.isortino_rsi > x.isortino_rsi_sig
    uptr = (x.adj > x.ema50) & (x.isortino > 0)
    calls_a = down(100) & hv
    rules_rsi = {"adaptive+rsi": (calls_a & (x.rsi < x.rsi_sig), pd.Series(np.where(uptr | (r10 < 30), 0.50, 0.25), x.index)),
                 "adaptive+srsi": (calls_a & ~srsi, pd.Series(np.where(uptr & srsi, 0.50, 0.25), x.index))}
    return rules_rsi | {"never": pd.Series(False, x.index), "down": d50, "down20": down(20), "down100": down(100),
            "down+vol": d50 & hv, "down+intra": d50 & (x.adj < b.adj_open),
            "adaptive": (down(100) & hv, up), "adaptive+wom": (down(100) & hv & (x.index.day > 7), up),
            "adaptive2": ((down(100) & hv) | (bear & (x.adj < x.ema50) & (x.adj < b.adj_open)), pd2),
            "adaptive3": ((down(100) & hv) | (lowb & (x.adj < x.ema50) & (x.adj < b.adj_open)), pd3)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tickers", nargs="+", default=list(UNIVERSE))
    ap.add_argument("--rules", nargs="+")
    ap.add_argument("--quotes", action="store_true")
    a = ap.parse_args()
    out = OUT / "wheel"; out.mkdir(parents=True, exist_ok=True)
    for tk in a.tickers:
        bt = Backtest(dataclasses.replace(Config(), universe=tuple(dict.fromkeys(("SPY", tk)))), "2020-03-02")
        from engine.experiments.income_etfs import total_return   # bars adj_close is split-only: no dividends
        res = {"buy-hold": stats(total_return(tk, "2019-01-01")[0].reindex(bt.sessions).dropna())}
        for name, calls in rules(bt, tk).items():
            calls, pd_ = calls if isinstance(calls, tuple) else (calls, 0.25)
            for roll in (False, True) if not a.rules or name in a.rules else ():
                e, log = wheel(bt, tk, calls, roll, pd_, marks=a.quotes)
                res[name + (" +roll" if roll else "") + (" q" if a.quotes else "")] = stats(e) | {k: sum(1 for l in log if l[1] == k) for k in ("assigned", "rolled")}
        df = pd.DataFrame(res).T
        f = out / f"{tk}.csv"                                   # merge into earlier rows
        df = df.combine_first(pd.read_csv(f, index_col=0)) if f.exists() else df
        _tmp = str(f) + ".tmp"
        df.to_csv(_tmp)
        os.replace(_tmp, f)
        print(tk, "\n", df.round(3).to_string(), flush=True)
