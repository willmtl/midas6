"""Auditor changes (8-K Item 4.01) from EDGAR full-text search, and what shorting the stock after the filing earned.
Every 8-K tagged Item 4.01 is pulled per quarter; it is a resignation when its text also matches "resigned", "resign",
"resignation" or "declined to stand" (a text match, not a reading: a dismissal that mentions a past resignation counts).
Short = enter at the open of the first session after the filing date, hold h sessions; excess = minus (stock - SPY).
Tickers come from EDGAR's current name list: delisted companies often have none and drop out, the ones that went to
zero most of all, so the short returns are a lower bound. No borrow fee (small caps can cost 20-100%/yr) and no recall.
  deck-stack exec backend -- python -m engine.experiments.auditor_scan recent [--days 30]
  deck-stack exec backend -- python -m engine.experiments.auditor_scan study [--start 2015]
  deck-stack exec backend -- python -m engine.experiments.auditor_scan shells [--start 2015]
  deck-stack exec backend -- python -m engine.experiments.auditor_scan borrow [--days 365]
`borrow`: today's IBKR fee and shares available (public short-stock file) for shell exits of the last --days, by age
since the closing; no fee history, so the age buckets stand in for what a short would pay over its hold.
`shells` runs the same short study on 8-K Item 5.06 (change in shell company status: a de-SPAC or reverse merger closing),
first filing per company; spac = blank check SIC or a former name with "Acquisition".
`deal` flags a blank check (SIC 6770) or a company name change within a year of the filing (EDGAR submissions): SPACs and
reverse mergers, where the auditor swap is routine. The book: every $5+ resignation shorted for 126 sessions at 2% of
equity each, against a long SPY leg of the same notional, with a flat borrow fee; no interest on cash or short proceeds."""
import argparse, json, re, time, datetime as dt, urllib.parse, urllib.request
import numpy as np
import pandas as pd
from engine import data
from engine.metrics import stats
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


def item_hits(q, item, start, end):
    return [h for h in _search(q, start, end) if item in h["_source"].get("items", [])]


def shell_exits(start, end):
    """One row per Item 5.06 8-K filed start..end."""
    hits = item_hits('"Change in Shell Company Status"', "5.06", start, end)
    df = pd.DataFrame([parse_hit(h) for h in hits], columns=["accession", "filed", "cik", "name", "ticker"])
    return df.drop_duplicates("accession")


def auditor_changes(start, end):
    """One row per Item 4.01 8-K filed start..end, resignation True/False."""
    hits = item_hits('"certifying accountant"', "4.01", start, end)
    resigned = {h["_id"].split(":")[0] for t in RESIGN_TERMS for h in _search(f'"certifying accountant" {t}', start, end)}
    df = pd.DataFrame([parse_hit(h) for h in hits], columns=["accession", "filed", "cik", "name", "ticker"])
    return df.drop_duplicates("accession").assign(resignation=lambda d: d.accession.isin(resigned))


def quarter_changes(q, fetch=auditor_changes, name="auditor"):
    """fetch for one past quarter (pd.Period), cached; the current quarter is fetched fresh."""
    a, b = str(q.start_time.date()), str(q.end_time.date())
    if q.end_time.date() >= dt.date.today():
        return fetch(a, b)
    return data._cached(f"edgar/{name}_{q}", lambda: fetch(a, b))


def split_error(bars, split_dates):
    """A >100% day within 3 days of a split: adj_close missed the split. Other >100% days are real squeezes and stay."""
    jumps = bars.index[bars.adj_close.pct_change().abs() > 1]
    return any(abs((d - pd.Timestamp(x)).days) <= 3 for d in jumps for x in split_dates)


def prices(tk, start):
    b = data.bars(tk, f"{start}-01-01")
    return b.iloc[:0] if split_error(b, data.splits(tk).execution_date) else b


def short_returns(bars, spy, filed):
    """{f"short_{h}", f"excess_{h}"} for a short entered at the open of the first session after `filed`."""
    px = bars.loc[bars.index > pd.Timestamp(filed)]
    if px.empty or (px.index[0] - pd.Timestamp(filed)).days > 7:
        return {}  # no bars at the filing: ticker reused later, or a split error (prices() empties those)
    out, entry, d0 = {"entry_px": px.close.iloc[0]}, px.adj_open.iloc[0], px.index[0]
    for h in HORIZONS:
        if len(px) <= h:
            break
        r = px.adj_close.iloc[h] / entry - 1
        s = spy.adj_close
        rs = s.loc[px.index[h]] / s.loc[s.index >= d0].iloc[0] - 1 if px.index[h] in s.index else np.nan
        out[f"short_{h}"], out[f"excess_{h}"] = -r, -(r - rs)
    return out


