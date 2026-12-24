"""The live wheel's call timing on the RSI(2) dip-buy sleeve: while a sleeve trade holds the shares, sell a call only on
weak days (adj close < EMA50, residual DD score (isortino) < 0, red day: the wheel's down+intra rule), one at a time,
at the bid. At its expiry the shares are called at the strike (trade ends there) or the call expires and the trade goes on;
a call still open at the sleeve's exit is bought back at the ask. Variants: every held day instead of weak days;
weak days except the entry day. Early assignment ignored (<= 2 cases in rsi2_atm_call.md). Returns % of the entry close.
  deck-stack exec backend -- env PYTHONPATH=/app CHAIN=1550 python -W ignore engine/experiments/rsi2_weakday_call.py"""
import numpy as np
import pandas as pd
from engine import data, indicators as ind
from engine.config import Config
from engine.experiments.rsi2_atm_call import CHAIN, ETFS, chains, trades, pick
from engine.experiments.rsi2_call_variants import tails, split

RULES = [(r, dl, T) for r in ("weak", "weak not entry", "every") for dl in (.5, .3) for T in (3, 7)]


def run():
    spy = data.bars("SPY", "2019-01-01")["adj_close"]
    rows = []
    for tk in ETFS:
        if not (data.ROOT / ("chain_eod" if CHAIN == "eod" else "chain_1550") / tk).exists():
            continue
        b, tr = trades(tk)
        ch = chains(tk)
        if not len(ch):
            continue
        S, a = b["close"], b["adj_close"]
        x = ind.independent(a, spy.reindex(a.index).ffill(), Config().stock)
        weak = (a < ind.ema(a, 50)) & (x.isortino < 0) & (a < b["adj_open"])
        div = data.dividends(tk)
        div = pd.Series(div.cash_amount.values, pd.to_datetime(div.ex_dividend_date)).groupby(level=0).sum() if len(div) else pd.Series(dtype=float)
        days = set(ch.index.get_level_values(0))
        for d0, d1 in tr:
            if d0 not in days or d1 not in days:
                continue
            s0 = S[d0]
            dv = lambda end: div[(div.index > d0) & (div.index <= end)].sum()
            r = dict(tk=tk, d0=d0, base=(S[d1] - s0 + dv(d1)) / s0)
            sess = S.index[(S.index >= d0) & (S.index <= d1)]
            for rule, dl, T in RULES:
                prem, call, pnl, n = 0.0, None, None, 0
                for t in sess:
                    if call and t >= call[0]:                    # expiry reached: settle on the last close <= expiry
                        se = S[S.index <= call[0]].iloc[-1]
                        if se > call[1]:
                            pnl = call[1] - s0 + prem + dv(call[0]); break
                        call = None
                    if t == d1:
                        if call:
                            if (d1, call[0], call[1]) not in ch.index:
                                break
                            prem -= ch.loc[(d1, call[0], call[1])].ask
                        pnl = S[d1] - s0 + prem + dv(d1); break
                    on = weak[t] if rule != "every" else True
                    if call or not on or (rule == "weak not entry" and t == d0) or t not in days:
                        continue
                    day = ch.loc[t]; exps = day.index.get_level_values(0).unique(); exps = exps[exps > t]
                    if not len(exps):
                        continue
                    e = exps[np.argmin(np.abs((exps - t).days - T))]
                    k = pick(day, e, S[t], t, dl)
                    if k is None or not day.loc[(e, k)].bid > 0:
                        continue
                    prem += day.loc[(e, k)].bid; call = (e, k); n += 1
                if pnl is not None:
                    r[f"{rule} {dl:.1f} {T}"], r[f"n {rule} {dl:.1f} {T}"] = pnl / s0, n
            rows.append(r)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    df = run()
    df.to_csv(f"engine/reports/data/rsi2_weakday_call_{CHAIN}.csv", index=False)
    print(f"CHAIN={CHAIN} trades {len(df)} tickers {df.tk.nunique()}, sum of per-trade % | IS (< 2025) vs hold | OOS vs hold")
    print(f"{'hold shares':>24}  {tails(df.base)}")
    for rule, dl, T in RULES:
        c = f"{rule} {dl:.1f} {T}"
        if c in df:
            m = df[c].notna()
            print(f"{c:>24}  calls/trade {df.loc[m, 'n ' + c].mean():.2f}  {tails(df[c])}   hold same {df.base[m].sum()*100:6.1f}   {split(df[m], c)}")
