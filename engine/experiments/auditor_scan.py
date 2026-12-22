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
import os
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
    if q.end_time.date() >= pd.Timestamp.now("America/New_York").date():   # EDGAR dates are ET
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
    out, entry, d0 = {"entry_px": px.open.iloc[0]}, px.adj_open.iloc[0], px.index[0]
    dead = px.index[-1] < spy.index[-1] - pd.Timedelta(days=10)   # delisted: covered at the last close, not dropped
    for h in HORIZONS:
        if len(px) <= h and not dead:
            break
        k = min(h, len(px) - 1)
        r = px.adj_close.iloc[k] / entry - 1
        s = spy.adj_close
        rs = s.loc[px.index[k]] / spy.adj_open.loc[d0] - 1 if px.index[k] in s.index and d0 in spy.index else np.nan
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
        _tmp = fp.with_name(fp.name + ".tmp")
        _tmp.write_text(json.dumps(dict(sic=j.get("sic") or "", changes=[f["to"][:10] for f in j.get("formerNames", [])],
                                      names=[f["name"] for f in j.get("formerNames", [])])))
        os.replace(_tmp, fp)
    return json.loads(fp.read_text())


def polygon_tickers(cik):
    """[(ticker, delisted date or None)] for the company's common stock, active and delisted (Polygon), cached."""
    fp = data.ROOT / "edgar" / "ptk" / f"{cik}.json"
    if not fp.exists():
        rows = [(r["ticker"], (r.get("delisted_utc") or "")[:10] or None)
                for active in ("true", "false") for r in data._polygon("/v3/reference/tickers", cik=cik, active=active, limit=100)
                if r.get("type") in ("CS", "ADRC", "OS")]
        fp.parent.mkdir(parents=True, exist_ok=True)
        _tmp = fp.with_name(fp.name + ".tmp")
        _tmp.write_text(json.dumps(rows))
        os.replace(_tmp, fp)
    return json.loads(fp.read_text())


def ticker_on(rows, filed):
    """The symbol trading after `filed`: the first one delisted after it, else the active one (EDGAR's list is today's
    symbol, often missing or stale for delisted names and de-SPACs)."""
    later = sorted((d, t) for t, d in rows if d and d > filed)
    active = [t for t, d in rows if not d]
    return later[0][1] if later else active[0] if active else None


def resolve(ev):
    """ev with ticker = the Polygon symbol on the filing date where Polygon knows the CIK, else EDGAR's."""
    return ev.assign(ticker=[ticker_on(polygon_tickers(c), f) or t for c, f, t in zip(ev.cik, ev.filed, ev.ticker)])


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
    Vf, Sf = V.ffill(), S.ffill()  # a gap day must not restart the change from $1
    dV = Vf.diff().fillna(Vf - 1).where(V.notna()); dS = Sf.diff().fillna(Sf - 1).where(S.notna())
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
    ev = changes(f"{start}-01-01", pd.Timestamp.now("America/New_York").date())
    ev = resolve(ev[ev.resignation].drop_duplicates(["cik", "filed"]))
    ev = ev[ev.ticker.notna()]
    spy, rows = data.bars("SPY", f"{start}-01-01"), []
    for e in ev.itertuples():
        try:
            rows.append({**e._asdict(), "deal": deal_flag(cik_meta(e.cik), e.filed), **short_returns(prices(e.ticker, start), spy, e.filed)})
        except Exception as ex:
            print(e.ticker, "skipped:", type(ex).__name__, ex)
    df = pd.DataFrame(rows).drop(columns="Index")
    (OUT / "auditor").mkdir(parents=True, exist_ok=True)
    _dst = OUT / "auditor" / "resignation_shorts.csv"
    _tmp = str(_dst) + ".tmp"
    df.to_csv(_tmp, index=False)
    os.replace(_tmp, _dst)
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
        eq = pd.concat([pd.Series(1.0, [eq.index[0] - pd.Timedelta(days=1)]), eq])   # base $1 before the first day: its return and DD count
        for label, e in (("all", eq), ("to 2022", eq[:"2022"]), ("2023+", pd.concat([eq[:"2022"].iloc[-1:], eq["2023":]]))):
            st = stats(e)
            print(f"  fee {fee:4.0%} {label:8} CAGR {st['cagr']:+.1%}  vol {st['vol']:.1%}  Sharpe {st['sharpe']:+.2f}"
                  f"  max DD {st['max_dd']:.1%}")
    print(f"  gross short (last run): mean {gross.mean():.0%}, max {gross.max():.0%}")


