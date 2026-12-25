"""Calls on the RSI(2) dip-buy sleeve other than a plain covered call (refuted in rsi2_atm_call.md): can any beat holding the shares?

Same trades as rsi2_atm_call.trades (entry close d0, exit close d1). Returns per trade as % of the entry close (1 share).
1. Stock replacement: buy 1 call per share at delta 0.9 / 0.8 / 0.7 / 0.5 (Black-Scholes delta from the mid's implied vol),
   expiration nearest T calendar days, at the ask; sell it at the bid on d1 (expired first: intrinsic, then cash).
   The cash not spent on the call earns BIL over the hold; no dividends.
2. Implied-vol filter: the covered calls of rsi2_atm_call (engine/reports/data/rsi2_atm_call_{CHAIN}.csv, touch fills)
   sold only when the entry's at-the-money implied vol (expiration nearest 7 days) / 20-session realized vol >= k; else no call.
3. Call at the exit: on d1, instead of selling the shares, sell 1 at-the-money call (strike nearest the close) expiring
   nearest T days at the bid; at expiry the shares are called at the strike or sold at the close.
   The baseline here is selling the shares at d1 (extension return, % of d1 close).
CHAIN=1550 (SPY QQQ IWM XLK) or eod (14 ETFs; 16:15 quotes, spreads wide).
  deck-stack exec backend -- env PYTHONPATH=/app CHAIN=1550 python -W ignore engine/experiments/rsi2_call_variants.py"""
import numpy as np
import pandas as pd
from engine import data, vol
from engine.experiments.rsi2_atm_call import CHAIN, ETFS, chains, trades

REPL = [(dl, T) for dl in (.9, .8, .7, .5) for T in (7, 14, 30, 45)]
EXIT_T = [1, 2, 3, 5, 7]


def near_delta(g, s, T, dl):
    """Strike of chain slice g (index strike, columns bid/ask) whose delta is nearest dl."""
    g = g[g.bid > 0]
    if not len(g):
        return None
    dlt = vol.bs_delta(s, g.index, T, vol.implied_vol((g.bid + g.ask) / 2, s, g.index, T, "C"), "C")
    ok = ~np.isnan(dlt)
    return g.index[ok][np.argmin(np.abs(dlt[ok] - dl))] if ok.any() else None


def run():
    bil = data.bars("BIL", "2019-01-01")["adj_close"]
    rows, ext = [], []
    for tk in ETFS:
        if not (data.ROOT / ("chain_eod" if CHAIN == "eod" else "chain_1550") / tk).exists():
            continue
        b, tr = trades(tk)
        ch = chains(tk)
        if not len(ch):
            continue
        S, rv = b["close"], np.log(b["adj_close"]).diff().rolling(20).std() * 252 ** .5
        div = data.dividends(tk)
        div = pd.Series(div.cash_amount.values, pd.to_datetime(div.ex_dividend_date)).groupby(level=0).sum() if len(div) else pd.Series(dtype=float)
        days = set(ch.index.get_level_values(0))
        for d0, d1 in tr:
            if d0 not in days or d1 not in days:
                continue
            s0, s1 = S[d0], S[d1]
            day = ch.loc[d0]; exps = day.index.get_level_values(0).unique()
            r = dict(tk=tk, d0=d0, d1=d1, base=(s1 - s0 + div[(div.index > d0) & (div.index <= d1)].sum()) / s0)
            e7 = exps[np.argmin(np.abs((exps - d0).days - 7))]
            g = day.loc[e7]; k = g.index[np.argmin(np.abs(g.index - s0))]
            iv = vol.implied_vol((g.loc[k].bid + g.loc[k].ask) / 2, s0, k, max((e7 - d0).days, 1) / 365, "C")
            r["ivrv"], r["iv"] = float(iv) / rv[d0], float(iv)
            # 4. covered call struck at the exit level: the listed strike at or above the entry's 5-day mean, at the bid
            m5 = S[S.index <= d0].iloc[-5:].mean()
            for T in EXIT_T:
                e = exps[np.argmin(np.abs((exps - d0).days - T))]
                g = day.loc[e]; g = g[g.index >= m5]
                if (e - d0).days < 1 or not len(g) or not g.iloc[0].bid > 0:
                    continue
                k, q0 = g.index[0], g.iloc[0]
                if e >= d1:
                    if (d1, e, k) not in ch.index:
                        continue
                    pnl = s1 - s0 + q0.bid - ch.loc[(d1, e, k)].ask
                else:
                    se = S[S.index <= e].iloc[-1]
                    pnl = (k if se > k else s1) - s0 + q0.bid   # called at the strike, or held uncovered to the exit
                r[f"m5 {T}"] = (pnl + div[(div.index > d0) & (div.index <= d1)].sum()) / s0
            cash = bil[d1] / bil[d0] - 1
            for dl, T in REPL:
                e = exps[np.argmin(np.abs((exps - d0).days - T))]
                k = near_delta(day.loc[e], s0, max((e - d0).days, 1) / 365, dl)
                if k is None:
                    continue
                c0 = day.loc[(e, k)].ask
                if e <= d1:
                    se = S[S.index <= e].iloc[-1]; c1 = max(se - k, 0)
                elif (d1, e, k) in ch.index:
                    c1 = ch.loc[(d1, e, k)].bid
                else:
                    continue
                r["repl %.1f %d" % (dl, T)] = (c1 - c0 + (s0 - c0) * cash) / s0
            rows.append(r)
            # 3. call sold at the exit
            x = dict(tk=tk, d1=d1)
            e1 = ch.loc[d1]; ex1 = e1.index.get_level_values(0).unique()
            ex1 = ex1[ex1 > d1]
            for T in EXIT_T:
                if not len(ex1):
                    break
                e = ex1[np.argmin(np.abs((ex1 - d1).days - T))]
                g = e1.loc[e]; k = g.index[np.argmin(np.abs(g.index - s1))]
                if not g.loc[k].bid > 0 or e > S.index[-1]:
                    continue
                se = S[S.index <= e].iloc[-1]
                x[T] = (min(se, k) + g.loc[k].bid - s1 + div[(div.index > d1) & (div.index <= e)].sum() * (se <= k)) / s1
                k3 = near_delta(g, s1, max((e - d1).days, 1) / 365, .3)
                if k3 is not None:
                    x[f"otm {T}"] = (min(se, k3) + g.loc[k3].bid - s1 + div[(div.index > d1) & (div.index <= e)].sum() * (se <= k3)) / s1
                x[f"hold {T}"] = (se - s1 + div[(div.index > d1) & (div.index <= e)].sum()) / s1
            ext.append(x)
    return pd.DataFrame(rows), pd.DataFrame(ext)


