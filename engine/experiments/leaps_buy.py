"""Buy ~1-year calls (LEAPS) on point-in-time top-10 market-cap names in a drawdown (same signal as leaps_dip).
Signal at d's close; buy the call nearest 365 DTE at the next session's ask, strike by delta. Sell at the bid once
<= `exit_dte` days remain, or earlier when the bid is >= (1 + tp) x the cost; a name still in its drawdown re-enters
the next session (a roll). Sizing: `lev` x the slot's equity in share exposure (contracts = lev * slot / spot / 100,
premium capped at the slot), the rest in T-bills; `slots` equal slots, marked at the bid.
Benchmarks: shares on the same entry/exit days, QQQ buy-hold.
  deck-stack exec backend -- python -m engine.experiments.leaps_buy [top_n=10] [dd list=0.1,0.2,0.3] [target DTE=365]"""
import os
import sys, types
import numpy as np
import pandas as pd
from engine import data
from engine.backtest import Ticker, pick
from engine.experiments.leaps_dip import COSTS, START, chain_day, in_top, load_top, marks, portfolio, stats
from engine.experiments import leaps_dip


def trades(tk, dd, strike, exit_dte, tp, dte=365, lowvol=False, sl=0, recover=False, trail=0, roll=False, month_end=False, mid=False):
    """Per-name sequential calls: [dict(entry, exit, cost, spot, val: Series of the bid per pre-split share)].
    strike: ("delta", 0.5) or ("pct", -0.1) = strike nearest spot x 0.9; lowvol: also need 20d realized vol <= its 1y median;
    lowvol="60d": the drawdown on any of the last 60 sessions, then low vol (buys after a partial recovery);
    sl: also sell once the bid is <= (1 - sl) x the cost; recover: also sell once the adj close is back at its 1y high;
    trail: once the bid has doubled, sell when it is `trail` below its best bid so far;
    roll: after any exit with the stock still below its 1y high, buy the next call the next session (no signal needed);
    month_end: also sell on the last session of each month; mid: buy, mark and sell at mid (a stop still sells at the bid)."""
    b = data.bars(tk)
    a, S = b.adj_close, b.close
    sig = (a / a.rolling(252, min_periods=120).max() - 1 <= -dd)
    if lowvol:
        rv = np.log(a).diff().rolling(20).std()
        calm = rv <= rv.rolling(252, min_periods=120).median()
        sig = (sig.astype(float).rolling(60, min_periods=1).max() > 0 if lowvol == "60d" else sig) & calm
    sess = list(b.index[b.index >= START])
    high = a >= a.rolling(252, min_periods=120).max()
    mend = set(pd.Series(sess, index=sess).groupby(pd.PeriodIndex(sess, freq="M")).max())
    top = in_top(tk)
    split = {pd.Timestamp(d): t / f for d, f, t in zip(*data.splits(tk)[["execution_date", "split_from", "split_to"]].T.values)}
    out, i, force = [], 0, False
    while i < len(sess) - 1:
        d, f = sess[i], sess[i + 1]
        if not (force or (sig.get(d, False) and top(d))):
            i += 1; continue
        ns = types.SimpleNamespace(chain={f: chain_day(tk, f, "call")}, close=S, tk=tk, divs={})   # shortcut: tree IVs without dividends
        mode, x = strike
        delta = x if mode == "delta" else 0.5
        row = pick(Ticker._surface(ns, f, "C", leaps_dip.rate.asof(f)), delta, dte, (delta - 0.15, delta + 0.15), COSTS,
                   mode, None if mode == "delta" else x)
        if row is None:
            force = False; i += 1; continue                 # a failed roll must not stay forced
        k, exp, cost = row.strike, row.expiration, (row.bid + row.ask) / 2 if mid else row.ask
        end = min(exp, sess[-1])
        life = [g for g in sess if f <= g <= end]
        bid = marks(tk, exp, k, f, end, split, "call", "bid").reindex(life)
        val = (bid + marks(tk, exp, k, f, end, split, "call", "ask").reindex(life)) / 2 if mid else bid
        miss = val.isna().mean()                                      # quote gaps are carried at the last mark
        val = val.ffill().fillna((row.bid + row.ask) / 2 if mid else row.bid)
        m = np.prod([r for s, r in split.items() if f < s <= end])
        if exp <= sess[-1]:                                           # held to expiry: intrinsic on the raw close
            val.iloc[-1] = max(S.asof(exp) * m - k, 0)
        hit = ((val >= (1 + tp) * cost) if tp else False) | ((val <= (1 - sl) * cost) if sl else False) | (high.reindex(val.index, fill_value=False) if recover else False) \
            | (((val.cummax() >= 2 * cost) & (val <= (1 - trail) * val.cummax())) if trail else False) \
            | (val.index.isin(mend) if month_end else False)
        stop = val[(val.index > f) & (hit | ((exp - val.index).days <= exit_dte))]
        if not stop.empty:
            val = val[:stop.index[0]]
            if mid and sl and val.iloc[-1] <= (1 - sl) * cost:          # the stop sells at the bid
                val.iloc[-1] = bid.ffill().fillna(row.bid).iloc[len(val) - 1]
        out.append(dict(tk=tk, entry=f, exit=val.index[-1], cost=cost, strike=k, spot=row.spot, val=val, miss=miss))
        x = val.index[-1]
        force = roll and x < sess[-1] and not high.get(x, False)
        i = sess.index(x) + (0 if force else 1)
    return out


