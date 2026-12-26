"""Dow Jones Industrial Average membership history (idea 65) from Wikipedia wikitext (MediaWiki API, host curl):
raw/hist.wiki ("Historical components of the DJIA": one section per change date with the full 30-name table, added
names marked with an up arrow, dropped names listed under 'Dropped from Average'; older sections are plain text, newer
ones wiki links) and raw/current.wiki ("List of DJIA companies": ticker, date added). Outputs in engine/.cache/dow/:
  dow_components.parquet  date, added, removed, ticker_added, ticker_removed (one row per added/removed pair)
  dow_membership.parquet  date, member, ticker: full member set effective from each change date; membership on day d =
                          rows of the last change date <= d
  dow_current.parquet     company, exchange, ticker, sector, date_added
Tickers for members since 1999 come from the regex name map TICK below (ticker at the time); older names -> None."""
import re
import pandas as pd

D = "/app/engine/.cache/dow"
TICK = [  # (regex on cleaned name, ticker); first match wins
    (r"^SBC", "SBC"), (r"Boeing", "BA"), (r"AlliedSignal", "ALD"),
    (r"^3M|Minnesota Mining", "MMM"), (r"^Alcoa", "AA"), (r"Altria|Philip Morris", "MO"), (r"American Express", "AXP"),
    (r"American International Group", "AIG"), (r"^AT&T Corp", "T"), (r"^SBC|^AT&T", "T"), (r"^Boeing", "BA"),
    (r"Bank of America", "BAC"), (r"Caterpillar", "CAT"), (r"Chevron", "CVX"), (r"Cisco", "CSCO"), (r"Citigroup", "C"),
    (r"Coca-Cola", "KO"), (r"^Dow Inc|^Dow Chemical", "DOW"), (r"DowDuPont", "DWDP"), (r"DuPont|du Pont", "DD"),
    (r"Eastman Kodak|^Kodak", "EK"), (r"Exxon", "XOM"), (r"General Electric", "GE"),
    (r"General Motors|Motors Liquidation", "GM"), (r"Goldman Sachs", "GS"), (r"Goodyear", "GT"),
    (r"Hewlett", "HPQ"), (r"Home Depot", "HD"), (r"Honeywell", "HON"), (r"^Intel", "INTC"),
    (r"International Business Machines|^IBM", "IBM"), (r"International Paper", "IP"), (r"Johnson & Johnson", "JNJ"),
    (r"J\.? ?P\.? ?Morgan|JPMorgan", "JPM"), (r"Kraft", "KFT"), (r"McDonald", "MCD"), (r"Merck", "MRK"),
    (r"Microsoft", "MSFT"), (r"Nike", "NKE"), (r"Pfizer", "PFE"), (r"Procter", "PG"), (r"Sears", "S"),
    (r"Travelers", "TRV"), (r"Union Carbide", "UK"), (r"United Technologies", "UTX"), (r"Raytheon", "RTX"),
    (r"UnitedHealth", "UNH"), (r"Verizon", "VZ"), (r"^Visa", "V"), (r"Wal-?[Mm]art", "WMT"), (r"Walt Disney|^Disney", "DIS"),
    (r"Walgreens", "WBA"), (r"Apple", "AAPL"), (r"Amgen", "AMGN"), (r"Salesforce", "CRM"), (r"Amazon", "AMZN"),
    (r"Nvidia", "NVDA"), (r"Sherwin", "SHW"), (r"Alphabet", "GOOGL"),
]
def tick(n):
    return next((t for p, t in TICK if n and re.search(p, n)), None)

LINK = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]*))?\]\]")
def clean(cell):
    s = re.sub(r"<br\s*/?>.*", "", cell, flags=re.S)            # drop "(formerly ...)" second line
    s = re.sub(r"\{\{[^}]*\}\}|<ref.*?(</ref>|/>)|<[^>]+>", "", s, flags=re.S)
    s = LINK.sub(lambda m: (m.group(2) or m.group(1)).split("#")[0], s)
    s = re.sub(r"[†↑↓*']|\(.*?\)", "", s)
    return re.sub(r"\s+", " ", s).strip(" |")

