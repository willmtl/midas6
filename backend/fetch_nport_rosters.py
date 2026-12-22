#!/usr/bin/env python3
"""POINT-IN-TIME ETF ROSTERS from SEC N-PORT (user: survivorship "fix this you have the one from the sector back then").
Every US ETF files its full holdings each quarter on form NPORT-P (public from 2019-Q3). For each sector ETF: series id
from sec.gov/files/company_tickers_mf.json -> NPORT-P filing list -> primary_doc.xml -> holdings (ISIN, CUSIP, value).
ISIN -> ticker via EODHD exchange-symbol-list/US, current AND delisted (a dead holding keeps its old ticker).
Writes {etf: {period_end: [tickers by weight]}} to OUT, merged with what is already there (idempotent, resumable).
Run: deck-stack exec backend -- sh -c 'NPORT_OUT=/app/_nport.json python -u fetch_nport_rosters.py [ETF ...]'"""
import os, re, sys, json, time, urllib.request, urllib.error
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import config
from api.tasks import _eodhd_get

UA = {"User-Agent": "rotation-research william2@webisoft.com"}   # same contact as fetch_edgar_filing_dates.py
OUT = os.environ.get("NPORT_OUT", "/app/.data/nport_rosters.json")
EXTRA_ETFS = ["AIQ", "ROBO", "DRNZ", "JEDI", "WCLD"]              # sector_pe_bottom_scan EXTRA themes with an ETF


def get(url, tries=4):
    for i in range(tries):
        try:
            time.sleep(0.15)                                       # SEC fair access: < 10 req/s
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(2 + 3 * i)
        except Exception:
            time.sleep(2 + 3 * i)
    return None


def isin_map():
    m = {}
    for rows in (_eodhd_get("exchange-symbol-list/US", delisted=1) or [], _eodhd_get("exchange-symbol-list/US") or []):
        for x in rows:                                             # current list second: it wins on a reused ISIN
            if x.get("Isin") and x.get("Type") in ("Common Stock", "Preferred Stock", "FUND", "ETF", None):
                m[x["Isin"]] = x["Code"].replace(".", "-")
    return m


def filings(series):
    out, start = [], 0
    while True:
        a = get(f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={series}&type=NPORT-P&dateb=&owner=include"
                f"&count=100&start={start}&output=atom")
        hrefs = re.findall(r"<filing-href>([^<]+)</filing-href>", a or "")
        out += [h.rsplit("/", 1)[0] for h in hrefs]
        if len(hrefs) < 100:
            return out
        start += 100


def holdings(folder, isin2tk):
    x = get(folder + "/primary_doc.xml")
    if not x:
        return None, []
    d = re.search(r"<repPdDate>([^<]+)", x)
    rows = []
    for b in re.findall(r"<invstOrSec>(.*?)</invstOrSec>", x, re.S):
        isin = re.search(r'<isin value="([^"]+)"', b)
        cusip = re.search(r"<cusip>([^<]+)", b)
        val = re.search(r"<valUSD>([^<]+)", b)
        code = isin.group(1) if isin else None
        if not code and cusip and len(cusip.group(1)) == 9:       # US ISIN = "US" + CUSIP + check digit
            code = next((k for k in (f"US{cusip.group(1)}{c}" for c in "0123456789") if k in isin2tk), None)
        tk = isin2tk.get(code)
        if tk:
            rows.append((float(val.group(1)) if val else 0.0, tk))
    return d.group(1) if d else None, [t for _, t in sorted(rows, reverse=True)]


def main():
    etfs = sys.argv[1:] or sorted(set(config.SECTOR_ETFS.values()) | set(EXTRA_ETFS))
    mf = json.loads(get("https://www.sec.gov/files/company_tickers_mf.json"))
    f = mf["fields"]
    series = {r[f.index("symbol")]: r[f.index("seriesId")] for r in mf["data"]}
    isin2tk = isin_map()
    print(f"ISIN map {len(isin2tk)}  ETFs {len(etfs)}", flush=True)
    res = json.load(open(OUT)) if os.path.exists(OUT) else {}
    for etf in etfs:
        if etf not in series:
            print(f"  {etf}: no SEC series (not a US '40-Act fund)", flush=True); continue
        have = res.setdefault(etf, {})
        n_new = 0
        for folder in filings(series[etf]):
            if folder in res.setdefault("_seen", {}):
                continue
            d, tks = holdings(folder, isin2tk)
            if d and len(tks) >= 3:
                have[d] = tks; n_new += 1
            if d is not None:      # fetch failed -> retry next run instead of skipping the quarter forever
                res["_seen"][folder] = d
        dates = sorted(have)
        print(f"  {etf:5} quarters {len(dates):3} (+{n_new})  {dates[0] if dates else '-'}..{dates[-1] if dates else '-'}  "
              f"names last {len(have[dates[-1]]) if dates else 0}", flush=True)
        _tmp = str(OUT) + ".tmp"
        json.dump(res, open(_tmp, "w"))
        os.replace(_tmp, OUT)
    print("wrote", OUT, flush=True)


if __name__ == "__main__":
    main()