def portfolio_long(tr, slots, sess, lev, frac=None, park=None):
    """Equity curve from per-name calls taken in date order when a slot is free; `frac`: premium = frac x equity;
    `park`: daily returns the idle cash earns instead of T-bills (QQQ: always invested, calls funded from it)."""
    by_entry = {}
    for t in tr:
        by_entry.setdefault(t["entry"], []).append(t)
    cash, open_, eq = 1e6, [], {}
    for d in sess:
        cash *= 1 + (park.get(d, 0) if park is not None else leaps_dip.rate.asof(d) / 252)
        open_ = [t for t in open_ if t["exit"] >= d]
        equity = eq[max(eq)] if eq else cash                            # before today's buys
        for t in by_entry.get(d, []):
            if sum(o.get("w", 1) for o in open_) + t.get("w", 1) <= slots:   # w: a half tranche takes half a slot
                slot = equity * (frac or 1 / slots) * t.get("w", 1)
                t["n"] = min(lev * slot / t["spot"], slot / t["cost"] if t["cost"] > 0 else np.inf) / 100  # fractional; credit: exposure cap only
                cash -= t["n"] * 100 * t["cost"]
                open_.append(t)
        for t in [t for t in open_ if t["exit"] == d]:                # sell on exit day
            cash += t["n"] * 100 * t["val"].asof(d)
        eq[d] = cash + sum(t["n"] * 100 * t["val"].asof(d) for t in open_ if t["exit"] > d)
    return pd.Series(eq)


if __name__ == "__main__":
    from engine.experiments.income_etfs import total_return   # adj_close is split-only: benchmarks / parked cash with dividends
    qqq = total_return("QQQ")[0]
    qret = qqq.pct_change()
    sess = list(qqq.index[qqq.index >= START])
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    dte = int(sys.argv[3]) if len(sys.argv) > 3 else 365
    leaps_dip.TOP, names = load_top(n)                                # in_top reads leaps_dip.TOP
    res, log = {}, []
    for spec in (sys.argv[2] if len(sys.argv) > 2 else "0.1,0.2,0.3").split(","):   # "0.3+0.45": half at 30%, half at 45%
        parts = [float(x) for x in spec.split("+")]
        dd = "+".join(f"{x:.0%}" for x in parts)
        for sk, lv in [(sk, lv) for sk in (("delta", 0.5), ("pct", 0.2), ("pct", 0.1), ("pct", 0.0), ("pct", -0.1), ("pct", -0.2))
                   for lv in (False, "60d")]:                           # same-day lowvol (True) lost everywhere
            delta = (f"d{sk[1]}" if sk[0] == "delta" else f"k{1 + sk[1]:.1f}") + {False: "", True: " lowvol", "60d": " lowvol60"}[lv]
            for exit_dte, tp in ((60, 0.0), (60, 0.5)):          # tp +100% hurt CAGR on top-10; d0.7/0.8 ~ k0.9/0.8
                tr = [t | dict(w=1 / len(parts)) for x in parts for tk in names for t in trades(tk, x, sk, exit_dte, tp, dte, lv)]
                for slots, lev, frac, park in ((5, 1, None, None), (10, 1, None, None), (10, 2, None, None), (3, np.inf, 0.3, None),
                                               (10, 2, None, qret), (10, np.inf, 0.05, qret), (10, np.inf, 0.1, qret)):   # 30% of equity in premium, max 3
                    e = portfolio_long([dict(t) for t in tr], slots, sess, lev, frac, park)
                    res[f"dd{dd} {delta} tp{tp} slots{slots} " + (f"prem{frac:.0%}" if frac else f"lev{lev}") + (" +QQQ" if park is not None else "")] = stats(e) | dict(
                        trades=len(tr), win=np.mean([t["val"].iloc[-1] > t["cost"] for t in tr]),
                        avg_ret=np.mean([t["val"].iloc[-1] / t["cost"] - 1 for t in tr]),
                        cost_pct=np.mean([t["cost"] / t["spot"] for t in tr]), miss=np.mean([t["miss"] for t in tr]))
                log += [(dd, delta, tp, t["tk"], t["entry"].date(), t["exit"].date(), t["strike"], round(t["spot"], 2),
                         t["cost"], round(t["val"].iloc[-1], 2)) for t in tr]
                if delta.startswith("d0.5") and tp == 0.0:                        # shares held over the same entry/exit days
                    sh = [dict(entry=t["entry"], exit=t["exit"], w=t["w"], px=total_return(t["tk"])[0].reindex(sess).ffill()) for t in tr]   # foreign listings miss some US sessions
                    for slots in (5, 10):
                        res[f"dd{dd} SHARES same days {delta[5:]} slots{slots}"] = stats(portfolio(sh, slots, sess, shares=True))
    res["QQQ buy-hold"] = stats(qqq.reindex(sess))
    pd.set_option("display.width", 200)
    print(pd.DataFrame(res).T.round(3).to_string())
    _dst = data.ROOT / (f"leaps_buy_trades_top{n}" + ("" if dte == 365 else f"_{dte}d") + ".csv")
    _tmp = str(_dst) + ".tmp"
    pd.DataFrame(log, columns="dd delta tp tk entry exit strike spot cost last".split()).to_csv(_tmp, index=False)
    os.replace(_tmp, _dst)
