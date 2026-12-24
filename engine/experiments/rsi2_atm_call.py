"""Covered call on the live RSI(2) dip-buy sleeve (engine/live/rsi2_live.py): which strike and expiration earn most?

Trades replay rsi2_live.signal on daily closes (split-adjusted): buy at the close when RSI(2) < 10 and close > 200-day mean,
sell at the first later close above its 5-day mean. QQQ stands in for QQQM (QQQM has no 2020 history).
On the entry day sell 1 call per 100 shares: strike at delta 0.50 (nearest the entry close, at the money), 0.30 or 0.20
(Black-Scholes delta from the mid's implied vol), expiration nearest a target of T calendar days.
Fills: sell at the bid, buy back at the ask (touch) and both at the mid. Call open on the exit day: bought back with the shares.
Call expiring first: ITM = shares called away at the strike (trade ends there); OTM = shares held uncovered to the exit.
Early assignment: on the session before an ex-dividend date, an ITM call whose ask minus intrinsic is under the dividend is
assigned at that close (the shares go, the dividend is lost).
Return per trade = (stock P&L + dividends + call P&L) / entry close. Only trades where every variant has quotes are compared.
Sleeve equity: each trade holds 1/15 of the sleeve, marked daily (call at its mid, the entry and exit at the touch; a
missing mid carries the last one), so Sharpe / drawdown include the days between entry and exit.
CHAIN=eod (16:15, all cached ETFs) or CHAIN=1550 (15:50, only tickers cached at 15:50; FETCH=1 first fetches the held
sessions' 15:50 chains from ThetaData); ETFS=SPY,QQQ limits the tickers.
  deck-stack exec backend -- env PYTHONPATH=/app CHAIN=eod python -W ignore engine/experiments/rsi2_atm_call.py"""
import os

import numpy as np
import pandas as pd
from engine import data, vol

ETFS = os.environ["ETFS"].split(",") if os.environ.get("ETFS") else ["SPY", "QQQ", "XLU", "XLP", "XLV", "IWM", "DIA", "XLK", "XLF", "XLI", "XLB", "XLY", "XLE", "EFA", "EEM"]
TARGETS = [1, 2, 3, 5, 7, 10, 14, 21, 30, 45]
DELTAS = [.5, .3, .2]
CHAIN = os.environ.get("CHAIN", "eod")
FETCH = CHAIN == "1550" and os.environ.get("FETCH") == "1"


def trades(tk):
    b = data.bars(tk, "2019-01-01")
    c = b["adj_close"]
    d = c.diff(); u = d.clip(lower=0).ewm(alpha=.5).mean(); v = (-d).clip(lower=0).ewm(alpha=.5).mean()
    buy = ((100 - 100 / (1 + u / v)) < 10) & (c > c.rolling(200).mean())
    sell = c > c.rolling(5).mean()
    out, i, idx = [], 0, c.index
    while i < len(idx):
        if buy.iloc[i] and idx[i] >= pd.Timestamp("2020-01-02"):
            j = next((k for k in range(i + 1, len(idx)) if sell.iloc[k]), None)
            if j is None:
                break
            out.append((idx[i], idx[j])); i = j + 1
        else:
            i += 1
    return b, out


def chains(tk):
    load = data.chain_eod if CHAIN == "eod" else data.chain_at
    ch = []
    for y in range(2020, 2026):
        if not (data.ROOT / ("chain_eod" if CHAIN == "eod" else "chain_1550") / tk / f"{y}.parquet").exists():
            continue
        try:
            ch.append(load(tk, y))
        except Exception as x:
            print(tk, y, "no chain:", str(x)[:80])
    last = sorted((data.ROOT / ("chain_eod" if CHAIN == "eod" else "chain_1550") / tk).glob("2026_*.parquet"))
    if last:   # newest cached copy: the loader would refetch the running year from ThetaData every day
        ch.append(pd.read_parquet(last[-1]).assign(date=lambda x: pd.to_datetime(x.date), expiration=lambda x: pd.to_datetime(x.expiration)))
    if CHAIN == "1550":   # per-day cache (FETCH=1 fills it on held sessions only) for years without a year file
        have = {int(f.stem[:4]) for f in (data.ROOT / "chain_1550" / tk).glob("20*.parquet")}
        ch += [pd.read_parquet(f) for f in sorted((data.ROOT / "chain_1550" / tk / "days").glob("*.parquet")) if int(f.stem[:4]) not in have]
    ch = pd.concat([x for x in ch if len(x)], ignore_index=True) if ch else pd.DataFrame()
    if len(ch):
        ch = ch.astype({"date": "datetime64[ns]", "expiration": "datetime64[ns]", "strike": float, "bid": float, "ask": float})
    return ch[ch.right == "C"].set_index(["date", "expiration", "strike"]).sort_index() if len(ch) else ch


