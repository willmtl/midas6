"""Auditor changes (8-K Item 4.01) from EDGAR full-text search, and what shorting the stock after the filing earned.
Every 8-K tagged Item 4.01 is pulled per quarter; it is a resignation when its text also matches "resigned", "resign",
"resignation" or "declined to stand" (a text match, not a reading: a dismissal that mentions a past resignation counts).
Short = enter at the open of the first session after the filing date, hold h sessions; excess = minus (stock - SPY).
Tickers come from EDGAR's current name list: delisted companies often have none and drop out, the ones that went to
zero most of all, so the short returns are a lower bound. No borrow fee (small caps can cost 20-100%/yr) and no recall.
  deck-stack exec backend -- python -m engine.experiments.auditor_scan recent [--days 30]
  deck-stack exec backend -- python -m engine.experiments.auditor_scan study [--start 2015]"""
import argparse, json, re, time, datetime as dt, urllib.parse, urllib.request
import numpy as np
import pandas as pd
from engine import data
from engine.run import OUT

UA = {"User-Agent": "rotation-research william@webisoft.com"}   # SEC fair access: contact in UA, <10 req/s
RESIGN_TERMS = ("resigned", "resign", "resignation", '"declined to stand"')
HORIZONS = (5, 21, 63, 126)


def _search(q, start, end):
    """Every 8-K hit for q filed start..end (EFTS: 100 per page)."""
    hits, frm = [], 0
    while True:
        url = "https://efts.sec.gov/LATEST/search-index?" + urllib.parse.urlencode(
            dict(q=q, forms="8-K", dateRange="custom", startdt=start, enddt=end, **({"from": frm} if frm else {})))
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            j = json.load(r)
        time.sleep(0.15)
        page = j["hits"]["hits"]
        hits += page
        frm += len(page)
        if not page or frm >= j["hits"]["total"]["value"]:
            return hits


def parse_hit(h):
    s = h["_source"]
    name = s["display_names"][0]
    tk = re.search(r"\(([A-Z][A-Z0-9.\-]*)(?:,[^)]*)?\)\s+\(CIK", name)
    return dict(accession=h["_id"].split(":")[0], filed=s["file_date"], cik=s["ciks"][0],
                name=name.split("  (")[0], ticker=tk and tk.group(1))


def auditor_changes(start, end):
    """One row per Item 4.01 8-K filed start..end, resignation True/False."""
    hits = [h for h in _search('"certifying accountant"', start, end) if "4.01" in h["_source"].get("items", [])]
    resigned = {h["_id"].split(":")[0] for t in RESIGN_TERMS for h in _search(f'"certifying accountant" {t}', start, end)}
    df = pd.DataFrame([parse_hit(h) for h in hits], columns=["accession", "filed", "cik", "name", "ticker"])
    return df.drop_duplicates("accession").assign(resignation=lambda d: d.accession.isin(resigned))


def quarter_changes(q):
    """auditor_changes for one past quarter (pd.Period), cached; the current quarter is fetched fresh."""
    a, b = str(q.start_time.date()), str(q.end_time.date())
    if q.end_time.date() >= dt.date.today():
        return auditor_changes(a, b)
    return data._cached(f"edgar/auditor_{q}", lambda: auditor_changes(a, b))


def short_returns(bars, spy, filed):
    """{f"short_{h}", f"excess_{h}"} for a short entered at the open of the first session after `filed`."""
    px = bars.loc[bars.index > pd.Timestamp(filed)]
    if px.empty or (bars.adj_close.pct_change().abs() > 1).any():  # unadjusted reverse split or reused ticker
        return {}
    out, entry, d0 = {"entry_px": px.close.iloc[0]}, px.adj_open.iloc[0], px.index[0]
    for h in HORIZONS:
        if len(px) <= h:
            break
        r = px.adj_close.iloc[h] / entry - 1
        s = spy.adj_close
        rs = s.loc[px.index[h]] / s.loc[s.index >= d0].iloc[0] - 1 if px.index[h] in s.index else np.nan
        out[f"short_{h}"], out[f"excess_{h}"] = -r, -(r - rs)
    return out


def changes(start, end):
    qs = pd.period_range(pd.Timestamp(start), pd.Timestamp(end), freq="Q")
    df = pd.concat([quarter_changes(q) for q in qs], ignore_index=True)
    return df[(df.filed >= str(start)) & (df.filed <= str(end))]


def study(start):
    ev = changes(f"{start}-01-01", dt.date.today())
    ev = ev[ev.resignation & ev.ticker.notna()].drop_duplicates(["cik", "filed"])
    spy, rows = data.bars("SPY", f"{start}-01-01"), []
    for e in ev.itertuples():
        try:
            rows.append({**e._asdict(), **short_returns(data.bars(e.ticker, f"{start}-01-01"), spy, e.filed)})
        except Exception as ex:
            print(e.ticker, "skipped:", type(ex).__name__, ex)
    df = pd.DataFrame(rows).drop(columns="Index")
    (OUT / "auditor").mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "auditor" / "resignation_shorts.csv", index=False)
    print(f"{len(ev)} resignations with a ticker, {df.short_5.notna().sum()} with prices")
    for label, sub in (("all", df), ("entry >= $5", df[df.entry_px >= 5]), ("entry < $5", df[df.entry_px < 5])):
        print(f"\n{label}")
        for h in HORIZONS:
            x = sub[f"excess_{h}"].dropna()
            if len(x):
                print(f"  {h:>3}d  n={len(x):4}  short {sub[f'short_{h}'].mean():+.1%}  excess mean {x.mean():+.1%}"
                      f"  median {x.median():+.1%}  win {(x > 0).mean():.0%}  t {x.mean() / x.std() * len(x) ** .5:+.1f}")
    return df


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("recent", "study"))
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--start", type=int, default=2015)
    a = ap.parse_args()
    if a.mode == "study":
        study(a.start)
    else:
        print(changes(dt.date.today() - dt.timedelta(days=a.days), dt.date.today())
              .sort_values("filed", ascending=False).to_string(index=False))