txt = open(f"{D}/raw/hist.wiki", encoding="utf-8").read()
secs = re.split(r"^==\s*([A-Z][a-z]+ \d{1,2}, \d{4})\s*==\s*$", txt, flags=re.M)
mem, chg = [], []
for i in range(1, len(secs), 2):
    date = pd.to_datetime(secs[i])
    body = secs[i + 1]
    if "{|" not in body:
        continue
    body = body[body.index("{|"):]; body = body[:body.index("\n|}") if "\n|}" in body else len(body)]
    cur, dropped, in_drop = [], [], False
    for cell in re.split(r"\n\||\|\|", body):
        if cell.startswith("-") or cell.startswith("{") or cell.startswith("}"):
            continue
        if "Dropped from" in cell or "Removed from" in cell:
            in_drop = True; continue
        if "colspan" in cell or "Added to" in cell:
            continue
        name = clean(cell)
        if not name:
            continue
        (dropped.append(name) if in_drop else cur.append((name, "↑" in cell)))
    for n, _ in cur:
        mem.append(dict(date=date, member=n))
    added = [n for n, up in cur if up]
    for k in range(max(len(added), len(dropped))):
        chg.append(dict(date=date, added=added[k] if k < len(added) else None,
                        removed=dropped[k] if k < len(dropped) else None))
mem = pd.DataFrame(mem); chg = pd.DataFrame(chg)
mem["ticker"] = [tick(n) if d >= pd.Timestamp("1999-01-01") else None for n, d in zip(mem.member, mem.date)]
chg["ticker_added"] = [tick(n) if d >= pd.Timestamp("1999-01-01") else None for n, d in zip(chg.added, chg.date)]
chg["ticker_removed"] = [tick(n) if d >= pd.Timestamp("1999-01-01") else None for n, d in zip(chg.removed, chg.date)]
chg = chg.sort_values("date").reset_index(drop=True); mem = mem.sort_values(["date", "member"]).reset_index(drop=True)

c = open(f"{D}/raw/current.wiki", encoding="utf-8").read()
tab = c[c.index('id="constituents"'):]; tab = tab[:tab.index("\n|}")]
cur = []
for row in tab.split("\n|-")[2:]:
    cells = [x.strip() for x in row.strip().lstrip("|").split("\n|")]
    tk = re.search(r"\{\{(?:NYSE|NASDAQ|Nasdaq)[^|]*\|([A-Z.]+)\}\}", row)
    cur.append(dict(company=clean(cells[0]), exchange=clean(cells[1]), ticker=tk.group(1) if tk else None,
                    sector=clean(cells[4]), date_added=pd.to_datetime(cells[5], errors="coerce")))
cur = pd.DataFrame(cur)

chg.to_parquet(f"{D}/dow_components.parquet", index=False)
mem.to_parquet(f"{D}/dow_membership.parquet", index=False)
cur.to_parquet(f"{D}/dow_current.parquet", index=False)
pd.set_option("display.width", 220)
print("changes", len(chg), chg.date.min().date(), chg.date.max().date(), "| membership rows", len(mem))
print(chg[chg.date >= "1999"].to_string())
n = mem.groupby("date").size()
print("members per change date (1999+):", n[n.index >= "1999"].astype(int).tolist())
print("1999+ members without ticker:", sorted(mem[(mem.date >= "1999") & mem.ticker.isna()].member.unique()))
dup = mem[mem.date >= "1999"].groupby("date").ticker.apply(lambda s: s.duplicated().sum()); print("dup tickers per date:", dup[dup > 0].to_dict())
print("current", len(cur), sorted(cur.ticker))
last = set(mem[mem.date == mem.date.max()].ticker); print("last history set == current tickers:", last == set(cur.ticker), last ^ set(cur.ticker))
