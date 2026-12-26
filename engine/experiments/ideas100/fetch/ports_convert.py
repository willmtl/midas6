"""San Pedro Bay port container volumes, monthly TEU (idea 74).
Port of Los Angeles: historical-teu-statistics-YYYY pages are behind a Cloudflare challenge for this host, so the source
is the latest Wayback Machine snapshot of each year page 2015-2026 (raw/pola_YYYY.html; 2026 snapshot 2026-12-17).
Port of Long Beach: polb.com page data comes from its WordPress API (polb.wpengine.com/wp-json/wp/v2/pages, child page
'teus-archive-1995-to-present', monthly 1995 -> latest; raw/polb_teus_archive.html).
Output engine/.cache/ports/port_teu_monthly.parquet: month, port (LA|LB), series, teu. Series names are harmonised:
loaded_imports, empty_imports, total_imports, loaded_exports, empty_exports, total_exports, total
(POLB 'Loaded/Empty Inbound/Outbound' = imports/exports). Numbers are as first published per year page (POLA
figures can be revised later; POLB latest month is preliminary)."""
import io, re
import pandas as pd

D = "/app/engine/.cache/ports"
MAP = {"Loaded Imports": "loaded_imports", "Empty Imports": "empty_imports", "Total Imports": "total_imports",
       "Loaded Exports": "loaded_exports", "Empty Exports": "empty_exports", "Total Exports": "total_exports",
       "Total TEUs": "total"}
def num(v):  # page typos like "889.,748.15": drop commas, keep only the last dot
    s = str(v).replace(",", "").strip()
    if s.count(".") > 1:
        a, b = s.rsplit(".", 1); s = a.replace(".", "") + "." + b
    return float(s)

rows = []
for y in range(2015, 2027):
    html = open(f"{D}/raw/pola_{y}.html", encoding="utf-8", errors="ignore").read()
    t = [x for x in pd.read_html(io.StringIO(html)) if x.shape[1] >= 8 and (x.iloc[0] == "Loaded Imports").any()][0]
    hdr = list(t.iloc[0])
    for _, r in t.iloc[1:].iterrows():
        m = str(r[0]).strip()
        try:
            mo = pd.to_datetime(m, format="%B").month
        except ValueError:
            continue
        for j, h in enumerate(hdr):
            if h in MAP and pd.notna(r[j]):
                rows.append(dict(month=pd.Timestamp(y, mo, 1), port="LA", series=MAP[h], teu=num(r[j]), page=y))
la = pd.DataFrame(rows)

h = open(f"{D}/raw/polb_teus_archive.html", encoding="utf-8").read()
hdr = [y for y in (re.sub(r"\s+", " ", x).strip() for x in re.findall(r"<th[^>]*>([^<]*)", h)) if y]
trs = [re.findall(r"<td[^>]*>([^<]*)", tr) for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", h, flags=re.S)]
lb = pd.DataFrame([[c.strip() for c in tr] for tr in trs if len(tr) == len(hdr)], columns=hdr)
LBM = {"Loaded Inbound": "loaded_imports", "Empty Inbound": "empty_imports", "Loaded Outbound": "loaded_exports",
       "Empty Outbound": "empty_exports", "Total": "total"}
lb["month"] = pd.to_datetime(lb["Actual Date"], format="%m/%d/%Y", errors="coerce")
lb = lb.dropna(subset=["month"])
lbt = lb.melt("month", [c for c in LBM], var_name="series", value_name="teu")
lbt["series"] = lbt.series.map(LBM); lbt["port"] = "LB"
lbt["teu"] = pd.to_numeric(lbt.teu.astype(str).str.replace(",", ""), errors="coerce")
w = lbt.pivot_table(index="month", columns="series", values="teu")
extra = pd.concat([(w.loaded_imports + w.empty_imports).rename("total_imports"),
                   (w.loaded_exports + w.empty_exports).rename("total_exports")], axis=1).reset_index().melt("month", var_name="series", value_name="teu")
lbt = pd.concat([lbt, extra.assign(port="LB")]).dropna(subset=["teu"])

res = pd.concat([la.drop(columns="page"), lbt[["month", "port", "series", "teu"]]], ignore_index=True)
res = res.drop_duplicates(["month", "port", "series"], keep="last").sort_values(["port", "series", "month"]).reset_index(drop=True)
res.to_parquet(f"{D}/port_teu_monthly.parquet", index=False)
print("rows", len(res))
print(res.groupby(["port", "series"]).month.agg(["min", "max", "count"]).to_string())
p = res[res.series == "loaded_imports"].pivot(index="month", columns="port", values="teu")
print(p.loc["2019-11":"2020-03"].to_string()); print(p.tail(4).to_string())
mon = pd.date_range("2015-01-01", p.index.max(), freq="MS"); print("LA missing months:", [d.strftime("%Y-%m") for d in mon if d not in p.LA.dropna().index])
