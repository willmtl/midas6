"""Sharpe-3 round 22: single-stock option IV signals from _iv_month/*.parquet (sharpe3_ivfetch.py, ThetaData EOD greeks at each month-end).
Monthly quintile long/short, equal weight, 10 bp per side on turnover; weights start 2 trading days after the month-end (EOD greeks land after the close).
Signals: cp_spread (long high call-minus-put IV), skew (long low put skew), iv premium (long low ATM IV minus 21d realized vol). Writes _eq_iv.csv for sharpe3.py.
Round 31: IV_DIR (e.g. _iv_wk, weekly top 200), IV_AGE (max days a signal is held), term (long steep: far minus near ATM IV), p4 blend with k picked on IS."""
import os, glob, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
django.setup()
import numpy as np, pandas as pd
from django.db import connection

px = pd.read_sql("select ticker, date, close from core_candle where date >= '2019-10-01'", connection)
px["date"] = pd.to_datetime(px["date"])
C = px.pivot(index="date", columns="ticker", values="close")
C = C[C["SPY"].notna()]  # trading days only (crypto rows add weekends)
R = C.pct_change(fill_method=None).clip(-.5, .5)
RV = R.rolling(21).std() * 252 ** .5
iv = pd.concat(pd.read_parquet(f) for f in sorted(glob.glob(os.environ.get("IV_DIR", "engine/.cache/backend/iv_month") + "/*.parquet")))
iv["iv premium"] = iv.atm_iv - [RV.at[d, t] for t, d in zip(iv.ticker, iv.date)]
sig = {"cp_spread": iv.cp_spread, "skew": -iv["skew"], "iv premium": -iv["iv premium"]}
if "atm_iv_far" in iv:
    sig["term"] = iv.atm_iv_far - iv.atm_iv

def ls(s):
    w = pd.Series(0., index=s.index)
    s = s.dropna()
    lo, hi = s.quantile(.2), s.quantile(.8)
    w[s[s >= hi].index] = 1 / (s >= hi).sum(); w[s[s <= lo].index] = -1 / (s <= lo).sum()
    return w

out = {}
for k, s in sig.items():
    W = pd.DataFrame({d: ls(g.set_index("ticker")[k]) for d, g in iv.assign(**{k: s}).groupby("date")}).T.fillna(0)
    age = pd.Series(C.index, index=C.index) - pd.Series(W.index, index=W.index).reindex(C.index).ffill().shift(2)
    Wt = W.reindex(C.index).ffill().shift(2).where(age.dt.days <= int(os.environ.get("IV_AGE", 35)), axis=0).dropna(how="all").fillna(0)  # months not fetched yet stay out
    out[k] = (Wt * R.reindex(Wt.index)[Wt.columns].fillna(0)).sum(1) - Wt.diff().abs().sum(1) * .001
out = pd.DataFrame(out)  # covered days only
out.to_csv("_eq_iv.csv")
sr = lambda x: x.mean() / x.std() * 252 ** .5
for k in out:
    x = out[k]["2020-03-03":]
    print(f"{k:12} S all {sr(x):.2f} IS {sr(x[:'2022']):.2f} OOS {sr(x['2023':]):.2f} by year {dict((y, round(sr(v), 2)) for y, v in x.groupby(x.index.year))}")
p4 = pd.read_csv("_p4.csv", index_col=0, parse_dates=True).iloc[:, 0]
I, O = slice("2020-03-03", "2022"), slice("2023", None)
out = out.reindex(p4.index).fillna(0)
for k, x in out.items():
    z = x * .1 / (x[I].std() * 252 ** .5)
    a = max((sr((p4 + b * z)[I]), b) for b in np.arange(0, 2.01, .25))[1]
    b = p4 + a * z
    print(f"{k:12} corr p4 {x.corr(p4):5.2f} no-10-best OOS {sr(x[O].drop(x[O].nlargest(10).index)):5.2f} | p4 + {a} z: IS {sr(b[I]):.2f} OOS {sr(b[O]):.2f} "
          f"no-10-best {sr(b[O].drop(b[O].nlargest(10).index)):.2f} | p4 + .5 z OOS {sr((p4 + .5 * z)[O]):.2f}")
print(f"p4 IS {sr(p4[I]):.2f} OOS {sr(p4[O]):.2f}")
