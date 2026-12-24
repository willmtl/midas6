"""Sharpe-3 round 30: option-flow signals from sharpe3_flow_fetch.py (_flow/, daily per-stock option volume and quote-rule signed volume).
On each fetched day d (pass 1 = every 5th trading day) rank the top-50 names (top 100 on the first days), enter at the close of d+1 (EOD option data arrives after the close),
hold 5 trading days. Long-short quintiles, equal weight, 10 bp per side on every rebalance (full turnover assumed).
1. O/S (Johnson-So 2012): option volume / stock volume; long the lowest quintile, short the highest.
2. Signed flow: (signed call volume - signed put volume) / total option volume; long the highest quintile, short the lowest.
3. Pre-earnings flow: for names reporting within the next 1-5 trading days, trade sign(signed flow) in the stock from d+1 through the reaction day,
   short SPY beta 1, 10 bp per side; daily stream = mean over open positions.
Each stream is blended on p4 (_p4.csv) with weight k picked on IS (2020-03-03..2022); writes _eq_flow.csv."""
import glob, os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
django.setup()
import numpy as np, pandas as pd
from django.db import connection

F = pd.concat([pd.read_parquet(f).assign(date=pd.Timestamp(os.path.basename(f)[:8])) for f in sorted(glob.glob("engine/.cache/backend/flow/*.parquet")) if os.path.getsize(f) > 4])
px = pd.read_sql("select ticker, date, close, volume from core_candle where date >= '2019-10-01'", connection)
px["date"] = pd.to_datetime(px["date"])
C = px.pivot(index="date", columns="ticker", values="close")
C = C[C["SPY"].notna()]
V = px.pivot(index="date", columns="ticker", values="volume").reindex(C.index)
R = C.pct_change()
days = C.index
F["vol"] = F.call_vol.fillna(0) + F.put_vol.fillna(0)
F["os"] = F.vol * 100 / F.apply(lambda r: V.at[r.date, r.ticker] if r.ticker in V else np.nan, axis=1)
F["flow"] = (F.call_svol.fillna(0) - F.put_svol.fillna(0)) / F.vol.replace(0, np.nan)
print(f"{F.date.nunique()} fetched days {F.date.min().date()}..{F.date.max().date()}, {F.ticker.nunique()} names")

def ls(col, high_long):
    out = pd.Series(0., days)
    for d, g in F.dropna(subset=[col]).groupby("date"):
        i = days.searchsorted(d)
        hold = days[i + 2: i + 7]  # enter at close d+1, earn the next 5 daily returns
        if len(g) < 30 or len(hold) == 0:
            continue
        q = g[col].rank(pct=True)
        lo, hi = g.ticker[q <= .2], g.ticker[q > .8]
        lg, sh = (hi, lo) if high_long else (lo, hi)
        r = R.reindex(hold)[lg.tolist()].mean(1) - R.reindex(hold)[sh.tolist()].mean(1)
        r.iloc[0] -= .002  # 10 bp per side, both legs
        out[hold] = r.values
    return out

out = {"O/S low minus high": ls("os", False), "signed flow high minus low": ls("flow", True), "signed flow low minus high": ls("flow", False)}  # contrarian: added after high-low came out negative in 6 of 7 years
e = pd.read_parquet("engine/.cache/backend/alt/earnings.parquet")
e["tk"], e["rd"] = e.code.str[:-3], pd.to_datetime(e.report_date)
ret, cnt = pd.Series(0., days), pd.Series(0, days)
for tk, rd, ba in zip(e.tk, e.rd, e.before_after_market):
    if tk not in R or rd < days[10] or rd > days[-2]:
        continue
    j = days.searchsorted(rd) + (ba != "BeforeMarket")  # reaction day
    g = F[(F.ticker == tk) & F.date.between(days[max(j - 6, 0)], days[j - 2])].dropna(subset=["flow"])  # flow day at least 1 day before entry
    if g.empty or j >= len(days) or g.flow.iloc[-1] == 0:
        continue
    i = days.searchsorted(g.date.iloc[-1])
    hold = days[i + 2: j + 1]
    r = np.sign(g.flow.iloc[-1]) * (R[tk] - R["SPY"]).reindex(hold)
    if len(hold) == 0 or r.isna().any():
        continue
    r.iloc[0] -= .001; r.iloc[-1] -= .001
    ret[hold] += r.values; cnt[hold] += 1
out["pre-earnings flow sign"] = (ret / cnt.replace(0, np.nan)).fillna(0)

p4 = pd.read_csv("_p4.csv", index_col=0, parse_dates=True).iloc[:, 0]
I, O = slice("2020-03-03", "2022"), slice("2023", None)
sr = lambda x: x.mean() / x.std() * 252 ** .5
out = pd.DataFrame(out).reindex(p4.index).fillna(0)
out.to_csv("_eq_flow.csv")
for k, x in out.items():
    z = x * .1 / (x[I].std() * 252 ** .5)
    a = max((sr((p4 + b * z)[I]), b) for b in np.arange(0, 2.01, .25))[1]
    b = p4 + a * z
    print(f"{k:28} days {(x != 0).sum()} S IS {sr(x[I]):5.2f} OOS {sr(x[O]):5.2f} corr p4 {x.corr(p4):5.2f} no-10-best OOS {sr(x[O].drop(x[O].nlargest(10).index)):5.2f} | "
          f"p4 + {a} z: IS {sr(b[I]):.2f} OOS {sr(b[O]):.2f} no-10-best {sr(b[O].drop(b[O].nlargest(10).index)):.2f} | p4 + .5 z OOS {sr((p4 + .5 * z)[O]):.2f} "
          f"| by year {dict((y, round(float(sr(v)), 2)) for y, v in x.groupby(x.index.year))}")
print(f"p4 IS {sr(p4[I]):.2f} OOS {sr(p4[O]):.2f}")
