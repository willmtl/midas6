"""Senate LDA raw pages (lda_fetch.sh) -> lobbying/lda_filings.parquet + lobbying/lda_client_quarter.parquet.
Amount = income (outside lobbying firm) or expenses (in-house); quarter end from filing_period."""
import glob, json, os
import pandas as pd
C = "/app/engine/.cache/lobbying"
rows = []
for f in sorted(glob.glob(f"{C}/raw/*.json")):
    band = int(os.path.basename(f).split("_")[0])
    for r in json.load(open(f))["results"]:
        r["band_min"] = band; rows.append(r)
d = pd.DataFrame(rows).drop_duplicates("filing_uuid")
for c in ("income", "expenses"): d[c] = pd.to_numeric(d[c], errors="coerce")
d["amount"] = d[["income", "expenses"]].max(axis=1)
q = {"first_quarter": "03-31", "second_quarter": "06-30", "third_quarter": "09-30", "fourth_quarter": "12-31"}
d["quarter_end"] = pd.to_datetime(d.filing_year.astype(str) + "-" + d.filing_period.map(q))
d["dt_posted"] = pd.to_datetime(d.dt_posted, utc=True, errors="coerce")
d.to_parquet(f"{C}/lda_filings.parquet", index=False)
a = d.groupby(["client_id", "quarter_end"]).agg(client=("client", "first"), amount=("amount", "sum"), n_filings=("filing_uuid", "size"),
    first_posted=("dt_posted", "min"), issues=("issues", lambda x: ",".join(sorted(set(",".join(x.dropna()).split(",")) - {""})))).reset_index()
a.to_parquet(f"{C}/lda_client_quarter.parquet", index=False)
print("filings", len(d), d.quarter_end.min().date(), d.quarter_end.max().date(), "clients", d.client_id.nunique(), "agg rows", len(a))
print(d.groupby(["band_min", d.quarter_end.dt.year]).size().unstack(0).to_string())
print(d.columns.tolist())