def shells(start):
    ev = changes(f"{start}-01-01", dt.date.today(), shell_exits, "shell")
    ev = resolve(ev.sort_values("filed").drop_duplicates("cik"))
    ev = ev[ev.ticker.notna()]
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
    _dst = OUT / "auditor" / "shell_shorts.csv"
    _tmp = str(_dst) + ".tmp"
    df.to_csv(_tmp, index=False)
    os.replace(_tmp, _dst)
    print(f"{len(ev)} shell exits with a ticker, {df.short_5.notna().sum()} with prices")
    five = df[df.entry_px >= 5]
    for label, sub in (("all", df), ("entry >= $5", five), ("entry < $5", df[df.entry_px < 5]),
                       ("entry >= $5, de-SPAC", five[five.spac]), ("entry >= $5, reverse merger", five[~five.spac])):
        horizons(label, sub)
    x = five.assign(y=five.filed.str[:4]).groupby("y").excess_126.agg(["count", "mean", "median"])
    print("\n$5+ by year, 126d excess\n" + x.round(3).to_string())
    run_book(five[five.short_5.notna()], start, "$5+ shell exits")
    return df


def put_quotes(tk, filed):
    """ThetaData EOD puts (DTE <= 200) for the 30 days after `filed`, one call per event, cached."""
    a = pd.Timestamp(filed) + pd.Timedelta(days=1)
    cols = ["date", "expiration", "strike", "bid", "ask"]

    def build():
        df = data._theta_call(lambda c: data._chain_frame(c.option_history_eod(
            symbol=tk.replace(".", ""), expiration="*", max_dte=200, start_date=a.date(),
            end_date=(a + pd.Timedelta(days=30)).date())), f"puts {tk}")
        if df is None:
            return pd.DataFrame(columns=cols)
        df["date"] = pd.to_datetime(df["created" if "created" in df else "timestamp"]).dt.tz_localize(None).dt.normalize()
        return df[df.right == "P"][cols]
    return data._cached(f"shell_puts/{tk}_{filed}", build).astype(
        {"date": "datetime64[ns]", "expiration": "datetime64[ns]", "strike": float, "bid": float, "ask": float})


def put_trade(q, bars, target=180, min_dte=60):
    """Buy the near-ATM put closest to `target` days out (>= min_dte) at the ask on the first quoted session; hold
    to expiration, worth intrinsic on the last close at or before it. Short leg over the same window, for comparison.
    shortcut: a delisting before expiration is marked at the last close; a split in the window drops the trade."""
    q = q[(q.ask > 0) & ((q.expiration - q.date).dt.days >= min_dte)]
    if q.empty or bars.empty:
        return {}
    d0 = q.date.min()
    q = q[q.date == d0]
    px = bars.loc[bars.index >= d0]
    if px.empty or (px.index[0] - d0).days > 3:
        return {}
    spot = px.close.iloc[0]
    exp = q.expiration.iloc[((q.expiration - d0).dt.days - target).abs().argmin()]
    q = q[q.expiration == exp]
    o = q.iloc[(q.strike - spot).abs().argmin()]
    if exp > bars.index[-1] and bars.index[-1] >= pd.Timestamp.today() - pd.Timedelta(days=7):
        return {}  # still open
    end = px.loc[:exp]
    if abs(end.close.iloc[-1] / end.adj_close.iloc[-1] - spot / px.adj_close.iloc[0]) > 0.01 * spot / px.adj_close.iloc[0]:
        return {}  # split or adjustment inside the window: intrinsic on raw closes is wrong
    payoff = max(o.strike - end.close.iloc[-1], 0.0)
    return {"put_date": d0, "dte": (exp - d0).days, "spot": spot, "strike": o.strike, "ask": o.ask,
            "spread": (o.ask - o.bid) / o.ask, "put_ret": payoff / o.ask - 1,
            "short_ret": 1 - end.adj_close.iloc[-1] / px.adj_open.iloc[0]}