def tails(x):
    x = x.dropna().sort_values()
    return (f"n {len(x):3d}  median {x.median()*100:5.2f}  win {(x > 0).mean()*100:3.0f}  worst5 {x.iloc[:5].sum()*100:6.1f}  "
            f"best5 {x.iloc[-5:].sum()*100:5.1f}  w/o best5 {(x.sum() - x.iloc[-5:].sum())*100:6.1f}  sum {x.sum()*100:6.1f}")


def split(df, c):
    oos = df.d0 >= "2025-01-01"
    return f"IS {df.loc[~oos, c].sum()*100:6.1f} vs {df.loc[~oos, 'base'].sum()*100:6.1f}  OOS {df.loc[oos, c].sum()*100:5.1f} vs {df.loc[oos, 'base'].sum()*100:5.1f}"


if __name__ == "__main__":
    df, ext = run()
    print(f"CHAIN={CHAIN} trades {len(df)} tickers {df.tk.nunique()}")
    print(f"{'hold shares':>22}  {tails(df.base)}")
    print("\n1. stock replacement (call at the ask, sold at the bid, spare cash in BIL), same trades as the row's n")
    for key in REPL:
        c = "repl %.1f %d" % key
        if c in df:
            m = df[c].notna()
            print(f"{'delta %.1f %dd' % key:>22}  {tails(df[c])}   shares on same trades {df.base[m].sum()*100:6.1f}   {split(df[m], c)}")
    print("   stock replacement only when entry implied vol / realized vol < k (cheap calls), shares otherwise")
    for key in [(.9, 30), (.8, 30), (.7, 14), (.5, 7)]:
        c = "repl %.1f %d" % key
        for k in (.9, 1.0, 1.1):
            on = (df.ivrv < k) & df[c].notna()
            df["f"] = np.where(on, df[c], df.base)
            print(f"{'delta %.1f %dd ivrv<%.1f' % (*key, k):>22}  on {on.mean()*100:3.0f}%  {tails(df.f)}   {split(df, 'f')}")
    cc = pd.read_csv(f"engine/reports/data/rsi2_atm_call_{CHAIN}.csv", parse_dates=["d0"])
    df = df.merge(cc[["tk", "d0"] + [c for c in cc if c.startswith("t 0.")]], on=["tk", "d0"], how="left")
    print("\n2. covered call only when entry implied vol / realized vol >= k (else hold), sum % touch | IS vs base | OOS vs base")
    print(f"   ivrv quartiles {df.ivrv.quantile([.25, .5, .75]).round(2).tolist()}")
    for col in ["t 0.20 3", "t 0.30 5", "t 0.50 5", "t 0.20 14", "t 0.30 30"]:
        for k in (1.0, 1.2, 1.5):
            on = (df.ivrv >= k) & df[col].notna()
            df["f"] = np.where(on, df[col], df.base)
            print(f"{col + ' k' + str(k):>22}  sold on {on.mean()*100:3.0f}%  {tails(df.f)}   {split(df, 'f')}")
    print("   implied-vol LEVEL filter: sell only when entry at-the-money IV < k (calm markets)")
    for col in ["t 0.20 3", "t 0.30 5", "t 0.50 5"]:
        for k in (.15, .20, .25):
            on = (df.iv < k) & df[col].notna()
            df["f"] = np.where(on, df[col], df.base)
            print(f"{col + ' iv<' + str(k):>22}  sold on {on.mean()*100:3.0f}%  {tails(df.f)}   {split(df, 'f')}")
    print("\n4. covered call struck at the entry's 5-day mean (the exit level), touch fills")
    for T in EXIT_T:
        c = f"m5 {T}"
        if c in df:
            m = df[c].notna()
            print(f"{c:>22}  {tails(df[c])}   shares on same trades {df.base[m].sum()*100:6.1f}   {split(df[m], c)}")
    print("\n3. at-the-money call sold at the exit instead of selling the shares (extension vs selling at d1 | vs holding to the expiry)")
    ext["y"] = ext.d1.dt.year >= 2025
    for T in EXIT_T:
        if T in ext:
            print(f"{str(T) + 'd':>22}  {tails(ext[T])}   IS {ext.loc[~ext.y, T].sum()*100:6.1f} OOS {ext.loc[ext.y, T].sum()*100:5.1f}   just hold {ext[f"hold {T}"].sum()*100:6.1f}")
            if f"otm {T}" in ext:
                print(f"{str(T) + 'd delta 0.30':>22}  {tails(ext[f'otm {T}'])}   IS {ext.loc[~ext.y, f'otm {T}'].sum()*100:6.1f} OOS {ext.loc[ext.y, f'otm {T}'].sum()*100:5.1f}")
