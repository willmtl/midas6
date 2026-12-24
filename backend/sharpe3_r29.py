"""Sharpe-3 round 29: two streams not tried before, each blended on p4 (_p4.csv, dumped from sharpe3.py) with weight k picked on IS (2020-03-03..2022).
1. Earnings-announcement premium (Frazzini-Lamont, Savor-Wilson): long each of the 419 names in _alt/earnings.parquet for the n trading days ending on
   the reaction day (report day if BeforeMarket, else the next day), short SPY beta 1; 5 bp per side. Daily stream =
   mean over open positions. Caveat: EODHD report_date is the realized date; dates are usually scheduled weeks ahead.
2. Short vol timed by the VIX term structure: hold SVXY on days after VIX / VIX3M closed below a threshold, else cash; charged BIL (financing).
Writes _eq_r29.csv for round 28."""
import numpy as np, pandas as pd, yfinance as yf

p4 = pd.read_csv("_p4.csv", index_col=0, parse_dates=True).iloc[:, 0]
I, O = slice("2020-03-03", "2022"), slice("2023", None)
sr = lambda x: x.mean() / x.std() * 252 ** .5

e = pd.read_parquet("engine/.cache/backend/alt/earnings.parquet")
e = e[e.report_date >= "2020-01-01"]
names = sorted(e.code.str[:-3].unique())
C = yf.download(names + ["SPY", "SVXY", "BIL", "^VIX", "^VIX3M"], start="2019-12-01", progress=False, auto_adjust=True)["Close"]
R = C.pct_change()
days = R.index
out = {}
for n in (1, 3, 5):
    ret, cnt = pd.Series(0., days), pd.Series(0, days)
    for code, rd, ba in zip(e.code.str[:-3], pd.to_datetime(e.report_date), e.before_after_market):
        if code not in R or rd < days[n] or rd > days[-2]:
            continue
        j = days.searchsorted(rd) + (ba != "BeforeMarket")  # reaction day
        if j >= len(days):
            continue
        hold = days[j - n + 1: j + 1]  # n daily returns ending on the reaction day
        r = (R[code] - R["SPY"]).reindex(hold)
        if r.isna().any():
            continue
        r.iloc[0] -= .0005; r.iloc[-1] -= .0005
        ret[hold] += r; cnt[hold] += 1
    out[f"EA premium {n}d"] = (ret / cnt.replace(0, np.nan)).fillna(0)
ratio = (C["^VIX"] / C["^VIX3M"]).shift()
for th in (.85, .9, .95, 1):
    out[f"SVXY VIX/VIX3M<{th}"] = ((ratio < th) * (R["SVXY"] - R["BIL"])).fillna(0)
out = pd.DataFrame(out).reindex(p4.index).fillna(0)
out.to_csv("_eq_r29.csv")

for k, x in out.items():
    z = x * .1 / (x[I].std() * 252 ** .5)
    a = max((sr((p4 + b * z)[I]), b) for b in np.arange(0, 2.01, .25))[1]
    b = p4 + a * z
    print(f"{k:22} S IS {sr(x[I]):5.2f} OOS {sr(x[O]):5.2f} corr p4 {x.corr(p4):5.2f} no-10-best OOS {sr(x[O].drop(x[O].nlargest(10).index)):5.2f} | "
          f"p4 + {a} z: IS {sr(b[I]):.2f} OOS {sr(b[O]):.2f} no-10-best {sr(b[O].drop(b[O].nlargest(10).index)):.2f} | p4 + .5 z OOS {sr((p4 + .5 * z)[O]):.2f} "
          f"| by year {dict((y, round(sr(v), 2)) for y, v in x.groupby(x.index.year))}")
print(f"p4 IS {sr(p4[I]):.2f} OOS {sr(p4[O]):.2f}")
