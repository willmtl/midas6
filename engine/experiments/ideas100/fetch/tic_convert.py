"""TIC monthly foreign transactions in long-term US Treasuries (idea 100). Inputs (host curl, ticdata.treasury.gov/Publish):
raw/tic_s1_99996.txt (old S form, all countries, gross purchases/sales by type, 1977-01..2023-01, discontinued) and
raw/slt_table1.txt / slt_table3.txt / slt_table4.txt (SLT tables, 2020-01 ->: holdings, net foreign purchases, gross
flows; all countries 99996, foreign official 99990, non-official 99991). $ millions.
Output engine/.cache/treasury/tic_monthly.parquet: month, source, country_code, country, series, value (tidy).
Key series: s1 'treas_net' = foreign gross purchases - gross sales of US Treasury bonds & notes;
slt 'for_lt_treas_net' = net foreign acquisition of LT Treasuries (positive = foreigners bought)."""
import re
import pandas as pd

D = "/app/engine/.cache/treasury"
S1_COLS = ["treas_pur", "agcy_pur", "corp_pur", "eqty_pur", "fbond_pur", "fstock_pur",
           "treas_sale", "agcy_sale", "corp_sale", "eqty_sale", "fbond_sale", "fstock_sale"]
out = []
rows = []
for line in open(f"{D}/raw/tic_s1_99996.txt"):
    m = re.match(r"^(\d{5})\s+(\d{4}-\d{2})\s+(.*)$", line.strip())
    if not m:
        continue
    vals = [float(v.replace(",", "")) if v not in ("n.a.", "*") else None for v in m.group(3).split()]
    if len(vals) != 12:
        continue
    rows.append(dict(month=m.group(2), **dict(zip(S1_COLS, vals))))
s1 = pd.DataFrame(rows)
s1["treas_net"] = s1.treas_pur - s1.treas_sale
s1["agcy_net"] = s1.agcy_pur - s1.agcy_sale
s1["corp_net"] = s1.corp_pur - s1.corp_sale
s1["eqty_net"] = s1.eqty_pur - s1.eqty_sale
s1 = s1.melt("month", var_name="series", value_name="value")
s1["source"], s1["country_code"], s1["country"] = "s1", "99996", "Grand Total"
out.append(s1)

for t in ["slt_table1", "slt_table3", "slt_table4"]:
    lines = [l.rstrip("\r\n ") for l in open(f"{D}/raw/{t}.txt", encoding="latin-1").read().splitlines()]
    hi = next(i for i, l in enumerate(lines) if l.startswith("country\tcountry_code\tdate"))
    hdr = lines[hi].split("\t")
    recs = [l.split("\t") for l in lines[hi + 1:] if re.match(r"^[^\t]*\t\d+\t\d{4}-\d{2}", l)]
    df = pd.DataFrame([r[:len(hdr)] for r in recs], columns=hdr)
    df = df[df.country_code.isin(["99996", "99990", "99991"])]
    df = df.rename(columns={"date": "month"}).melt(["country", "country_code", "month"], var_name="series")
    df["value"] = pd.to_numeric(df["value"].str.replace(",", ""), errors="coerce")
    df["source"] = t
    out.append(df)

res = pd.concat(out, ignore_index=True)
res["month"] = pd.to_datetime(res["month"] + "-01")
res = res.dropna(subset=["value"])
res = res.drop_duplicates(["month", "source", "country_code", "series"])
res = res[["month", "source", "country_code", "country", "series", "value"]].sort_values(["source", "series", "country_code", "month"])
res.to_parquet(f"{D}/tic_monthly.parquet", index=False)
print("rows", len(res))
print(res.groupby(["source", "country_code"]).month.agg(["min", "max", "count"]).to_string())
a = res[(res.series == "treas_net")].set_index("month").value
b = res[(res.series == "for_lt_treas_net") & (res.source == "slt_table1") & (res.country_code == "99996")].set_index("month").value
j = pd.concat([a.rename("s1"), b.rename("slt")], axis=1).dropna()
print("overlap s1 vs slt months", len(j), "corr", round(j.corr().iloc[0, 1], 3)); print(j.tail(4).to_string())
