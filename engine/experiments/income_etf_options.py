"""Options on option-income ETFs: is there money in them? Monthly, on each month's first session, take the expiry
nearest 30 DTE (20-45) and the strike nearest the close, hold to expiry, settle on intrinsic at the expiry close.
Legs, P&L as % of the entry close: long put at the ask, short put at the bid, short call at the bid, and the
synthetic short (short call at bid + long put at ask: short the fund with no borrow, no distributions owed).
Strikes are not adjusted for regular distributions, so a falling NAV shows up straight in the puts.
Trades spanning a split are dropped (raw strikes vs raw closes).
  deck-stack exec backend -- python -m engine.experiments.income_etf_options [TICKER ...]"""
import os
import sys
import pandas as pd
from engine import data
from engine.run import OUT

FUNDS = "MSTY CONY TSLY NVDY PLTY AMDY GOOY NVDW AMDW TSLW PLTW JEPQ JEPI QQQI SPYI".split()


def trades(tk):
    b = data.bars(tk, "2022-01-01")
    ch = pd.concat([data.chain_eod(tk, y) for y in range(max(2023, b.index[0].year), b.index[-1].year + 1)])
    ch = ch[(ch.bid > 0) & (ch.ask >= ch.bid)]
    sp = pd.to_datetime(data.splits(tk).execution_date)
    out = []
    for d in b.index.to_series().groupby(b.index.to_period("M")).first():
        day = ch[ch.date == d]
        dte = (day.expiration - d).dt.days
        day = day[(dte >= 20) & (dte <= 45)]
        if day.empty:
            continue
        exp = day.expiration.iloc[(dte[day.index] - 30).abs().argmin()]
        s = b.close[d]
        if ((sp > d) & (sp <= exp)).any() or exp > b.index[-1]:
            continue
        legs = day[day.expiration == exp].pivot_table(index="strike", columns="right", values=["bid", "ask"])
        legs = legs.dropna()
        if legs.empty:
            continue
        k = legs.index[abs(legs.index - s).argmin()]
        q = legs.loc[k]
        st = b.close[:exp].iloc[-1]
        cp, pp = max(st - k, 0), max(k - st, 0)
        out.append(dict(ticker=tk, date=d, k=k, s=s, s_exp=st,
                        spread=((q["ask", "C"] - q["bid", "C"]) / ((q["ask", "C"] + q["bid", "C"]) / 2)),
                        long_put=(pp - q["ask", "P"]) / s, short_put=(q["bid", "P"] - pp) / s,
                        short_call=(q["bid", "C"] - cp) / s,
                        synth_short=(q["bid", "C"] - q["ask", "P"] + k - st) / s,
                        synth_short_mid=((q["bid", "C"] + q["ask", "C"]) / 2 - (q["bid", "P"] + q["ask", "P"]) / 2 + k - st) / s))
    return out


if __name__ == "__main__":
    t = pd.DataFrame([r for tk in sys.argv[1:] or FUNDS for r in trades(tk)])
    cols = ["long_put", "short_put", "short_call", "synth_short", "synth_short_mid"]
    g = t.groupby("ticker")
    s = g[cols].mean().join(g.size().rename("n")).join(g.spread.median().rename("call_spread")).join(
        g.date.min().dt.strftime("%Y-%m").rename("from"))
    s.loc["ALL"] = list(t[cols].mean()) + [len(t), t.spread.median(), t.date.min().strftime("%Y-%m")]
    print("Mean P&L per ~30-day trade, % of the fund's price (long put at ask, shorts at bid):")
    print(s.to_string(formatters={c: "{:+.1%}".format for c in cols} | {"call_spread": "{:.0%}".format, "n": "{:.0f}".format}))
    print("\nWin rate:", (t[cols] > 0).mean().map("{:.0%}".format).to_dict())
    (OUT / "income_etfs").mkdir(parents=True, exist_ok=True)
    _dst = OUT / "income_etfs" / "option_trades.csv"
    _tmp = str(_dst) + ".tmp"
    t.to_csv(_tmp, index=False)
    os.replace(_tmp, _dst)
