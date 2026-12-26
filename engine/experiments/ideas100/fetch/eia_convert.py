"""EIA weekly petroleum series (idea 82). The hist_xls downloads return 403 (Akamai) from this host, so the source is the
EIA history page https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s=<SERIES>&f=W (host curl), saved as
engine/.cache/eia/raw/<SERIES>.html: one row per month (class B6 'YYYY-Mon'), then up to 5 (week-ending MM/DD in B5,
value in B3) pairs. Output engine/.cache/eia/<SERIES>.parquet: date (week ending, Friday), value; plus eia_weekly.parquet
(date, series, value). Units: WGFUPUS2 gasoline product supplied kb/d; WGTSTUS1 total gasoline stocks kbbl;
WCRSTUS1 crude stocks incl. SPR kbbl; WPULEUS3 refinery utilisation %."""
import re
import pandas as pd

D = "/app/engine/.cache/eia"
SER = {"WGFUPUS2": "gasoline_product_supplied_kbd", "WGTSTUS1": "gasoline_stocks_kbbl",
       "WCRSTUS1": "crude_stocks_incl_spr_kbbl", "WPULEUS3": "refinery_utilisation_pct"}
cell = re.compile(r"<td class='(B[356])'>([^<]*)")
allv = []
for s, desc in SER.items():
    html = open(f"{D}/raw/{s}.html", encoding="latin-1").read()
    rows, ym, md = [], None, None
    for cls, v in cell.findall(html):
        v = v.replace("&nbsp;", "").replace(",", "").strip()
        if cls == "B6":
            ym = pd.to_datetime(v, format="%Y-%b"); md = None
        elif cls == "B5":
            md = v or None
        elif cls == "B3" and md and v and ym is not None:
            mm, dd = map(int, md.split("/"))
            yr = ym.year + (1 if mm < ym.month else 0)  # safety for a Jan date under a Dec row
            rows.append(dict(date=pd.Timestamp(yr, mm, dd), value=float(v)))
            md = None
    df = pd.DataFrame(rows).drop_duplicates("date").sort_values("date").reset_index(drop=True)
    df.to_parquet(f"{D}/{s}.parquet", index=False)
    gaps = df.date.diff().dt.days.value_counts().to_dict()
    print(s, desc, len(df), df.date.min().date(), df.date.max().date(), "step days:", gaps, "last:", df.value.iloc[-1])
    allv.append(df.assign(series=s, desc=desc))
pd.concat(allv).to_parquet(f"{D}/eia_weekly.parquet", index=False)
