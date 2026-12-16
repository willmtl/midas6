"""FDA original drug approvals (openFDA drugsfda bulk file: sponsor, ORIG submission with status AP and its date) as
news events. Pre-registered: long the sponsor at the open after the approval date (approvals often land after the
close), sponsor -> ticker by exact cleaned-name match (gdelt_gkg.names), one event per ticker per 90 days; then
activist_13d's book grid ranked on 2017-2020, 2021+ the check. `fda_approvals -1` = short (sell the news); any 2nd arg = looser match on the first two name words.
  deck-stack exec backend -- python -m engine.experiments.fda_approvals"""
import io, json, sys, urllib.request, zipfile
import pandas as pd
from engine import data
from engine.experiments import activist_13d, gdelt_gkg


def approvals():
    def build():
        z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen("https://download.open.fda.gov/drug/drugsfda/drug-drugsfda-0001-of-0001.json.zip", timeout=300).read()))
        r = json.load(z.open(z.namelist()[0]))["results"]
        return pd.DataFrame([(a.get("sponsor_name", ""), s["submission_status_date"]) for a in r for s in a.get("submissions", [])
                             if s.get("submission_type") == "ORIG" and s.get("submission_status") == "AP"], columns=["sponsor", "filed"])
    return data._cached("openfda_orig_ap", build)


def main(side=1, loose=None):
    a = approvals()
    a["filed"] = pd.to_datetime(a.filed, format="%Y%m%d")
    a = a[a.filed >= "2016-10-01"]
    n = gdelt_gkg.names()
    a["org"] = a.sponsor.str.upper().str.replace(gdelt_gkg.DROP, "", regex=True).str.replace(r"[^A-Z0-9& ]", " ", regex=True).str.split().str.join(" ").str.strip(" &").str.lower()
    key = lambda o: o.str.split().str[:2].str.join(" ")           # first two words: "Madrigal Pharms" ~ "Madrigal Pharmaceuticals"
    n = n.assign(org=key(n.org))[lambda x: ~x.org.duplicated(keep=False)] if len(sys.argv) > 2 else n
    a["org"] = key(a.org) if len(sys.argv) > 2 else a.org
    e = a.merge(n[["org", "ticker"]], on="org").sort_values("filed")
    print(f"{len(a)} approvals, {a.sponsor.nunique()} sponsors, {len(e)} matched to {e.ticker.nunique()} tickers")
    keep, last = [], {}
    for tk, d in zip(e.ticker, e.filed):
        ok = tk not in last or (d - last[tk]).days > 90
        keep.append(ok)
        last[tk] = d if ok else last[tk]
    return activist_13d.main("FDA approval", 0, side, "2020-12-31", e[keep][["ticker", "filed"]].copy())


if __name__ == "__main__":
    import sys
    main(*sys.argv[1:])
