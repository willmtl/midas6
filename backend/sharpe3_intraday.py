"""Sharpe-3 round 23: intraday momentum on liquid ETFs from EODHD 1-minute bars (sharpe3_intraday_fetch.py -> _intraday/*.parquet).
Gao-Han-Li-Zhou: the first half hour (prior close -> 10:00) and the day so far (open -> 15:30) predict the last half hour (15:30 -> 16:00).
Each signal trades sign(predictor) x last-half-hour return, flat overnight; 1.5 bp per side (3 bp per day). Per-ETF streams are scaled by their
IS (2020-22) vol and averaged into an equal-risk basket. Writes daily returns to _intraday_sig.csv for the p4 blend in sharpe3.py."""
import glob, pathlib, pandas as pd

def px(f):
    b = pd.read_parquet(f).reset_index()
    b["d"] = b.t.dt.normalize(); hm = b.t.dt.strftime("%H:%M")
    g = b.groupby("d")
    at = lambda m: b[hm == m].set_index("d").close  # close of the bar starting at m = price at m + 1 minute
    return pd.DataFrame({"open": g.open.first(), "close": g.close.last(), "p1000": at("09:59"), "p1530": at("15:29")})

out, gross = {}, {}
for f in sorted(glob.glob("engine/.cache/backend/intraday/*.parquet")):
    p = px(f).dropna()
    last = p.close / p.p1530 - 1
    for k, pred in (("first 30m", p.p1000 / p.close.shift() - 1), ("open to 15:30", p.p1530 / p.open - 1)):
        r = (pred.apply(lambda x: (x > 0) - (x < 0)) * last).dropna()
        n = f"{pathlib.Path(f).stem} {k}"
        gross[n], out[n] = r, r - .0003 * (r != 0)
    on = (p.open / p.close.shift() - 1).dropna()  # always long overnight (buy close, sell open)
    gross[f"{pathlib.Path(f).stem} overnight"], out[f"{pathlib.Path(f).stem} overnight"] = on, on - .0003
out, gross = pd.DataFrame(out), pd.DataFrame(gross)
for k in ("first 30m", "open to 15:30", "overnight"):
    cols = [c for c in out if c.endswith(k)]
    out[f"basket {k}"] = (out[cols] / out[cols][:"2022"].std()).mean(1)
    gross[f"basket {k}"] = (gross[cols] / gross[cols][:"2022"].std()).mean(1)
out.to_csv("_intraday_sig.csv")
sr = lambda x: x.mean() / x.std() * 252 ** .5
for k in out:
    x, g = out[k]["2020-03-03":], gross[k]["2020-03-03":]
    print(f"{k:28} net S all {sr(x):5.2f} IS {sr(x[:'2022']):5.2f} OOS {sr(x['2023':]):5.2f} | gross IS {sr(g[:'2022']):5.2f} OOS {sr(g['2023':]):5.2f} | by year {dict((y, round(sr(v), 2)) for y, v in x.groupby(x.index.year))}")
