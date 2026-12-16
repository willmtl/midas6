"""Standalone 8-K item event books: every issuer CIK in the Form 345 records (flagship_8k.filings, EDGAR submissions,
cached), each 8-K item with 300+ filings run through activist_13d.main (same filters, K-slot book, costs, 2017-2020
choice / 2021+ check), long and short.
  deck-stack exec backend -- python -m engine.experiments.eightk_items"""
import concurrent.futures as cf
import pandas as pd
from engine.experiments.activist_13d import QS, issuers, main
from engine.experiments.flagship_8k import filings


def safe(c):
    try:
        return filings(c).assign(cik=str(c))
    except Exception:
        return None


if __name__ == "__main__":
    ciks = sorted({int(c) for q in QS for c, t in zip(issuers(q).cik, issuers(q).ticker) if isinstance(t, str) and t.isalpha() and len(t) <= 5})
    print(len(ciks), "issuer CIKs", flush=True)
    with cf.ThreadPoolExecutor(2) as ex:
        a = pd.concat([x for x in ex.map(safe, ciks) if x is not None])
    a = a[a.filingDate >= "2016-10-01"].reset_index(drop=True)
    a["file"] = a.index.astype(str)
    x = a.assign(item=a["items"].str.split(",")).explode("item")
    x = x[x.item.str.fullmatch(r"\d\.\d\d", na=False) & ~x.item.isin(["9.01", "2.02"])]
    for it, g in x.groupby("item"):
        if len(g) >= 300:
            for side in (1, -1):
                print(f"=== item {it} side {side:+d}", flush=True)
                main(f"8-K {it}", 0, side, f=g.rename(columns={"filingDate": "filed"})[["cik", "filed", "file"]])