def pick(day, e, s0, d0, dl):
    """Strike of the call expiring e: nearest the spot for delta 0.50, else nearest the delta (OTM strikes only)."""
    g = day.loc[e]
    if dl == .5:
        return g.index[np.argmin(np.abs(g.index - s0))]
    g = g[(g.index > s0) & (g.bid > 0)]
    if not len(g):
        return None
    T = max((e - d0).days, 1) / 365
    dlt = vol.bs_delta(s0, g.index, T, vol.implied_vol((g.bid + g.ask) / 2, s0, g.index, T, "C"), "C")
    ok = ~np.isnan(dlt)
    return g.index[ok][np.argmin(np.abs(dlt[ok] - dl))] if ok.any() else None


def run():
    rows, daily = [], {}
    for tk in ETFS:
        if not FETCH and not (data.ROOT / ("chain_eod" if CHAIN == "eod" else "chain_1550") / tk).exists():   # uncached: the loader would fetch from ThetaData
            continue
        b, tr = trades(tk)
        if FETCH:   # 15:50 chains of the held sessions only (THREADS=1 job; cached per day, so a cut run resumes)
            for d0, d1 in tr:
                for t in b.index[(b.index >= d0) & (b.index <= d1)]:
                    data.chain_day(tk, t)
        ch = chains(tk)
        print(tk, len(tr), "trades", len(ch), "call quotes", flush=True)
        if not len(ch):
            continue
        S = b["close"]
        div = data.dividends(tk)
        div = pd.Series(div.cash_amount.values, pd.to_datetime(div.ex_dividend_date)).groupby(level=0).sum() if len(div) else pd.Series(dtype=float)
        days = set(ch.index.get_level_values(0))
        for d0, d1 in tr:
            if d0 not in days:
                continue
            s0 = S[d0]
            sess = S.index[(S.index >= d0) & (S.index <= d1)]
            day = ch.loc[d0]
            exps = day.index.get_level_values(0).unique()
            res, marks = {}, {}
            for dl in DELTAS:
                for T in TARGETS:
                    e = exps[np.argmin(np.abs((exps - d0).days - T))]
                    k = pick(day, e, s0, d0, dl) if (e - d0).days >= 1 else None
                    q0 = day.loc[(e, k)] if k is not None else None
                    if q0 is None or not (q0.bid > 0):
                        res = None; break
                    mid0 = (q0.bid + q0.ask) / 2
                    v, end, called, early, last = [], d1, False, False, mid0
                    for i, t in enumerate(sess):
                        st = S[t]
                        q = ch.loc[(t, e, k)] if (t, e, k) in ch.index else None
                        if q is not None and q.ask > 0:
                            last = (q.bid + q.ask) / 2
                        nxt = sess[i + 1] if i + 1 < len(sess) else None
                        dvn = div.get(nxt, 0) if nxt is not None else 0
                        if t == d0:
                            v.append(st - mid0); continue
                        if t >= e or (S.index[S.index > t][:1] > e).all():   # expiry close (or the last session before it)
                            called = st > k
                            v.append(st - max(st - k, 0))
                            if called:
                                end = t; break
                            v += [S[u] for u in sess[i + 1:]]                # uncovered to the exit
                            break
                        if dvn and st > k and q is not None and q.ask - (st - k) < dvn:   # early assignment before the ex-date
                            v.append(k); end, called, early = t, True, True; break
                        if t == d1:
                            if q is None or not (q.ask > 0):
                                res = None; break
                            v.append(st - last); break
                        v.append(st - last)
                    if res is None:
                        break
                    if end == d1 and e > d1:
                        q1 = ch.loc[(d1, e, k)]
                        touch_exit = q1.ask - (q1.bid + q1.ask) / 2   # buy back at the ask, not the mid
                    else:
                        touch_exit = 0.0
                    mark = pd.Series(v, sess[:len(v)]) + mid0 + div[(div.index > d0) & (div.index <= end)].reindex(sess[:len(v)]).fillna(0).cumsum()
                    tch = mark - (mid0 - q0.bid); tch.iloc[-1] -= touch_exit   # sold at the bid, bought back at the ask
                    res[(dl, T)] = ((tch.iloc[-1] - s0) / s0, (mark.iloc[-1] - s0) / s0, (e - d0).days, called, early)
                    marks[(dl, T)] = tch
                if res is None:
                    break
            if res is None:
                continue
            base = S[sess] + div[(div.index > d0) & (div.index <= d1)].reindex(sess).fillna(0).cumsum()
            r = dict(tk=tk, d0=d0, d1=d1, hold=(d1 - d0).days, base=(base.iloc[-1] - s0) / s0)
            for key, (a, m, n, cl, ea) in res.items():
                r |= {("t",) + key: a, ("m",) + key: m, ("dte",) + key: n, ("c",) + key: cl, ("e",) + key: ea}
            rows.append(r)
            for key, mk in [("base", base)] + list(marks.items()):   # daily P&L as a share of the sleeve (1/15 per trade)
                daily.setdefault(key, []).append(mk.diff().fillna(mk.iloc[0] - s0) / s0 / 15)
    return pd.DataFrame(rows), {k: pd.concat(v).groupby(level=0).sum() for k, v in daily.items()}


