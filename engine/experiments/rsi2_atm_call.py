"""At-the-money covered call on the live RSI(2) dip-buy sleeve (engine/live/rsi2_live.py): which call expiration earns most?

Trades replay rsi2_live.signal on daily closes (split-adjusted): buy at the close when RSI(2) < 10 and close > 200-day mean,
sell at the first later close above its 5-day mean. QQQ stands in for QQQM (QQQM has no 2020 history).
On the entry day sell 1 call per 100 shares, strike nearest the entry close, expiration nearest a target of T calendar days.
Fills: sell at the bid, buy back at the ask (touch) and both at the mid. Call open on the exit day: bought back with the shares.
Call expiring first: ITM = shares called away at the strike (trade ends there); OTM = shares held uncovered to the exit.
Return per trade = (stock P&L + dividends + call P&L) / entry close. Only trades where every target has quotes are compared.
shortcut: no early assignment before ex-dividend dates (ATM calls with a dividend inside can be assigned the day before).
CHAIN=eod (16:15, all ETFs) or CHAIN=1550 (15:50, only tickers cached at 15:50).
  deck-stack exec backend -- env PYTHONPATH=/app CHAIN=eod python -W ignore engine/experiments/rsi2_atm_call.py"""
import os

import numpy as np
import pandas as pd
from engine import data

ETFS = os.environ["ETFS"].split(",") if os.environ.get("ETFS") else ["SPY", "QQQ", "XLU", "XLP", "XLV", "IWM", "DIA", "XLK", "XLF", "XLI", "XLB", "XLY", "XLE", "EFA", "EEM"]
TARGETS = [1, 2, 3, 5, 7, 10, 14, 21, 30, 45]
CHAIN = os.environ.get("CHAIN", "eod")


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
    ch = pd.concat(ch, ignore_index=True) if ch else pd.DataFrame()
    return ch[ch.right == "C"].set_index(["date", "expiration", "strike"]).sort_index() if len(ch) else ch


def run():
    rows = []
    for tk in ETFS:
        if not (data.ROOT / ("chain_eod" if CHAIN == "eod" else "chain_1550") / tk).exists():   # uncached: the loader would fetch from ThetaData
            continue
        b, tr = trades(tk)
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
            s0, s1 = S[d0], S[d1]
            day = ch.loc[d0]
            exps = day.index.get_level_values(0).unique()
            res = {}
            for T in TARGETS:
                e = exps[np.argmin(np.abs((exps - d0).days - T))]
                if (e - d0).days < 1:
                    res = None; break
                g = day.loc[e]
                k = g.index[np.argmin(np.abs(g.index - s0))]
                q0 = g.loc[k]
                if not (q0.bid > 0):
                    res = None; break
                if e >= d1:                         # still open on the exit day: buy back with the shares
                    q1 = ch.loc[(d1, e, k)] if (d1, e, k) in ch.index else None
                    if q1 is None or not (q1.ask > 0):
                        res = None; break
                    end, called = d1, False
                    touch, mid = q0.bid - q1.ask, (q0.bid + q0.ask) / 2 - (q1.bid + q1.ask) / 2
                    stock = s1 - s0
                else:                               # expires first: settle on the expiry close
                    se = S[S.index <= e].iloc[-1]
                    called = se > k
                    end = S.index[S.index <= e][-1] if called else d1
                    touch = q0.bid - max(se - k, 0)
                    mid = (q0.bid + q0.ask) / 2 - max(se - k, 0)
                    stock = (se if called else s1) - s0
                dv = div[(div.index > d0) & (div.index <= end)].sum()
                res[T] = ((stock + dv + touch) / s0, (stock + dv + mid) / s0, (e - d0).days, called)
            if res is None:
                continue
            dv = div[(div.index > d0) & (div.index <= d1)].sum()
            r = dict(tk=tk, d0=d0, d1=d1, hold=(d1 - d0).days, base=(s1 - s0 + dv) / s0)
            for T, (a, m, n, cl) in res.items():
                r |= {f"t{T}": a, f"m{T}": m, f"dte{T}": n, f"c{T}": cl}
            rows.append(r)
    return pd.DataFrame(rows)


def tails(x):
    x = x.sort_values()
    return f"{x.mean()*100:6.2f} {x.median()*100:6.2f} {(x > 0).mean()*100:4.0f} {x.iloc[:5].sum()*100:7.1f} {x.iloc[-5:].sum()*100:6.1f} {(x.sum() - x.iloc[-5:].sum())*100:7.1f} {x.sum()*100:7.1f}"


if __name__ == "__main__":
    df = run()
    os.makedirs("engine/reports/data", exist_ok=True)
    df.to_csv(f"engine/reports/data/rsi2_atm_call_{CHAIN}.csv", index=False)
    print(f"CHAIN={CHAIN}  trades {len(df)}  tickers {df.tk.nunique()}  median hold {df.hold.median():.0f} cal days")
    print("per-trade return %: mean median win% | worst5 sum, best5 sum, sum w/o best5, total sum")
    print(f"{'no call':>14} {tails(df.base)}")
    for T in TARGETS:
        print(f"{'T'+str(T)+' touch':>14} {tails(df[f't{T}'])}   called {df[f'c{T}'].mean()*100:3.0f}%  dte {df[f'dte{T}'].median():.0f}")
        print(f"{'T'+str(T)+' mid':>14} {tails(df[f'm{T}'])}")
    df["y"] = df.d0.dt.year
    cols = ["base"] + [f"t{T}" for T in TARGETS]
    print("\nsum of returns % by year (touch fills)")
    print((df.groupby("y")[cols].sum() * 100).round(1).to_string())
    print("\nIS 2020-24 vs OOS 2025-26 sum % (touch)")
    print((df.groupby(df.y >= 2025)[cols].sum() * 100).round(1).rename(index={False: "IS", True: "OOS"}).to_string())
    print("\nsum % by ticker (touch)")
    print((df.groupby("tk")[cols].sum() * 100).round(1).to_string())
    print("\nsplit by base outcome (touch sum %): trades where shares fell vs rose")
    print((df.groupby(df.base > 0)[cols].sum() * 100).round(1).rename(index={False: "down", True: "up"}).to_string())
