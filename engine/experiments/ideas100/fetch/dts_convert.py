"""Treasury Daily Treasury Statement, table II (deposits and withdrawals of operating cash), full history 2005-10 ->.
Input: engine/.cache/treasury/raw/dts_p*.json (Fiscal Data API pages, host curl). Output:
engine/.cache/treasury/dts_deposits_withdrawals.parquet (one row per record_date x account x type x category; amounts in
$ millions). Prints the tax-refund category names over time (idea 69)."""
import glob, json
import pandas as pd

D = "/app/engine/.cache/treasury"
rows = []
for f in sorted(glob.glob(f"{D}/raw/dts_p*.json")):
    rows += json.load(open(f))["data"]
df = pd.DataFrame(rows)
df["record_date"] = pd.to_datetime(df["record_date"])
for c in ["transaction_today_amt", "transaction_mtd_amt", "transaction_fytd_amt"]:
    df[c] = pd.to_numeric(df[c].replace("null", None), errors="coerce")
for c in df.columns:
    if df[c].dtype == object:
        df[c] = df[c].replace("null", None)
df = df.drop_duplicates().sort_values(["record_date", "transaction_type", "src_line_nbr"]).reset_index(drop=True)
df.to_parquet(f"{D}/dts_deposits_withdrawals.parquet", index=False)
print("rows", len(df), df.record_date.min().date(), df.record_date.max().date(), "days", df.record_date.nunique())
print("columns", list(df.columns))
m = df[df.transaction_catg.str.contains("refund", case=False, na=False)
       | df.transaction_catg_desc.str.contains("refund", case=False, na=False)]
g = m.groupby(["transaction_type", "transaction_catg", "transaction_catg_desc"], dropna=False).record_date.agg(["min", "max", "count"])
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 70)
print(g.reset_index().to_string())
