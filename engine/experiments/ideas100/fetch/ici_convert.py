"""ICI fund flows (idea 94). Sources (host curl): current-year files www.ici.org/{flows_data,combined_flows_data,
etf_flows_data}_2026.xls (browser UA needed; only the current year is on the site, older year URLs 404) in
engine/.cache/ici/raw/, plus every distinct Wayback Machine snapshot of those files 2010-2026 in raw/wayback/
(<name>_<snapshot ts>.xls). Each file = ~2-3 years of monthly flows + only the last ~5-9 estimated weekly flows, so
weekly history is the union of snapshots (gappy before 2026).
fund: mf = long-term mutual fund net new cash flow; etf = ETF net issuance; combined = MF + ETF. $ millions.
Output engine/.cache/ici/ici_flows.parquet: date, freq (monthly|weekly), fund, series, value, snapshot (file date);
for each key the value from the latest snapshot is kept (revisions)."""
import glob, os, re
import pandas as pd

D = "/app/engine/.cache/ici"
def canon(txt):
    t = re.sub(r"\s+", " ", txt.lower()).strip()
    if re.search(r"total (long-term|lt|etf)", t) or t == "total": return "total"
    if "domestic" in t: return "equity_domestic"
    if "world" in t or "foreign" in t: return "equity_world"
    if "taxable" in t: return "bond_taxable"
    if "municipal" in t: return "bond_muni"
    if "hybrid" in t: return "hybrid"
    if "commodity" in t: return "commodity"
    if "equity" in t and "total" in t: return "equity_total"
    if "bond" in t and "total" in t: return "bond_total"
    return None

files = [(f, "99999999") for f in glob.glob(f"{D}/raw/*.xls")]
files += [(f, re.search(r"_(\d{8})\d*\.xls$", f).group(1)) for f in glob.glob(f"{D}/raw/wayback/*.xls")]
out, log = [], []
for f, snap in files:
    base = os.path.basename(f)
    fund = "combined" if base.startswith("combined") else "etf" if base.startswith("etf") else "mf"
    if snap == "99999999":
        snap = pd.Timestamp(os.path.getmtime(f), unit="s").strftime("%Y%m%d")
    try:
        df = pd.read_excel(f, sheet_name=0, header=None)
    except Exception as e:
        log.append((base, "unreadable", str(e)[:60])); continue
    c0 = df[0].astype(str).str.strip()
    mrow = c0[c0.str.contains("monthly", case=False)].index.min()
    wrow = c0[c0.str.contains("weekly", case=False) & ~c0.str.contains("estimates|note", case=False)].index.min()
    if pd.isna(mrow) or pd.isna(wrow):
        log.append((base, "no sections", "")); continue
    cols = {}
    for j in range(1, df.shape[1]):
        txt = " ".join(str(v) for v in df.iloc[3:mrow, j] if pd.notna(v))
        k = canon(txt) if txt else None
        if k and k not in cols.values():
            cols[j] = k
    for i in range(mrow + 1, len(df)):
        d = pd.to_datetime(str(df.iat[i, 0]).strip(), errors="coerce", format="mixed")
        if pd.isna(d) or d.year < 1980:
            continue
        freq = "weekly" if i > wrow else "monthly"
        for j, k in cols.items():
            v = pd.to_numeric(df.iat[i, j], errors="coerce")
            if pd.notna(v):
                out.append((d, freq, fund, k, float(v), snap))
    log.append((base, "ok", ",".join(cols.values())))
res = pd.DataFrame(out, columns=["date", "freq", "fund", "series", "value", "snapshot"])
res = res.sort_values("snapshot").drop_duplicates(["date", "freq", "fund", "series"], keep="last")
res = res.sort_values(["fund", "freq", "series", "date"]).reset_index(drop=True)
res.to_parquet(f"{D}/ici_flows.parquet", index=False)
bad = [l for l in log if l[1] != "ok"]; print("files", len(log), "bad", bad)
print("series sets:", sorted({l[2] for l in log if l[1] == "ok"}))
print("rows", len(res))
g = res[res.series == "total"].groupby(["fund", "freq"]).date.agg(["min", "max", "count"]); print(g.to_string())
w = res[(res.series == "total") & (res.freq == "weekly")]
for fund, x in w.groupby("fund"):
    print(fund, "weekly dates per year:", x.date.dt.year.value_counts().sort_index().to_dict())