def cik_meta(cik):
    """{"sic", "changes": [dates the company stopped using a former name]} from EDGAR submissions, cached as JSON."""
    fp = data.ROOT / "edgar" / "cik" / f"{cik}.json"
    if not fp.exists():
        with urllib.request.urlopen(urllib.request.Request(f"https://data.sec.gov/submissions/CIK{cik}.json",
                                                           headers=UA), timeout=60) as r:
            j = json.load(r)
        time.sleep(0.15)
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(json.dumps(dict(sic=j.get("sic") or "", changes=[f["to"][:10] for f in j.get("formerNames", [])],
                                      names=[f["name"] for f in j.get("formerNames", [])])))
    return json.loads(fp.read_text())


def deal_flag(meta, filed, days=365):
    f = pd.Timestamp(filed)
    return meta["sic"] == "6770" or any(abs((pd.Timestamp(c) - f).days) <= days for c in meta["changes"])


def book(df, start, cap=0.02, fee=0.0, hold=126):
    """Daily equity of the short book: each trade shorts `cap` of equity at entry (fixed shares, held `hold` sessions)
    and buys the same notional of SPY; one trade per ticker per `hold` window (refilings are the same event)."""
    spy = data.bars("SPY", f"{start}-01-01")
    V, S, last = {}, {}, {}
    for e in df.sort_values("filed").itertuples():
        if e.ticker in last and (pd.Timestamp(e.filed) - last[e.ticker]).days < 183:
            continue
        last[e.ticker] = pd.Timestamp(e.filed)
        b = data.bars(e.ticker, f"{start}-01-01")
        b = b[b.index > pd.Timestamp(e.filed)].iloc[:hold + 1]
        k = len(V)
        V[k] = b.adj_close / b.adj_open.iloc[0]                     # short value per $1 at entry
        s = spy.adj_close.reindex(b.index).ffill()
        S[k] = s / spy.adj_open.reindex(b.index).iloc[0]
    V, S = pd.DataFrame(V).sort_index(), pd.DataFrame(S).sort_index()
    # first day: the entry is at $1, so the change from entry is v - 1
    dV = V.diff().fillna(V - 1).where(V.notna()); dS = S.diff().fillna(S - 1).where(S.notna())
    size, eq, curve, gross = pd.Series(0.0, V.columns), 1.0, [], []
    for d in V.index:
        new = V.loc[d].notna() & (size == 0)
        size[new] = cap * eq
        live = V.loc[d].notna()
        eq += (size * (dS.loc[d].fillna(0) - dV.loc[d].fillna(0))).sum() - (size * V.loc[d].fillna(0)).sum() * fee / 252
        curve.append(eq); gross.append((size * V.loc[d].where(live, 0)).sum() / eq)
    return pd.Series(curve, V.index), pd.Series(gross, V.index)


def changes(start, end, fetch=auditor_changes, name="auditor"):
    qs = pd.period_range(pd.Timestamp(start), pd.Timestamp(end), freq="Q")
    df = pd.concat([quarter_changes(q, fetch, name) for q in qs], ignore_index=True)
    return df[(df.filed >= str(start)) & (df.filed <= str(end))]


def study(start):
    ev = changes(f"{start}-01-01", dt.date.today())
    ev = ev[ev.resignation & ev.ticker.notna()].drop_duplicates(["cik", "filed"])
    spy, rows = data.bars("SPY", f"{start}-01-01"), []
    for e in ev.itertuples():
        try:
            rows.append({**e._asdict(), "deal": deal_flag(cik_meta(e.cik), e.filed), **short_returns(prices(e.ticker, start), spy, e.filed)})
        except Exception as ex:
            print(e.ticker, "skipped:", type(ex).__name__, ex)
    df = pd.DataFrame(rows).drop(columns="Index")
    (OUT / "auditor").mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "auditor" / "resignation_shorts.csv", index=False)
    print(f"{len(ev)} resignations with a ticker, {df.short_5.notna().sum()} with prices")
    five = df[df.entry_px >= 5]
    for label, sub in (("all", df), ("entry >= $5", five), ("entry < $5", df[df.entry_px < 5]),
                       ("entry >= $5, no deal", five[~five.deal]), ("entry >= $5, deal", five[five.deal])):
        horizons(label, sub)
    run_book(five[~five.deal & five.short_5.notna()], start, "$5+, no deal")
    return df


def horizons(label, sub):
    print(f"\n{label}")
    for h in HORIZONS:
        x = sub[f"excess_{h}"].dropna()
        if len(x):
            print(f"  {h:>3}d  n={len(x):4}  short {sub[f'short_{h}'].mean():+.1%}  excess mean {x.mean():+.1%}"
                  f"  median {x.median():+.1%}  win {(x > 0).mean():.0%}  t {x.mean() / x.std() * len(x) ** .5:+.1f}")