def puts(start=2020):
    """Puts instead of shorts on $5+ shell exits (ThetaData history starts 2016-2020 depending on the plan)."""
    sh = pd.read_csv(OUT / "auditor" / "shell_shorts.csv", dtype={"cik": str})
    sh = sh[(sh.entry_px >= 5) & (sh.filed >= f"{start}-01-01")]
    rows = []
    for e in sh.itertuples():
        try:
            rows.append({"filed": e.filed, "ticker": e.ticker, "spac": e.spac,
                         **put_trade(put_quotes(e.ticker, e.filed), prices(e.ticker, start))})
        except Exception as ex:
            print(e.ticker, "skipped:", type(ex).__name__, ex)
    df = pd.DataFrame(rows)
    _dst = OUT / "auditor" / "shell_puts.csv"
    _tmp = str(_dst) + ".tmp"
    df.to_csv(_tmp, index=False)
    os.replace(_tmp, _dst)
    t = df[df.put_ret.notna()] if "put_ret" in df else df.iloc[:0]
    print(f"{len(sh)} $5+ shell exits since {start}, {len(t)} with a put bought and expired")
    if t.empty:
        return df
    for label, sub in (("all", t), ("de-SPAC", t[t.spac]), ("reverse merger", t[~t.spac])):
        r = sub.put_ret
        print(f"{label:15} n={len(sub):4}  put mean {r.mean():+.0%}  median {r.median():+.0%}  win {(r > 0).mean():.0%}"
              f"  t {r.mean() / r.std() * len(r) ** .5:+.1f}  | short same window mean {sub.short_ret.mean():+.0%}"
              f"  median {sub.short_ret.median():+.0%}")
    print(f"median DTE {t.dte.median():.0f}, median ask {t.ask.median():.2f} on spot {t.spot.median():.2f}, "
          f"median spread {t.spread.median():.0%} of ask")
    x = t.assign(y=t.filed.str[:4]).groupby("y").put_ret.agg(["count", "mean", "median"])
    print("\nby year\n" + x.round(2).to_string())
    print("\nworst/best\n" + t.sort_values("put_ret").iloc[[0, 1, 2, -3, -2, -1]][
        ["filed", "ticker", "dte", "spot", "strike", "ask", "put_ret", "short_ret"]].round(2).to_string(index=False))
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
    ev = resolve(ev.sort_values("filed").drop_duplicates("cik"))
    ev = ev[ev.ticker.notna()]
    df = ev.merge(ibkr_borrow(), on="ticker", how="left")
    df["age_days"] = (pd.Timestamp.today() - pd.to_datetime(df.filed)).dt.days
    df["age"] = pd.cut(df.age_days, [-1, 30, 91, 182, 366], labels=["<1m", "1-3m", "3-6m", "6-12m"])
    print(df.groupby("age", observed=True).agg(n=("ticker", "size"), listed=("fee", "count"),
                                               fee_median=("fee", "median"), fee_mean=("fee", "mean"),
                                               over_20pct=("fee", lambda f: (f > 20).sum()),
                                               no_shares=("available", lambda a: (a == 0).sum())).to_string())
    print(df.sort_values("filed", ascending=False)[["filed", "ticker", "name", "fee", "available"]].to_string(index=False))
    return df


PAPER = data.ROOT / "paper" / "shell_shorts.jsonl"


def paper_net(px, spy, fee, hold=126):
    """(net, sessions) of a SPY-hedged short entered at px's first open, held up to `hold` sessions, fee in %/yr."""
    h = min(hold, len(px) - 1)
    d0, d1 = px.index[0], px.index[h]
    hedge = spy.adj_close.asof(d1) / spy.adj_open.loc[d0] - 1
    return hedge - (px.adj_close.iloc[h] / px.adj_open.iloc[0] - 1) - fee / 100 * (d1 - d0).days / 365, h


