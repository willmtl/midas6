"""Convert downloaded SEC data (frames, tickers, EFTS pledge hits) to parquet under engine/.cache/sec_xbrl/.
Usage: python sec_convert.py [tickers|mstr|frames|efts|summary] ...  (downloads are data only)"""
import json, os, sys, glob, shutil
import pandas as pd

R = "engine/.cache/sec_xbrl"


def tickers():
    d = json.load(open(f"{R}/company_tickers.json"))
    df = pd.DataFrame(list(d.values())).rename(columns={"cik_str": "cik", "title": "name"})
    df["cik"] = df["cik"].astype("int64")
    df.to_parquet(f"{R}/company_tickers.parquet", index=False)
    os.remove(f"{R}/company_tickers.json")
    print("company_tickers", df.shape)


def mstr():
    d = json.load(open(f"{R}/companyfacts/CIK0001050446.json"))
    for tax, tags in d["facts"].items():
        for tag, v in tags.items():
            txt = (tag + " " + (v.get("label") or "") + " " + (v.get("description") or "")).lower()
            if any(k in txt for k in ("bitcoin", "digital asset", "crypto")):
                for unit, rows in v["units"].items():
                    last = max(rows, key=lambda r: r["end"])
                    print(f"{tax}:{tag} [{unit}] n={len(rows)} {rows[0]['end']}..{last['end']} last={last['val']} | {v.get('label')}")


def frames():
    os.makedirs(f"{R}/frames", exist_ok=True)
    for d in sorted(glob.glob(f"{R}/raw_frames/*/")):
        tag = os.path.basename(d.rstrip("/"))
        parts = []
        for f in sorted(glob.glob(d + "*.json")):
            j = json.load(open(f))
            df = pd.DataFrame(j.get("data", []))
            if df.empty:
                continue
            df["period"] = j.get("ccp") or os.path.basename(f)[:-5]
            df["unit"] = j.get("uom")
            parts.append(df)
        if not parts:
            print(tag, "no data"); continue
        df = pd.concat(parts, ignore_index=True)
        cols = ["cik", "entityName", "accn"] + (["start"] if "start" in df else []) + ["end", "val", "period", "unit"]
        df = df[cols]
        df["cik"] = df["cik"].astype("int64")
        for c in ("start", "end"):
            if c in df:
                df[c] = pd.to_datetime(df[c])
        df["val"] = df["val"].astype("float64")
        df.to_parquet(f"{R}/frames/{tag}.parquet", index=False)
        print(f"{tag:55s} {df.shape} {df['end'].min().date()}..{df['end'].max().date()} periods={df['period'].nunique()}")


def efts():
    rows = []
    for f in sorted(glob.glob(f"{R}/raw_efts/*.json")):
        q = "shares pledged" if os.path.basename(f).startswith("shares_pledged") else "pledged as collateral"
        for h in json.load(open(f))["hits"]["hits"]:
            s = h["_source"]
            rows.append(dict(query=q, cik=int(s["ciks"][0]) if s.get("ciks") else None,
                             display_name=(s.get("display_names") or [None])[0], form=s.get("form"),
                             file_date=s.get("file_date"), accession=s.get("adsh"), doc=h["_id"].split(":", 1)[-1]))
    df = pd.DataFrame(rows)
    df["ticker"] = df["display_name"].str.extract(r"\(([A-Z0-9.\-, ]+)\)\s+\(CIK")[0]
    df["file_date"] = pd.to_datetime(df["file_date"])
    df = df.drop_duplicates(["query", "accession", "doc"])
    df.to_parquet(f"{R}/def14a_pledge.parquet", index=False)
    print("def14a_pledge", df.shape, df.file_date.min().date(), df.file_date.max().date(),
          "unique filings", df.accession.nunique(), "ciks", df.cik.nunique())
    print(df.groupby([df.file_date.dt.year, "query"]).size().unstack())


def summary():
    for f in sorted(glob.glob(f"{R}/**/*.parquet", recursive=True)):
        df = pd.read_parquet(f)
        print(f, df.shape)


if __name__ == "__main__":
    for a in sys.argv[1:]:
        globals()[a]()
