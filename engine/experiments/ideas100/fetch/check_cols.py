"""Check-only (ideas 97 and 77): consensus/estimate coverage for CPI in econ/us_events_2020_2026.parquet, and whether
cached QQQ option chains (chain_eod, chain_eod_m, chain_1550, open_interest, chain1m/chain5m) carry a volume column."""
import glob, os
import pandas as pd
pd.set_option("display.width", 220); pd.set_option("display.max_columns", 30)
C = "/app/engine/.cache"
e = pd.read_parquet(f"{C}/econ/us_events_2020_2026.parquet")
print("econ columns:", list(e.columns), "rows", len(e))
print(e.head(2).to_string()[:800])
txt = e["type"].astype(str) + " " + e["category"].astype(str)
cpi = e[txt.str.contains(r"\bCPI\b|Consumer Price", case=False, regex=True)]
print("CPI rows", len(cpi))
if len(cpi):
    namecol = next((c for c in e.columns if c.lower() in ("type", "event", "name", "title", "indicator")), None)
    if namecol: print(cpi[namecol].value_counts().head(15).to_string())
    for c in e.columns:
        if any(k in c.lower() for k in ("cons", "estim", "fore", "expect", "actual", "prev", "comparison", "change")):
            print(f"  {c}: filled {cpi[c].notna().sum()}/{len(cpi)}")
    dcol = next((c for c in e.columns if "date" in c.lower()), None)
    if dcol: print("  CPI date range", cpi[dcol].min(), cpi[dcol].max())
    print(cpi.tail(4).to_string()[:1500])
for pat in ["chain_eod/QQQ/*.parquet", "chain_eod_m/QQQ/*.parquet", "chain_1550/QQQ/*.parquet", "chain_1550/QQQ/days/*.parquet",
            "open_interest/QQQ/*.parquet", "chain1m/QQQ*", "chain5m/QQQ*", "chain_evt/QQQ*"]:
    fs = sorted(glob.glob(f"{C}/{pat}"))
    fs = [f for f in fs if os.path.isfile(f)] or sorted(glob.glob(f"{C}/{pat}/**/*.parquet", recursive=True))
    if not fs:
        print(pat, "-> none"); continue
    f = fs[-1]
    df = pd.read_parquet(f)
    vol = [c for c in df.columns if "vol" in c.lower() and "implied" not in c.lower()]
    print(f"{pat}: {len(fs)} files, last {os.path.relpath(f, C)} cols={list(df.columns)} volume-like={vol}")

# inflation releases under any name: per type, date range and estimate fill
inf = e[e["type"].astype(str).str.contains(r"inflation|CPI|consumer price", case=False, regex=True)]
s = inf.groupby("type").agg(n=("date", "size"), first=("date", "min"), last=("date", "max"), est=("estimate", lambda x: x.notna().sum()))
print("INFLATION TYPES\n" + s.sort_values("n", ascending=False).to_string())
print("estimate filled by year (all event types):", e.assign(y=pd.to_datetime(e.date).dt.year).groupby("y").estimate.apply(lambda x: f"{x.notna().sum()}/{len(x)}").to_dict())
# QQQ chain_eod volume: filled share per file
for f in sorted(glob.glob(f"{C}/chain_eod/QQQ/*.parquet")):
    d = pd.read_parquet(f, columns=["date", "volume"])
    print("VOL", os.path.basename(f), len(d), "nonnull", round(d.volume.notna().mean(), 3), ">0", round((d.volume > 0).mean(), 3), d.date.min(), d.date.max())
