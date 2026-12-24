"""Buying large caps in a drawdown, split by what caused the drop: market, sector or the company itself.
Episode: first close >= X% below the 252d high close (next one only after a new 252d high), 1999+.
Cause at the episode start, using only past data: over the high -> start window, market part = beta_SPY x SPY move,
sector part = beta_sector x sector ETF move (both betas from the prior 252 days of daily returns).
market: market part >= half the drop; else sector: sector part >= half; else company.
Entry rules exit at the same close (start + EXIT) so only the entry price differs; missed signals stay cash.
Run: deck-stack exec backend -- python dd_cause_study.py
"""
import numpy as np
import pandas as pd
import yfinance as yf

SECTOR = {
    "XLK": "AAPL MSFT NVDA GOOGL META V MA CSCO ORCL INTC IBM ADBE CRM AMD QCOM TXN AVGO",
    "XLY": "AMZN TSLA HD MCD NKE SBUX LOW TGT F GM NFLX DIS CMCSA",
    "XLF": "BRK-B JPM GS MS BAC C WFC AXP",
    "XLV": "UNH JNJ MRK ABBV PFE LLY BMY AMGN GILD TMO ABT MDT CVS",
    "XLE": "XOM CVX", "XLP": "PG KO PEP COST WMT", "XLI": "BA CAT GE MMM HON LMT RTX UPS", "IYZ": "T VZ",
}
SEC_OF = {t: e for e, ts in SECTOR.items() for t in ts.split()}
EXIT, WIN = 126, 63
px = yf.download(list(SEC_OF) + list(SECTOR) + ["SPY"], start="1997-01-01", auto_adjust=True, progress=False, group_by="ticker")
spy = px["SPY"].Close

rows, fwd, closes = [], [], {}
for t, e in SEC_OF.items():
    d = px[t].dropna()
    sec = px[e].Close.reindex(d.index)
    m = spy.reindex(d.index)
    if len(d) < 600:
        continue
    o, c = d.Open.values, d.Close.values
    closes[t] = (d.index, o, c)
    hi = d.Close.rolling(252, min_periods=1).max()
    dd = (d.Close / hi - 1).values
    hidx = d.Close.rolling(252, min_periods=1).apply(np.argmax, raw=True).values  # offset of the high in the window
    r, rm, rs = d.Close.pct_change(), m.pct_change(), sec.pct_change()
    bm = (r.rolling(252).cov(rm) / rm.rolling(252).var()).values
    bs = (r.rolling(252).cov(rs) / rs.rolling(252).var()).values
    bm20 = (r.rolling(20).cov(rm) / rm.rolling(20).var()).values
    rel20 = (d.Close.pct_change(20) - sec.pct_change(20)).values  # 20d return vs sector ETF
    chg = r.values
    ma20 = d.Close.rolling(20).mean().values
    hc = (o + d.High.values + d.Low.values + c) / 4
    ho = np.empty(len(d)); ho[0] = (o[0] + c[0]) / 2
    for i in range(1, len(d)):
        ho[i] = (ho[i - 1] + hc[i - 1]) / 2
    g = hc > ho
    wk = d.resample("W-FRI").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
    whc = (wk.Open + wk.High + wk.Low + wk.Close) / 4
    who = whc.copy(); who.iloc[0] = (wk.Open.iloc[0] + wk.Close.iloc[0]) / 2
    for j in range(1, len(wk)):
        who.iloc[j] = (who.iloc[j - 1] + whc.iloc[j - 1]) / 2
    wg = (whc > who).values
    wflip = np.zeros(len(d), bool)  # first weekly HA green after a red, flagged on the week's last trading day
    wflip[d.index.get_indexer(pd.Series(d.index, d.index).resample("W-FRI").last().dropna().values)] = wg & ~np.r_[True, wg[:-1]]
    mv, sv = m.values, sec.values
    for X in (.15, .25):
        armed = True
        for s in range(260, len(d) - 2):
            if dd[s] == 0:
                armed = True
            if not (armed and dd[s] <= -X):
                continue
            armed = False   # disarm on every crossing, also the skipped pre-1999 / no-benchmark ones
            if d.index[s] < pd.Timestamp("1999-01-01") or np.isnan(bs[s]):
                continue
            h = s - min(s, 251) + int(hidx[s])  # index of the 252d high
            drop = c[s] / c[h] - 1
            mkt, sct = bm[s] * (mv[s] / mv[h] - 1), bs[s] * (sv[s] / sv[h] - 1)
            cause = "market" if mkt / drop >= .5 else "sector" if sct / drop >= .5 else "company"
            yr = d.index[s].year
            # fixed holds from the next open, with alpha vs beta x SPY over the same days
            for H in (63, 126, 252):
                if s + H < len(d):
                    ret = c[s + H] / o[s + 1] - 1
                    fwd.append((X, cause, t, yr, H, ret, ret - bm[s] * (mv[s + H] / mv[s + 1] - 1)))   # same days as the stock leg (entry at s+1)
            if s + EXIT >= len(d):
                continue
            ex, w = c[s + EXIT], range(s, s + WIN)
            first = lambda cond: next((i for i in w if cond(i)), None)
            deeper = first(lambda i: dd[i] <= -X - .10)
            rules = {
                "buy now": s,
                "then up day >=2%": first(lambda i: chg[i] >= .02),
                "then 2nd HA green": first(lambda i: i >= s + 2 and g[i] and g[i - 1] and not g[i - 2]),
                "then weekly HA green": first(lambda i: wflip[i]),
                "then close > 20d MA": first(lambda i: c[i] > ma20[i]),
                "deeper -10pp, else day 63": s + WIN if deeper is None else deeper,
                "then beats sector 20d": first(lambda i: rel20[i] > 0),
                "then beats sector 20d by 5pp": first(lambda i: rel20[i] > .05),
                "then 20d beta dips < .7x then >= 1y beta": first(lambda i: bm20[i] >= bm[s] and bm20[s:i + 1].min() < .7 * bm[s]),
            }
            for name, i in rules.items():
                rows.append((X, cause, t, yr, name, None if i is None else ex / o[i + 1] - 1, s, None if i is None else i - s))
            parts = [s, deeper, first(lambda i: dd[i] <= -X - .20)]  # unfilled thirds stay cash
            rows.append((X, cause, t, yr, "thirds -X/-10/-20", sum(ex / o[i + 1] - 1 for i in parts if i is not None) / 3, s, None))

