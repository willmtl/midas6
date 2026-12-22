# 2nd-dip signals (backend/bounce_gates.py rows, H=42 run): is the stock's own 30d ATM IV at the signal lower than its peak 5-45 sessions earlier (the 1st dip)?
# Outcome: best intraday high in 21 sessions, +10/20/30% before -20% (cached EOD chains only, 2020+)
import numpy as np, pandas as pd
from engine import data
from exits import exits   # PYTHONPATH=/app:/app/backend
from swing_scanner import atm_iv

TR = ["2nd dip < 30, divergence", "2nd dip < 35 divergence, then RSI > 35 on a 4%+ day", "2nd dip divergence, then RSI > 30 on a 4%+ day"]
r = pd.read_pickle(data.ROOT / "bounce_rows.pkl")
r = r[~r.idx & r.trig.isin(TR) & (r.date >= "2020-03-01")]
B = {}


def iv(tk, f):
    """30d ATM call IV, sessions up to f (~70 days back), from cached EOD chains"""
    g = [pd.read_parquet(q) for y in sorted({f.year - 1, f.year}) for q in sorted((data.ROOT / "chain_eod" / tk).glob(f"{y}*.parquet"))[-1:]]
    if not g:
        return pd.Series(dtype=float)
    g = pd.concat(g).astype({"date": "datetime64[ns]", "expiration": "datetime64[ns]"})
    g = g[(g.date <= f) & (g.date > f - pd.Timedelta(days=70))]
    return pd.Series(dtype=float) if g.empty else atm_iv(g, B[tk].close)


out = []
for e in r.itertuples():
    tk, f = e.t.replace("-", "."), pd.Timestamp(e.date)
    if tk not in B:
        B[tk] = data.bars(tk)
    b, s = B[tk], iv(tk, f)
    if f not in b.index or s.empty or s.index[-1] != f or len(s) < 30:
        continue
    k = (b.adj_close / b.close).values
    i = b.index.get_loc(f)
    if i + 22 > len(b):
        continue
    best, g1, g2, g3 = exits(b.open.values * k, b.high.values * k, b.low.values * k, i, 21, tg=(.1, .2, .3))
    out.append((e.trig, e.band, s.iloc[-1] < s.iloc[-46:-5].max(), s.iloc[-1] / s.iloc[-46:-5].max() - 1, best, g1, g2, g3))
o = pd.DataFrame(out, columns=["trig", "band", "ivlower", "ivchg", "best", "g1", "g2", "g3"])
pd.set_option("display.width", 200)
for t in TR:
    print(f"\n{t}  (stocks, 2020+, n / best median / +10/20/30% hit)")
    print(o[o.trig == t].groupby(["band", "ivlower"]).agg(n=("best", "size"), best=("best", "median"), g1=("g1", "mean"), g2=("g2", "mean"), g3=("g3", "mean")).round(0).to_string())
    print(o[o.trig == t].groupby("ivlower").agg(n=("best", "size"), best=("best", "median"), g1=("g1", "mean"), g2=("g2", "mean"), g3=("g3", "mean")).round(0).to_string())