def tails(x):
    x = x.sort_values()
    return f"{x.mean()*100:6.2f} {x.median()*100:6.2f} {(x > 0).mean()*100:4.0f} {x.iloc[:5].sum()*100:7.1f} {x.iloc[-5:].sum()*100:6.1f} {(x.sum() - x.iloc[-5:].sum())*100:7.1f} {x.sum()*100:7.1f}"


def lab(key):
    return "no call" if key == "base" else f"delta {key[0]:.2f} T{key[1]}"


def sleeve(r, idx):
    """Daily sleeve returns (share of the starting sleeve, not compounded) -> CAGR %, Sharpe, max drawdown %."""
    r = r.reindex(idx, fill_value=0.0); eq = 1 + r.cumsum()
    return f"CAGR {(eq.iloc[-1] ** (252 / len(r)) - 1) * 100:5.2f}  Sharpe {r.mean() / r.std() * 252 ** .5:5.2f}  DD {(eq / eq.cummax() - 1).min() * 100:6.2f}"


if __name__ == "__main__":
    df, daily = run()
    os.makedirs("engine/reports/data", exist_ok=True)
    keys = [(dl, T) for dl in DELTAS for T in TARGETS]
    df.rename(columns={("t",) + k: "t %.2f %d" % k for k in keys}).to_csv(f"engine/reports/data/rsi2_atm_call_{CHAIN}.csv", index=False)
    print(f"CHAIN={CHAIN}  trades {len(df)}  tickers {df.tk.nunique()}  median hold {df.hold.median():.0f} cal days")
    print("per-trade return %: mean median win% | worst5 sum, best5 sum, sum w/o best5, total sum")
    print(f"{'no call':>17} {tails(df.base)}")
    for k in keys:
        print(f"{lab(k) + ' touch':>23} {tails(df[('t',) + k])}   called {df[('c',) + k].mean()*100:3.0f}%  early {df[('e',) + k].sum():3d}  dte {df[('dte',) + k].median():.0f}")
        print(f"{lab(k) + ' mid':>23} {tails(df[('m',) + k])}")
    idx = pd.bdate_range(df.d0.min(), df.d1.max())
    oos = idx >= "2025-01-01"
    print("\nsleeve equity (each trade 1/15 of the sleeve, touch fills, daily marks): all | IS 2020-24 | OOS 2025-26")
    for k in ["base"] + keys:
        print(f"{lab(k):>17}  {sleeve(daily[k], idx)} | {sleeve(daily[k], idx[~oos])} | {sleeve(daily[k], idx[oos])}")
    df["y"] = df.d0.dt.year
    cols = ["base"] + [("t",) + k for k in keys]
    name = {c: "no call" if c == "base" else "%.1f/%d" % c[1:] for c in cols}
    print("\nsum of returns % by year (touch fills)")
    print((df.groupby("y")[cols].sum() * 100).round(1).rename(columns=name).T.to_string())
    print("\nsum % by ticker (touch)")
    print((df.groupby("tk")[cols].sum() * 100).round(1).rename(columns=name).T.to_string())
    print("\nsplit by base outcome (touch sum %): trades where shares fell vs rose")
    print((df.groupby(df.base > 0)[cols].sum() * 100).round(1).rename(columns=name, index={False: "down", True: "up"}).T.to_string())