def run_book(clean, start, label):
    print(f"\nbook: {len(clean)} trades, {label}, 2% each, hedged with SPY")
    for fee in (0, 0.05, 0.20):
        eq, gross = book(clean, start, fee=fee)
        for label, e in (("all", eq), ("to 2022", eq[:"2022"]), ("2023+", eq["2023":])):
            st = stats(e)
            print(f"  fee {fee:4.0%} {label:8} CAGR {st['cagr']:+.1%}  vol {st['vol']:.1%}  Sharpe {st['sharpe']:+.2f}"
                  f"  max DD {st['max_dd']:.1%}")
    print(f"  gross short (last run): mean {gross.mean():.0%}, max {gross.max():.0%}")


def shells(start):
    ev = changes(f"{start}-01-01", dt.date.today(), shell_exits, "shell")
    ev = ev[ev.ticker.notna()].sort_values("filed").drop_duplicates("cik")
    spy, rows = data.bars("SPY", f"{start}-01-01"), []
    for e in ev.itertuples():
        try:
            m = cik_meta(e.cik)
            spac = m["sic"] == "6770" or any("acquisition" in n.lower() for n in m.get("names", []))
            rows.append({**e._asdict(), "spac": spac, **short_returns(prices(e.ticker, start), spy, e.filed)})
        except Exception as ex:
            print(e.ticker, "skipped:", type(ex).__name__, ex)
    df = pd.DataFrame(rows).drop(columns="Index")
    (OUT / "auditor").mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "auditor" / "shell_shorts.csv", index=False)
    print(f"{len(ev)} shell exits with a ticker, {df.short_5.notna().sum()} with prices")
    five = df[df.entry_px >= 5]
    for label, sub in (("all", df), ("entry >= $5", five), ("entry < $5", df[df.entry_px < 5]),
                       ("entry >= $5, de-SPAC", five[five.spac]), ("entry >= $5, reverse merger", five[~five.spac])):
        horizons(label, sub)
    x = five.assign(y=five.filed.str[:4]).groupby("y").excess_126.agg(["count", "mean", "median"])
    print("\n$5+ by year, 126d excess\n" + x.round(3).to_string())
    run_book(five[five.short_5.notna()], start, "$5+ shell exits")
    return df


def ibkr_borrow():
    """IBKR short-stock file: ticker -> fee (annual %), available shares ('>10000000' -> 1e7)."""
    with urllib.request.urlopen("ftp://shortstock:@ftp2.interactivebrokers.com/usa.txt", timeout=120) as r:
        lines = r.read().decode("latin-1").splitlines()
    rows = [l.split("|") for l in lines if not l.startswith("#")]
    df = pd.DataFrame([(r[0], r[6], r[7]) for r in rows if len(r) > 7], columns=["ticker", "fee", "available"])
    return df.assign(fee=pd.to_numeric(df.fee, errors="coerce"),
                     available=pd.to_numeric(df.available.str.lstrip(">"), errors="coerce")).drop_duplicates("ticker")


def borrow(days):
    ev = changes(dt.date.today() - dt.timedelta(days=days), dt.date.today(), shell_exits, "shells")
    ev = ev[ev.ticker.notna()].sort_values("filed").drop_duplicates("cik")
    df = ev.merge(ibkr_borrow(), on="ticker", how="left")
    df["age_days"] = (pd.Timestamp.today() - pd.to_datetime(df.filed)).dt.days
    df["age"] = pd.cut(df.age_days, [-1, 30, 91, 182, 366], labels=["<1m", "1-3m", "3-6m", "6-12m"])
    print(df.groupby("age", observed=True).agg(n=("ticker", "size"), listed=("fee", "count"),
                                               fee_median=("fee", "median"), fee_mean=("fee", "mean"),
                                               over_20pct=("fee", lambda f: (f > 20).sum()),
                                               no_shares=("available", lambda a: (a == 0).sum())).to_string())
    print(df.sort_values("filed", ascending=False)[["filed", "ticker", "name", "fee", "available"]].to_string(index=False))
    return df


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("recent", "study", "shells", "borrow"))
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--start", type=int, default=2015)
    a = ap.parse_args()
    if a.mode == "study":
        study(a.start)
    elif a.mode == "shells":
        shells(a.start)
    elif a.mode == "borrow":
        borrow(a.days)
    else:
        print(changes(dt.date.today() - dt.timedelta(days=a.days), dt.date.today())
              .sort_values("filed", ascending=False).to_string(index=False))
