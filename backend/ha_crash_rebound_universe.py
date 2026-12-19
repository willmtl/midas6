"""Does the 'MSFT 2026-06-29' setup work across large caps, and does Heikin-Ashi add anything?
Setup: 2nd green HA candle after >=3 red, close >=15% below 52w high, RSI14 <=35 in last 5d, 1st green day >=+2%.
Buy next open, hold 42 trading days. Controls: same drawdown/oversold/up-day filter without HA; any day in a
>=15% drawdown; any day. Events per ticker are non-overlapping (next one >=42d later). Since 1990.
Run: deck-stack exec backend -- python ha_crash_rebound_universe.py
shortcut: today's large caps only (survivorship bias flatters every row equally); compare rows, not levels.
"""
import numpy as np
import pandas as pd
import yfinance as yf

TICKERS = ("AAPL MSFT AMZN GOOGL META NVDA TSLA BRK-B JPM V UNH XOM JNJ PG MA HD CVX MRK ABBV KO PEP COST WMT "
           "MCD CSCO ORCL INTC IBM ADBE CRM AMD QCOM TXN AVGO NFLX DIS NKE BA CAT GE MMM HON LMT RTX UPS "
           "GS MS BAC C WFC AXP PFE LLY BMY AMGN GILD TMO ABT MDT CVS T VZ CMCSA SBUX LOW TGT F GM SPY QQQ").split()
H = 42


if __name__ == "__main__":
    px = yf.download(TICKERS, start="1989-01-01", auto_adjust=True, progress=False, group_by="ticker")


    def nonoverlap(idx):
        out, last = [], -H
        for i in idx:
            if i - last >= H:
                out.append(i)
                last = i
        return out


    rows = []
    for t in TICKERS:
        d = px[t].dropna()
        if len(d) < 300:
            continue
        o, c = d.Open.values, d.Close.values
        hc = ((d.Open + d.High + d.Low + d.Close) / 4).values
        ho = np.empty(len(d))
        ho[0] = (o[0] + c[0]) / 2
        for i in range(1, len(d)):
            ho[i] = (ho[i - 1] + hc[i - 1]) / 2
        g = hc > ho
        dc = d.Close.diff()
        rsi = 100 - 100 / (1 + dc.clip(lower=0).ewm(alpha=1 / 14).mean() / (-dc.clip(upper=0)).ewm(alpha=1 / 14).mean())
        rmin = rsi.rolling(5).min().values
        dd = (d.Close / d.Close.rolling(252, min_periods=1).max() - 1).values
        chg = d.Close.pct_change().values
        red_before = np.zeros(len(d), int)  # consecutive reds ending the day before
        for i in range(1, len(d)):
            red_before[i] = red_before[i - 1] + 1 if not g[i - 1] else 0
        ok = np.arange(len(d))
        ok = ok[(d.index[ok] >= "1990-01-01") & (ok + H + 1 < len(d))]
        fwd = lambda i: c[i + H] / o[i + 1] - 1  # signal on day i close, buy next open, hold H days
        stress = (dd <= -.15) & (rmin <= 35)
        # HA: day i is the 2nd green; day i-1 the 1st green, preceded by >=3 reds, and an up day >=+2%
        ha = [i for i in ok if g[i] and g[i - 1] and red_before[i - 1] >= 3 and stress[i - 1] and chg[i - 1] >= .02]
        noha = [i for i in ok if stress[i] and chg[i] >= .02]
        for name, idx in [("HA 2nd green setup", nonoverlap(ha)), ("same filter, no HA", nonoverlap(noha)),
                          ("any day in >=15% dd", nonoverlap([i for i in ok if dd[i] <= -.15])), ("any day", nonoverlap(ok))]:
            rows += [(name, t, d.index[i].year, fwd(i)) for i in idx]

    r = pd.DataFrame(rows, columns=["set", "t", "yr", "ret"])
    def summ(x):
        return pd.Series({"n": len(x), "mean%": x.mean() * 100, "median%": x.median() * 100, "win%": (x > 0).mean() * 100,
                          ">=+20%": (x >= .2).mean() * 100, "<=-20%": (x <= -.2).mean() * 100})
    order = ["HA 2nd green setup", "same filter, no HA", "any day in >=15% dd", "any day"]
    print(f"{r.t.nunique()} tickers, {H}d hold, buy next open, non-overlapping per ticker, 1990+")
    for lab, sub in [("all", r), ("1990-2009", r[r.yr < 2010]), ("2010+", r[r.yr >= 2010]), ("ex 2000-02 & 2008-09", r[~r.yr.isin([2000, 2001, 2002, 2008, 2009])])]:
        print(f"\n{lab}")
        print(sub.groupby("set").ret.apply(summ).unstack().loc[order].round(1).to_string())
    # HA minus no-HA, per ticker, so a few volatile names can't carry it
    pt = r.groupby(["t", "set"]).ret.mean().unstack()
    diff = (pt["HA 2nd green setup"] - pt["same filter, no HA"]).dropna()
    print(f"\nper ticker mean(HA) - mean(no HA): median {diff.median()*100:.1f}pp, HA better in {(diff > 0).mean()*100:.0f}% of {len(diff)} tickers")