f = pd.DataFrame(fwd, columns=["X", "cause", "t", "yr", "H", "ret", "alpha"])
r = pd.DataFrame(rows, columns=["X", "cause", "t", "yr", "rule", "ret", "s", "lag"])
CAUSES = ["market", "sector", "company"]
print(f"{f.t.nunique()} stocks, 1999+, episodes per X/cause:\n{f[f.H == 63].groupby(['X', 'cause']).size().unstack()[CAUSES].to_string()}")


def summ(x):
    return pd.Series({"n": len(x), "mean%": x.mean() * 100, "med%": x.median() * 100, "win%": (x > 0).mean() * 100,
                      "p10%": x.quantile(.1) * 100})


for X in (.15, .25):
    q = f[f.X == X]
    print(f"\n=== buy at -{X:.0%}: hold from next open, by cause ===")
    t = q.groupby(["H", "cause"]).ret.apply(summ).unstack()
    t["alpha%"] = q.groupby(["H", "cause"]).alpha.mean() * 100
    t["alpha win%"] = q.groupby(["H", "cause"]).alpha.apply(lambda a: (a > 0).mean() * 100)
    print(t.reindex(CAUSES, level=1).round(1).to_string())
    print(f"\nby era, 126d: median% (n)")
    q = q[q.H == 126].assign(era=lambda z: pd.cut(z.yr, [1998, 2009, 2019, 2100], labels=["1999-2009", "2010-19", "2020+"]))
    print(q.groupby(["era", "cause"], observed=True).ret.agg(lambda a: f"{a.median()*100:5.1f} ({len(a)})").unstack()[CAUSES].to_string())

    z = r[r.X == X]
    print(f"\n-{X:.0%}: entry rules, same exit (start + {EXIT}d), mean% / med% / win% (missed = cash)")
    out = z.groupby(["rule", "cause"]).ret.apply(lambda a: f"{a.fillna(0).mean()*100:5.1f} /{a.fillna(0).median()*100:5.1f} /{(a.fillna(0) > 0).mean()*100:3.0f}").unstack()
    print(out.loc[list(dict.fromkeys(z.rule)), CAUSES].to_string())

    # relative-strength / beta-recovery signals: on the episodes where they fired, vs buying at the start
    w = z.pivot_table(index=["cause", "t", "s"], columns="rule", values="ret", aggfunc="first")
    lag = z.pivot_table(index=["cause", "t", "s"], columns="rule", values="lag", aggfunc="first")
    print(f"\n-{X:.0%}: signal vs buy now on the same episodes (fired only); 'not fired' = buy-now result where it never fired")
    print(f"{'cause':<9}{'signal':<42}{'fired%':>7}{'med lag d':>10}{'sig mean%':>10}{'now mean%':>10}{'sig win%':>9}{'now win%':>9}{'sig p10%':>9}{'now p10%':>9}{'not fired now%':>15}{'n not':>6}")
    for cause in CAUSES:
        for sig in ["then weekly HA green", "then beats sector 20d", "then beats sector 20d by 5pp", "then 20d beta dips < .7x then >= 1y beta"]:
            q = w.loc[cause]
            hit = q[sig].notna()
            a, b = q[sig][hit], q["buy now"][hit]
            print(f"{cause:<9}{sig:<42}{hit.mean()*100:>7.0f}{lag.loc[cause][sig][hit].median():>10.0f}{a.mean()*100:>10.1f}{b.mean()*100:>10.1f}"
                  f"{(a > 0).mean()*100:>9.0f}{(b > 0).mean()*100:>9.0f}{a.quantile(.1)*100:>9.1f}{b.quantile(.1)*100:>9.1f}"
                  f"{q['buy now'][~hit].mean()*100:>15.1f}{(~hit).sum():>6}")