def paper_score(rows):
    """Status and net return of every ledger entry; fee = mean of its daily marks."""
    marks = pd.DataFrame([r for r in rows if r.get("fee") is not None], columns=["ticker", "fee"])
    fee = marks.groupby("ticker").fee.mean()
    spy, out = data.bars("SPY", "2026-01-01"), []
    for r in (r for r in rows if r["kind"] == "entry"):
        s = {k: r[k] for k in ("date", "filed", "ticker", "fee", "available")}
        try:
            px = prices(r["ticker"], r["date"][:4])
            px = px.loc[px.index > pd.Timestamp(r["date"])]
            if not r["available"]:
                s["status"] = "no shares"
            elif px.empty:
                s["status"] = "pending"
            elif px.open.iloc[0] < 5:
                s.update(status="under $5", entry_px=px.open.iloc[0])
            else:
                net, h = paper_net(px, spy, fee.get(r["ticker"], r["fee"]) or 0)
                dead = px.index[-1] < spy.index[-1] - pd.Timedelta(days=10)   # delisted: covered at the last close
                s.update(status="closed" if h == 126 or dead else "open", entry_px=px.close.iloc[0], sessions=h, net=net)
        except Exception as ex:
            s["status"] = f"error {type(ex).__name__}"
        out.append(s)
    return pd.DataFrame(out, columns=["date", "filed", "ticker", "fee", "available", "status", "entry_px", "sessions", "net"])


def paper(days=10):
    """Forward test, daily (Celery shell-paper-daily): append each new Item 5.06 closing of the last --days with today's
    IBKR fee and shares available (kind=entry), and today's fee for each pending/open paper short (kind=fee), to an
    append-only ledger, then score it. A paper short opens at the first open after it was recorded, only with IBKR
    shares and a $5+ price; 126 sessions against long SPY at the mean of its daily fee marks."""
    rows = [json.loads(l) for l in PAPER.read_text().splitlines()] if PAPER.exists() else []
    today, num = dt.date.today(), lambda x: None if pd.isna(x) else float(x)
    ev = changes(today - dt.timedelta(days=days), today, shell_exits, "shell")
    ev = resolve(ev.sort_values("filed").drop_duplicates("cik"))
    ev = ev[ev.ticker.notna() & ~ev.cik.isin({r["cik"] for r in rows if r["kind"] == "entry"})]
    ibkr = ibkr_borrow().set_index("ticker")
    new = [dict(kind="entry", date=str(today), cik=e.cik, ticker=e.ticker, name=e.name, filed=e.filed,
                fee=num(ibkr.fee.get(e.ticker)), available=num(ibkr.available.get(e.ticker))) for e in ev.itertuples()]
    sc = paper_score(rows + new)
    marks = [dict(kind="fee", date=str(today), ticker=t, fee=num(ibkr.fee.get(t)), available=num(ibkr.available.get(t)))
             for t in sc[sc.status.isin(["pending", "open"])].ticker if t not in {n["ticker"] for n in new}]
    PAPER.parent.mkdir(parents=True, exist_ok=True)
    with PAPER.open("a") as f:
        f.writelines(json.dumps(r) + "\n" for r in new + marks)
    (OUT / "auditor").mkdir(parents=True, exist_ok=True)
    _dst = OUT / "auditor" / "shell_paper.csv"
    _tmp = str(_dst) + ".tmp"
    sc.to_csv(_tmp, index=False)
    os.replace(_tmp, _dst)
    print(f"{len(new)} new closings recorded, {len(marks)} fee marks\n" + sc.to_string(index=False))
    traded = sc[sc.net.notna()]
    if len(traded):
        print(f"\npaper shorts {len(traded)}: net mean {traded.net.mean():+.1%}, closed {(traded.status == 'closed').sum()}")
    return sc


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("recent", "study", "shells", "borrow", "puts", "paper"))
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--start", type=int, default=2015)
    a = ap.parse_args()
    if a.mode == "study":
        study(a.start)
    elif a.mode == "shells":
        shells(a.start)
    elif a.mode == "borrow":
        borrow(a.days)
    elif a.mode == "puts":
        puts(max(a.start, 2016))
    elif a.mode == "paper":
        paper(a.days)
    else:
        print(changes(dt.date.today() - dt.timedelta(days=a.days), dt.date.today())
              .sort_values("filed", ascending=False).to_string(index=False))
