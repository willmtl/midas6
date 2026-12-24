"""Dip-signal (leaps_buy: top-10, 30% below the 252-day high) multi-leg structures, all legs on one ~`dte` expiration:
synthetic long (+C ATM -P ATM), synthetic + short call (-C 20% OTM), risk reversal (+C 10% OTM -P 10% OTM), zero-cost
collar (shares +P 10% OTM -C 10% OTM) and the plain ATM call. Long legs bought at the ask / marked at the bid, short
legs the reverse; out at <= 60 DTE, re-entry while the dip lasts. Sized by share exposure (lev x slot / spot).
shortcut: margin is reported (peak Reg-T short-put requirement / equity), not enforced; collar shares use adj close (split-adjusted only) plus their cash dividends (ex-date, held as cash).
  deck-stack exec backend -- python -m engine.experiments.leaps_combo [target DTE=365]"""
import sys, types
import numpy as np
import pandas as pd
from engine import data
from engine.backtest import Ticker, pick
from engine.experiments.leaps_buy import portfolio_long
from engine.experiments.leaps_dip import COSTS, START, chain_day, in_top, load_top, marks, stats
from engine.experiments import leaps_dip

LEGS = {"call": [("C", 1, 0.0)], "synthetic": [("C", 1, 0.0), ("P", -1, 0.0)],
        "synthetic -C1.2": [("C", 1, 0.0), ("P", -1, 0.0), ("C", -1, 0.2)],
        "risk reversal": [("C", 1, 0.1), ("P", -1, 0.1)], "collar": [("S", 1, 0), ("P", 1, 0.1), ("C", -1, 0.1)]}


def combo(tk, dd, legs, dte=365, exit_dte=60):
    """Per-name sequential structures: [dict(entry, exit, cost, spot, val: Series per pre-split share)]."""
    b = data.bars(tk)
    a = b.adj_close
    sig = a / a.rolling(252, min_periods=120).max() - 1 <= -dd
    sess, top = list(b.index[b.index >= START]), in_top(tk)
    split = {pd.Timestamp(d): t / f for d, f, t in zip(*data.splits(tk)[["execution_date", "split_from", "split_to"]].T.values)}
    dv = data.dividends(tk)
    dps = (dv.groupby(pd.to_datetime(dv.ex_dividend_date)).cash_amount.sum().reindex(b.index, fill_value=0) * a / b.close
           if len(dv) else pd.Series(0.0, b.index))                   # cash dividend per split-adjusted share
    out, i = [], 0
    while i < len(sess) - 1:
        d, f = sess[i], sess[i + 1]
        if not (sig.get(d, False) and top(d)):
            i += 1; continue
        rows = []
        for r, sgn, x in legs:
            if r == "S":
                continue
            ns = types.SimpleNamespace(chain={f: chain_day(tk, f, "call" if r == "C" else "put")}, close=b.close, tk=tk, divs={})
            rows.append(pick(Ticker._surface(ns, f, r, leaps_dip.rate.asof(f)), 0.5, dte, (0.35, 0.65), COSTS, "pct", x))
        if any(x is None for x in rows) or len({x.expiration for x in rows}) > 1:
            i += 1; continue
        exp, spot = rows[0].expiration, rows[0].spot
        life = [g for g in sess if f <= g <= min(exp, sess[-1])]
        stop = [g for g in life if g > f and (exp - g).days <= exit_dte]
        life = life[:life.index(stop[0]) + 1] if stop else life
        m = np.prod([s for x, s in split.items() if f < x <= exp])
        val, cost, it = pd.Series(0.0, life), 0.0, iter(rows)
        und, margin = spot * a.reindex(life) / a[f], pd.Series(0.0, life)
        for r, sgn, x in legs:
            if r == "S":
                val += spot * (a.reindex(life) + dps.reindex(life).where(pd.Index(life) > f, 0).cumsum()) / a[f]; cost += spot; continue
            row = next(it)
            v = marks(tk, exp, row.strike, f, life[-1], split, "call" if r == "C" else "put", "bid" if sgn > 0 else "ask")
            v = v.reindex(life).ffill().fillna(row.bid if sgn > 0 else row.ask)
            if exp <= life[-1]:                                       # held to expiry: intrinsic on the raw close
                S = b.close.asof(exp) * m
                v.iloc[-1] = max(S - row.strike, 0) if r == "C" else max(row.strike - S, 0)
            val += sgn * v; cost += sgn * (row.ask if sgn > 0 else row.bid)
            if r == "P" and sgn < 0:                                  # Reg-T naked put: 20% of spot - OTM + put, min 10% of strike
                margin += np.maximum(0.2 * und - np.maximum(und - row.strike, 0) + v, 0.1 * row.strike + v)
        out.append(dict(tk=tk, entry=f, exit=life[-1], cost=cost, spot=spot, val=val, margin=margin))
        i = sess.index(life[-1]) + 1
    return out


if __name__ == "__main__":
    dte = int(sys.argv[1]) if len(sys.argv) > 1 else 365
    from engine.experiments.income_etfs import total_return   # adj_close is split-only: benchmarks / parked cash with dividends
    qqq = total_return("QQQ")[0]
    qret = qqq.pct_change()
    _, names = load_top(10)
    sess = list(qqq.index[qqq.index >= START])
    based = lambda e: pd.concat([pd.Series(1e6, [qqq.index[qqq.index < e.index[0]][-1]]), e])   # base one session before the window: keeps day one
    res = {}
    for name, legs in LEGS.items():
        tr = [t for tk in names for t in combo(tk, 0.3, legs, dte)]
        for lev, park in ((1, None), (2, None), (2, qret)):
            e = portfolio_long(trs := [dict(t) for t in tr], 10, sess, lev, None, park)
            need = sum((t["n"] * 100 * t["margin"]).reindex(e.index, fill_value=0) for t in trs if "n" in t)
            e21 = portfolio_long([dict(t) for t in tr], 10, [d for d in sess if d.year >= 2021], lev, None, park)
            res[f"{name} lev{lev}" + (" +QQQ" if park is not None else "")] = stats(based(e)) | dict(
                margin_max=round((need / e).max(), 2), cagr21=stats(based(e21))["cagr"], dd21=stats(based(e21))["max_dd"],
                trades=len(tr), net_debit_pct=round(np.mean([t["cost"] / t["spot"] for t in tr]), 3),
                pnl_pct_spot=round(np.mean([(t["val"].iloc[-1] - t["cost"]) / t["spot"] for t in tr]), 3))
    q0 = qqq[qqq.index < START].index[-1]
    res["QQQ"] = stats(qqq[qqq.index >= q0] / qqq[q0] * 1e6)
    print(pd.DataFrame(res).T.to_string())
