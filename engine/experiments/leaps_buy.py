"""Buy ~1-year calls (LEAPS) on point-in-time top-10 market-cap names in a drawdown (same signal as leaps_dip).
Signal at d's close; buy the call nearest 365 DTE at the next session's ask, strike by delta. Sell at the bid once
<= `exit_dte` days remain, or earlier when the bid is >= (1 + tp) x the cost; a name still in its drawdown re-enters
the next session (a roll). Sizing: `lev` x the slot's equity in share exposure (contracts = lev * slot / spot / 100,
premium capped at the slot), the rest in T-bills; `slots` equal slots, marked at the bid.
Benchmarks: shares on the same entry/exit days, QQQ buy-hold.
  deck-stack exec backend -- python -m engine.experiments.leaps_buy [top_n=10] [dd list=0.1,0.2,0.3]"""
import sys, types
import numpy as np
import pandas as pd
from engine import data
from engine.backtest import Ticker, pick
from engine.experiments.leaps_dip import COSTS, START, chain_day, in_top, load_top, marks, portfolio, stats
from engine.experiments import leaps_dip


def trades(tk, dd, delta, exit_dte, tp):
    """Per-name sequential calls: [dict(entry, exit, cost, spot, val: Series of the bid per pre-split share)]."""
    b = data.bars(tk)
    a, S = b.adj_close, b.close
    sig = (a / a.rolling(252, min_periods=120).max() - 1 <= -dd)
    sess = list(b.index[b.index >= START])
    top = in_top(tk)
    split = {pd.Timestamp(d): t / f for d, f, t in zip(*data.splits(tk)[["execution_date", "split_from", "split_to"]].T.values)}
    out, i = [], 0
    while i < len(sess) - 1:
        d, f = sess[i], sess[i + 1]
        if not (sig.get(d, False) and top(d)):
            i += 1; continue
        ns = types.SimpleNamespace(chain={f: chain_day(tk, f, "call")}, close=S)
        row = pick(Ticker._surface(ns, f, "C", leaps_dip.rate.asof(f)), delta, 365, (delta - 0.15, delta + 0.15), COSTS)
        if row is None:
            i += 1; continue
        k, exp, cost = row.strike, row.expiration, row.ask
        end = min(exp, sess[-1])
        life = [g for g in sess if f <= g <= end]
        val = marks(tk, exp, k, f, end, split, "call", "bid").reindex(life)
        miss = val.isna().mean()                                      # quote gaps are carried at the last bid
        val = val.ffill().fillna(row.bid)
        m = np.prod([r for s, r in split.items() if f < s <= end])
        if exp <= sess[-1]:                                           # held to expiry: intrinsic on the raw close
            val.iloc[-1] = max(S.asof(exp) * m - k, 0)
        hit = (val >= (1 + tp) * cost) if tp else False
        stop = val[(val.index > f) & (hit | ((exp - val.index).days <= exit_dte))]
        if not stop.empty:
            val = val[:stop.index[0]]
        out.append(dict(tk=tk, entry=f, exit=val.index[-1], cost=cost, strike=k, spot=row.spot, val=val, miss=miss))
        i = sess.index(val.index[-1]) + 1
    return out


def portfolio_long(tr, slots, sess, lev, frac=None):
    """Equity curve from per-name calls taken in date order when a slot is free; `frac`: premium = frac x equity."""
    by_entry = {}
    for t in tr:
        by_entry.setdefault(t["entry"], []).append(t)
    cash, open_, eq = 1e6, [], {}
    for d in sess:
        cash *= 1 + leaps_dip.rate.asof(d) / 252
        open_ = [t for t in open_ if t["exit"] >= d]
        for t in by_entry.get(d, []):
            if len(open_) < slots:
                slot = (eq[max(eq)] if eq else cash) * (frac or 1 / slots)
                t["n"] = min(lev * slot / t["spot"], slot / t["cost"]) / 100  # shortcut: fractional contracts
                cash -= t["n"] * 100 * t["cost"]
                open_.append(t)
        for t in [t for t in open_ if t["exit"] == d]:                # sell on exit day
            cash += t["n"] * 100 * t["val"].asof(d)
        eq[d] = cash + sum(t["n"] * 100 * t["val"].asof(d) for t in open_ if t["exit"] > d)
    return pd.Series(eq)


if __name__ == "__main__":
    qqq = data.bars("QQQ").adj_close
    sess = list(qqq.index[qqq.index >= START])
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    leaps_dip.TOP, names = load_top(n)                                # in_top reads leaps_dip.TOP
    res, log = {}, []
    for dd in map(float, (sys.argv[2] if len(sys.argv) > 2 else "0.1,0.2,0.3").split(",")):
        for delta in (0.50, 0.70, 0.80):
            for exit_dte, tp in ((60, 0.0),):                    # tp +100% hurt CAGR on top-10
                tr = [t for tk in names for t in trades(tk, dd, delta, exit_dte, tp)]
                for slots, lev, frac in ((5, 1, None), (10, 1, None), (10, 2, None), (3, np.inf, 0.3)):   # 30% of equity in premium, max 3
                    e = portfolio_long([dict(t) for t in tr], slots, sess, lev, frac)
                    res[f"dd{dd:.0%} d{delta} tp{tp} slots{slots} " + (f"prem{frac:.0%}" if frac else f"lev{lev}")] = stats(e) | dict(
                        trades=len(tr), win=np.mean([t["val"].iloc[-1] > t["cost"] for t in tr]),
                        avg_ret=np.mean([t["val"].iloc[-1] / t["cost"] - 1 for t in tr]),
                        cost_pct=np.mean([t["cost"] / t["spot"] for t in tr]), miss=np.mean([t["miss"] for t in tr]))
                log += [(dd, delta, tp, t["tk"], t["entry"].date(), t["exit"].date(), t["strike"], round(t["spot"], 2),
                         t["cost"], round(t["val"].iloc[-1], 2)) for t in tr]
                if delta == 0.50 and tp == 0.0:                        # shares held over the same entry/exit days
                    sh = [dict(entry=t["entry"], exit=t["exit"], px=data.bars(t["tk"]).adj_close) for t in tr]
                    for slots in (5, 10):
                        res[f"dd{dd:.0%} SHARES same days slots{slots}"] = stats(portfolio(sh, slots, sess, shares=True))
    res["QQQ buy-hold"] = stats(qqq.reindex(sess))
    pd.set_option("display.width", 200)
    print(pd.DataFrame(res).T.round(3).to_string())
    pd.DataFrame(log, columns="dd delta tp tk entry exit strike spot cost last".split()).to_csv(data.ROOT / f"leaps_buy_trades_top{n}.csv", index=False)