# risk-adjusted: each rule as a portfolio, equal weight across its open positions, cash at 0% when flat, daily Sharpe
# per-trade drawdown = worst close vs the entry price while held; "ex covid" drops trades held during 2020-02-19..2020-03-23
cal = spy.index
gp = {t: cal.get_indexer(ix) for t, (ix, o, c) in closes.items()}
for X in (.15, .25):
    for lab in ("all", "ex covid"):
        z = r[(r.X == X) & r.lag.notna()]
        if lab == "ex covid":
            z = z[[not (closes[t][0][s] <= pd.Timestamp("2020-03-23") and closes[t][0][s + EXIT] >= pd.Timestamp("2020-02-19"))
                   for t, s in zip(z.t, z.s)]]
        print(f"\n-{X:.0%}, {lab}: each rule as an equal-weight portfolio of its open positions (cash 0% when flat), 1999+")
        print(f"{'cause':<9}{'rule':<42}{'Sharpe':>7}{'ann ret%':>9}{'ann vol%':>9}{'maxDD%':>8}{'trade DD mean%':>15}{'trade DD p10%':>14}")
        for cause in CAUSES:
            for rule in dict.fromkeys(z.rule):
                q = z[(z.cause == cause) & (z.rule == rule)]
                S, N, tdd = np.zeros(len(cal)), np.zeros(len(cal)), []
                for t, s, lag in zip(q.t, q.s, q.lag):
                    ix, o, c = closes[t]
                    i, e = int(s + lag) + 1, int(s) + EXIT  # buy at the open after the signal day, sell at the exit close
                    S[gp[t][i:e + 1]] += np.r_[c[i] / o[i] - 1, c[i + 1:e + 1] / c[i:e] - 1]
                    N[gp[t][i:e + 1]] += 1
                    tdd.append(min(c[i:e + 1].min() / o[i] - 1, 0))
                p = pd.Series(np.where(N > 0, S / np.maximum(N, 1), 0), cal).loc["1999":]
                eq = (1 + p).cumprod()
                print(f"{cause:<9}{rule:<42}{p.mean() / p.std() * 252 ** .5:>7.2f}{(eq.iloc[-1] ** (252 / len(p)) - 1) * 100:>9.1f}"
                      f"{p.std() * 252 ** .5 * 100:>9.1f}{(eq / eq.cummax().clip(lower=1) - 1).min() * 100:>8.1f}{np.mean(tdd) * 100:>15.1f}"
                      f"{np.quantile(tdd, .1) * 100:>14.1f}")
