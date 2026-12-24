"""Market data service: every fetch is cached as parquet under $ENGINE_DATA (default engine/.cache, gitignored).
Sources (see README "Data providers"):
- ThetaData VALUE  : option EOD chains with closing bid/ask (2020-01+), option NBBO quotes at 1m/5m (2020+).
                     No vendor IV/greeks on this tier -> engine.vol computes them from quote midpoints.
- Polygon          : stock daily bars (raw + split-adjusted), 5m stock bars, splits, dividends.
- EODHD            : earnings report dates with before/after-market flag, EPS actual/estimate; stock daily bars
                     before Polygon's first bar (~10 years back) or for symbols Polygon lacks.
- FRED (no key)    : 3M T-bill (DTB3) for cash interest / BS rate, USD/CAD (DEXCAUS).
Run inside the backend image:  deck-stack exec backend -- python -m engine.data fetch --start 2020-01-01"""
import os, io, json, time, argparse, datetime as dt, urllib.error, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd

from engine.config import UNIVERSE

ROOT = Path(os.environ.get("ENGINE_DATA", Path(__file__).parent / ".cache"))
UA = {"User-Agent": "rotation-engine/1.0"}
# Ticker changes: before the date the company traded under the old symbol, and both vendors key history by
# the symbol of the day ("META" before 2022-06-09 is an unrelated ETF with strikes near 15).
RENAMES = {"META": ("FB", "2022-06-09")}


def _segments(tk, start, end):
    """[(symbol, start, end)] covering start..end (ISO dates) with the symbol in use on each day."""
    old = RENAMES.get(tk)
    if not old or str(end) < old[1]:
        return [(old[0] if old else tk, str(start), str(end))]
    if str(start) >= old[1]:
        return [(tk, str(start), str(end))]
    cut = pd.Timestamp(old[1])
    return [(old[0], str(start), str((cut - pd.Timedelta(days=1)).date())), (tk, old[1], str(end))]


def _get(url, timeout=60, tries=4):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
                return r.read()
        except Exception as e:   # 4xx other than 429 (EODHD 402 on unpaid history) never succeeds on retry
            if k == tries - 1 or (isinstance(e, urllib.error.HTTPError) and 400 <= e.code < 500 and e.code != 429):
                raise
            time.sleep(2 ** k)


def _today():
    """New York date (container clock is UTC: after 19/20:00 ET dt.date.today() is already tomorrow)."""
    return pd.Timestamp.now("America/New_York").date()


def _settled(day):
    """True once `day`'s session is over in New York (a session still trading, or a future day, must not be cached)."""
    return pd.Timestamp(day).date() < pd.Timestamp.now("America/New_York").date()


def _cached(name, build, final=True):
    """final=False: build and return without reading or writing the cache (a partial / future session)."""
    if not final:
        return build()
    fp = ROOT / f"{name}.parquet"
    if fp.exists():
        return pd.read_parquet(fp)
    df = build()
    fp.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(tmp := fp.with_suffix(f".{os.urandom(6).hex()}.tmp"))
    tmp.replace(fp)  # a run killed mid-write (or two runs at once) must not leave a broken cache file
    return df


def _eodhd(path, **params):
    q = urllib.parse.urlencode({"api_token": os.environ["EODHD_API_KEY"], "fmt": "json", **params})
    return json.loads(_get(f"https://eodhd.com/api/{path}?{q}")) or []


def _polygon(path, **params):
    params["apiKey"] = os.environ["POLYGON_API_KEY"]
    out, url = [], "https://api.polygon.io" + path + "?" + urllib.parse.urlencode(params)
    while url:
        j = json.loads(_get(url))
        out += j.get("results") or []
        url = j.get("next_url") and j["next_url"] + "&apiKey=" + params["apiKey"]
    return out


# ---- stocks ----

def bars(tk, start="2019-01-01", end=None):
    """Daily bars: open/high/low/close raw (option strikes are raw) + adj_close (split-adjusted, NOT
    dividend-adjusted; indicators use it). Index = session date. Bars keyed by UTC date (recent Polygon
    daily bars are stamped 02:00 UTC; NY conversion would shift them a day)."""
    final = end is None or _settled(end)   # an explicit end of today / later would cache a partial bar for good
    end = end or str(_today() - dt.timedelta(days=1))         # settled sessions only, no partial bar

    def build():
        frames = []
        for adj in ("false", "true"):
            rows = [r for sym, a, b in _segments(tk, start, end)
                    for r in _polygon(f"/v2/aggs/ticker/{sym}/range/1/day/{a}/{b}", adjusted=adj, limit=50000)]
            frames.append(pd.DataFrame(rows, columns=["t", "o", "h", "l", "c", "v"])
                          .assign(date=lambda d: pd.to_datetime(d["t"], unit="ms").dt.normalize()).set_index("date"))
        raw, adj = frames
        df = pd.DataFrame({"open": raw["o"], "high": raw["h"], "low": raw["l"], "close": raw["c"],
                           "volume": raw["v"], "adj_close": adj["c"], "adj_open": adj["o"],
                           "adj_high": adj["h"], "adj_low": adj["l"]}).dropna(subset=["close"])
        # Polygon keeps ~10 years and lacks many OTC/foreign symbols: EODHD fills the days before its first bar
        # fetch 5 days past the join too: they show whether EODHD's company is the one Polygon has there
        first = str(df.index[min(4, len(df) - 1)].date()) if len(df) else end
        try:
            # EODHD keys the whole history by today's symbol (META.US, not FB.US)
            old = _eodhd(f"eod/{tk.replace('.', '-')}.US", **{"from": start, "to": first}) if start <= first else []
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
            old = []  # symbol unknown to EODHD
        if not old:
            return df
        old = pd.DataFrame(old).assign(date=lambda d: pd.to_datetime(d["date"])).set_index("date")
        both = old.index.intersection(df.index)
        if len(both) and ((old.loc[both, "close"] / df.loc[both, "close"] - 1).abs().median() > .02):
            return df  # reused symbol: EODHD has today's holder, Polygon an earlier company (BBBY: Overstock vs Bed Bath)
        # split-adjust like Polygon (to today's shares, no dividends): divide by every later split's ratio
        factor = pd.Series(1.0, index=old.index)
        for sp in _eodhd(f"splits/{tk.replace('.', '-')}.US", **{"from": start}):
            new, was = map(float, sp["split"].split("/"))
            factor[factor.index < pd.Timestamp(sp["date"])] *= new / was
        old = pd.DataFrame({"open": old["open"], "high": old["high"], "low": old["low"], "close": old["close"],
                            "volume": old["volume"], "adj_close": old["close"] / factor, "adj_open": old["open"] / factor,
                            "adj_high": old["high"] / factor, "adj_low": old["low"] / factor})
        return pd.concat([old[old.index < df.index.min()] if len(df) else old, df]).dropna(subset=["close"])
    try:
        return _cached(f"bars/{tk}_{start}_{end}", build, final)
    except urllib.error.HTTPError as e:
        # shortcut: EODHD 402 (unpaid pre-Polygon history): slice the cached file starting at or before `start` that ends
        # latest; it may end a few sessions early and miss a split since. Upgrade the EODHD plan to drop this.
        fs = [f for f in (ROOT / "bars").glob(f"{tk}_*_*.parquet") if f.stem[len(tk) + 1:].split("_")[0] <= start]
        if e.code != 402 or not fs:
            raise
        df = pd.read_parquet(max(fs, key=lambda f: f.stem.rsplit("_", 1)[1]))
        return df[(df.index >= pd.Timestamp(start)) & (df.index <= pd.Timestamp(end))]


def bars_5m(tk, day):
    """Regular-session 5-minute bars (raw prices), index = bar START time in America/New_York."""
    def build():
        sym = _segments(tk, day, day)[0][0]
        rows = _polygon(f"/v2/aggs/ticker/{sym}/range/5/minute/{day}/{day}", adjusted="false", limit=50000)
        if not rows:
            return pd.DataFrame(columns=["open", "high", "low", "close", "volume"])
        df = pd.DataFrame(rows)
        df.index = pd.to_datetime(df["t"], unit="ms", utc=True).dt.tz_convert("America/New_York")
        df = df.rename(columns={"o": "open", "h": "high", "l": "low", "c": "close", "v": "volume"})
        return df.between_time("09:30", "15:55")[["open", "high", "low", "close", "volume"]]
    return _cached(f"bars5m/{tk}/{day}", build, _settled(day))   # today's bars are partial: never cached as final


def splits(tk):
    return _cached(f"splits/{tk}_{_today():%Y%m%d}", lambda: pd.DataFrame(
        _polygon("/v3/reference/splits", ticker=tk, limit=1000), columns=["execution_date", "split_from", "split_to"]))


def dividends(tk):
    """ex_dividend_date, pay_date, cash_amount. An exact repeat of a record (same ex-date, pay date and amount) is
    dropped so callers summing by ex-date never count one distribution twice."""
    return _cached(f"dividends/{tk}_{_today():%Y%m%d}", lambda: pd.DataFrame(
        _polygon("/v3/reference/dividends", ticker=tk, limit=1000), columns=["ex_dividend_date", "pay_date", "cash_amount"])
    ).drop_duplicates(ignore_index=True)


def earnings(tk):
    """report_date, when ('BeforeMarket'|'AfterMarket'|None), eps_actual, eps_estimate, surprise_pct from EODHD
    Earnings::History (the estimate is as EODHD stores it today; not verified point-in-time)."""
    def build():
        sym = tk.replace(".", "-") + ".US"
        hist = _eodhd(f"fundamentals/{sym}", filter="Earnings::History") or {}
        hist = hist if isinstance(hist, dict) else {}                  # ETFs: EODHD answers with a string
        rows = [(e.get("reportDate"), e.get("beforeAfterMarket"), e.get("epsActual"), e.get("epsEstimate"),
                 e.get("surprisePercent")) for e in hist.values() if e.get("reportDate")]
        return pd.DataFrame(rows, columns=["report_date", "when", "eps_actual", "eps_estimate", "surprise_pct"])
    return _cached(f"earnings/{tk}_eps_{_today():%Y%m%d}", build)


def fred(series):
    """Daily FRED series (DTB3 in %, DEXCAUS in CAD per USD), forward-filled over holidays."""
    def build():
        try:
            df = pd.read_csv(io.BytesIO(_get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}")))
        except Exception:   # FRED down/timing out: reuse the newest earlier day's copy rather than kill the run
            old = sorted((ROOT / "fred").glob(f"{series}_*.parquet"))
            if old:
                return pd.read_parquet(old[-1])
            csv = ROOT / "fred" / f"{series}.csv"   # older plain-CSV download, same layout as FRED's
            if not csv.exists():
                raise
            df = pd.read_csv(csv)
        df.columns = ["date", "value"]
        return df.assign(date=pd.to_datetime(df["date"]), value=pd.to_numeric(df["value"], errors="coerce"))
    return _cached(f"fred/{series}_{_today():%Y%m%d}", build).set_index("date")["value"].ffill()


def borrow():
    """IBorrowDesk US export (Interactive Brokers stock loan, 2015-07-13+): ticker, conid, date, available, fee %,
    rebate %, low/high fee and available. Rows before 2021-02-01 (and stretches in 2024) are one 09:30 ET snapshot,
    low/high blank. ticker = IB's latest symbol for the contract (old symbols not recorded); one ticker can map to
    several conids (reverse split, relabel). Built once from iborrowdesk/raw_usa.zip (project .data/iborrowdesk-export-usa.zip)."""
    def build():
        import zipfile
        num = ["available", "low_available", "high_available", "fee", "low_fee", "high_fee", "rebate"]
        out = []
        with zipfile.ZipFile(ROOT / "iborrowdesk" / "raw_usa.zip") as z:
            for n in z.namelist():
                if n.endswith(".csv") and "-" in n and n != "coverage.csv":
                    tk, conid = n.rsplit("/", 1)[-1][:-4].rsplit("-", 1)
                    df = pd.read_csv(z.open(n), usecols=["date"] + num)
                    out.append(df.astype({c: "float32" for c in num}).assign(ticker=tk, conid=int(conid)))
        df = pd.concat(out, ignore_index=True)
        return df.assign(date=pd.to_datetime(df["date"]), ticker=df["ticker"].astype("category"))
    return _cached("iborrowdesk/usa", build)


# ---- options (ThetaData) ----

def _theta():
    from thetadata import ThetaClient
    return ThetaClient(api_key=os.environ["THETADATA_API_KEY"])


NO_DATA = ("NOT_FOUND", "No data found", "INVALID_ARGUMENT", "PERMISSION_DENIED")   # definitive: cache the gap


def _theta_call(fn, label):
    """fn(client) with retries and a fresh login (a second client on the key invalidates the session).
    None on a definitive no-data / entitlement answer; any other error raises so no gap gets cached."""
    attempt = 0
    while True:
        try:
            return fn(_theta())
        except Exception as x:
            if any(k in str(x) for k in NO_DATA):
                print(f"  {label}: {str(x)[:80]}")
                return None
            if "RESOURCE_EXHAUSTED" in str(x) or "UNAUTHENTICATED" in str(x):   # concurrency cap / session kicked by another client on the key: wait it out
                time.sleep(30)
                continue
            attempt += 1
            if attempt == 6 or "Corrupt FIT" in str(x):   # decode error repeats on every retry
                raise
            time.sleep(10 * attempt)


def _chain_frame(pl_df):
    df = pl_df.to_pandas()
    df["right"] = df["right"].str[0].str.upper()
    df["expiration"] = pd.to_datetime(df["expiration"])
    return df


def _monthly(tk, year, fetch, label, cols):
    """Concatenate fetch(sym, start, end) (sym as an OCC root: BRK.B -> BRKB) over the year's months and ticker-symbol segments."""
    out = []
    for m in range(1, 13):
        s = dt.date(year, m, 1)
        e = min((s + pd.offsets.MonthEnd(1)).date(), _today() - dt.timedelta(days=1))
        if s > e:
            break
        for sym, a, b in _segments(tk, s, e):
            df = _theta_call(lambda c: _chain_frame(fetch(c, sym.replace(".", ""), dt.date.fromisoformat(a), dt.date.fromisoformat(b))),
                             f"{label} {sym} {a}")
            if df is None:
                continue
            df["date"] = pd.to_datetime(df["created" if "created" in df else "timestamp"]).dt.tz_localize(None).dt.normalize()
            out.append(df[cols])
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame(columns=cols)


def _year_key(kind, tk, year):
    # the running year is re-fetched daily (whole year, ~12 calls per ticker); older copies are dropped
    if year < _today().year:
        return f"{kind}/{tk}/{year}"
    day = f"{year}_{_today():%Y%m%d}"
    built = any((ROOT / kind / tk).glob(f"{day}*.parquet"))   # drop old copies only once today's exists: a failed refetch keeps them
    for old in (ROOT / kind / tk).glob(f"{year}_*.parquet"):
        if built and not old.stem.startswith(day):
            old.unlink()
    return f"{kind}/{tk}/{day}"


def chain_eod(tk, year, max_dte=60):
    """Every listed contract with DTE <= max_dte, one row per (session, contract): closing bid/ask,
    volume, OHLC. One parquet per ticker-year (fetched in monthly chunks).
    QUOTE=15:50 in the env: the chain_at NBBO instead (close = mid, no volume), so every EOD script reruns unchanged."""
    if os.environ.get("QUOTE"):
        df = chain_at(tk, year, os.environ["QUOTE"], max(max_dte, 60))
        return df[(df.expiration - df.date).dt.days <= max_dte].assign(close=lambda x: (x.bid + x.ask) / 2)
    build = lambda: _monthly(tk, year, lambda c, sym, a, b: c.option_history_eod(
        symbol=sym, expiration="*", max_dte=max_dte, start_date=a, end_date=b), "chain_eod",
        ["date", "expiration", "strike", "right", "bid", "ask", "close", "volume"])
    df = _cached(_year_key("chain_eod", tk, year) + (f"_dte{max_dte}" if max_dte != 60 else ""), build)
    return df.astype({"date": "datetime64[ns]", "expiration": "datetime64[ns]", "strike": float,
                      "bid": float, "ask": float})              # empty years are stored with object columns


def chain_win(tk, start, end, max_dte=130):
    """chain_eod for one window (ISO dates, past only), longer expiries: one call per trade instead of a ticker-year."""
    cols = ["date", "expiration", "strike", "right", "bid", "ask", "close", "volume"]
    def build():
        out = []
        for sym, a, b in _segments(tk, start, end):
            df = _theta_call(lambda c: _chain_frame(c.option_history_eod(
                symbol=sym.replace(".", ""), expiration="*", max_dte=max_dte,
                start_date=dt.date.fromisoformat(a), end_date=dt.date.fromisoformat(b))), f"chain_win {sym} {a}")
            if df is not None:
                df["date"] = pd.to_datetime(df["created" if "created" in df else "timestamp"]).dt.tz_localize(None).dt.normalize()
                out.append(df[cols])
        return pd.concat(out, ignore_index=True) if out else pd.DataFrame(columns=cols)
    df = _cached(f"chain_win/{tk}/{start.replace('-', '')}_{end.replace('-', '')}_dte{max_dte}", build)
    return df.astype({"date": "datetime64[ns]", "expiration": "datetime64[ns]", "strike": float,
                      "bid": float, "ask": float})              # empty years are stored with object columns


def chain_day(tk, d, hhmm="15:50", max_dte=60):
    """chain_at for one session d (Timestamp): the NBBO at hhmm of every expiration <= max_dte, cached per day."""
    def fetch(d):
        for sym, _, _ in _segments(tk, d.date(), d.date()):
            q = lambda exp: _theta_call(lambda c: _chain_frame(c.option_history_quote(
                symbol=sym.replace(".", ""), expiration=exp, date=d.date(), interval="1m",
                start_time=f"{hhmm}:00", end_time=f"{hhmm}:00")), f"chain_at {sym} {d:%Y-%m-%d} {exp}")
            try:
                df = q("*")
            except Exception as x:   # some days' whole-chain reply fails to decode every time: fetch it per expiration
                if "Corrupt FIT" not in str(x):
                    raise
                exps = _theta_call(lambda c: c.option_list_expirations(symbol=sym.replace(".", "")).to_pandas().iloc[:, -1], f"expirations {sym}")
                exps = [e.date() for e in pd.to_datetime(exps) if 0 <= (e - d).days <= max_dte]
                def q_or_skip(e):   # shortcut: an expiration that still fails to decode is dropped for that day, logged
                    try:
                        return q(e)
                    except Exception as y:
                        if "Corrupt FIT" not in str(y):
                            raise
                        print(f"  chain_at {sym} {d:%Y-%m-%d} {e}: corrupt, skipped")
                parts = [p for p in map(q_or_skip, exps) if p is not None]
                df = pd.concat(parts, ignore_index=True) if parts else None
            if df is not None and len(df):
                df = df[(df.expiration - d).dt.days <= max_dte]
                return df.assign(date=d)[["date", "expiration", "strike", "right", "bid", "ask"]]
        return pd.DataFrame(columns=["date", "expiration", "strike", "right", "bid", "ask"])
    return _cached(f"chain_{hhmm.replace(':', '')}/{tk}/days/{d:%Y%m%d}" + (f"_dte{max_dte}" if max_dte != 60 else ""), lambda: fetch(d))


def chain_at(tk, year, hhmm="15:50", max_dte=60):
    """Like chain_eod but the NBBO at hhmm ET (the closing NBBO runs to 16:15 for ETF options, too wide to trade):
    one bulk quote per session, every expiration <= max_dte. One parquet per ticker-year."""
    def build():
        days = bars(tk, f"{year}-01-01", min(f"{year}-12-31", str(_today() - dt.timedelta(days=1)))).index   # settled sessions; a fixed end cached the first fetch forever
        one = lambda d: chain_day(tk, d, hhmm, max_dte)   # per-day cache: a dropped fetch resumes
        with ThreadPoolExecutor(int(os.environ.get("THREADS", 2))) as ex:
            parts = [x for x in ex.map(one, days) if x is not None]
            return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["date", "expiration", "strike", "right", "bid", "ask"])
    df = _cached(_year_key(f"chain_{hhmm.replace(':', '')}", tk, year) + (f"_dte{max_dte}" if max_dte != 60 else ""), build)
    return df.astype({"date": "datetime64[ns]", "expiration": "datetime64[ns]", "strike": float, "bid": float, "ask": float})   # some cached days hold None -> object dtype


def iv_eod(tk, exp, days=75):
    """ThetaData's own EOD IV (greeks EOD, 17:15 close) of the strikes near the money for one expiration over its last
    `days` calendar days: one call per expiration (expiration=* only allows one day per call). Write-once per expiration."""
    e = pd.Timestamp(exp)
    cols = ["date", "expiration", "strike", "right", "implied_vol", "underlying_price"]
    def build():
        out = []
        for sym, a, b in _segments(tk, (e - pd.Timedelta(days=days)).date(), e.date()):
            df = _theta_call(lambda c: _chain_frame(c.option_history_greeks_eod(symbol=sym.replace(".", ""), expiration=e.date(),
                             start_date=dt.date.fromisoformat(a), end_date=dt.date.fromisoformat(b), strike_range=3)), f"iv_eod {sym} {e:%Y-%m-%d}")
            if df is not None:
                df["date"] = pd.to_datetime(df["timestamp"]).dt.tz_localize(None).dt.normalize(); out.append(df[cols])
        return pd.concat(out, ignore_index=True) if out else pd.DataFrame(columns=cols)
    return _cached(f"iv_eod/{tk}/{e:%Y%m%d}", build)


def atm_iv30(tk, start=2019, end=2025):
    """30d ATM IV per session from iv_eod on the monthly expirations (3rd-Friday week): per day the expiration nearest 30
    calendar days (20-50), mean call/put IV at the strike nearest the underlying."""
    ex = _theta_call(lambda c: c.option_list_expirations(symbol=tk.replace(".", "")).to_pandas(), f"expirations {tk}")
    ex = pd.to_datetime(ex.iloc[:, -1]) if ex is not None else pd.Series(dtype="datetime64[ns]")
    ex = ex[(ex.dt.year >= start) & (ex.dt.year <= end) & ex.dt.day.between(14, 21) & ex.dt.weekday.isin([3, 4])]
    ex = ex.groupby(ex.dt.to_period("M")).max()
    g = pd.concat([iv_eod(tk, e) for e in ex] or [pd.DataFrame(columns=["date"])])
    if g.empty:
        return pd.Series(dtype=float)
    g = g.astype({"strike": float, "implied_vol": float, "underlying_price": float})
    g = g[(g.implied_vol > 0) & (g.implied_vol < 5)].assign(dte=(pd.to_datetime(g.expiration) - g.date).dt.days)
    g = g[g.dte.between(20, 50)].assign(e30=lambda x: (x.dte - 30).abs(), gap=lambda x: (x.strike - x.underlying_price).abs())
    g = g[g.e30 == g.groupby("date").e30.transform("min")]
    g = g[g.gap == g.groupby("date").gap.transform("min")]
    return g.groupby("date").implied_vol.mean()


def open_interest(tk, year, max_dte=60):
    """Open interest per (session, contract) with DTE <= max_dte, as reported at that session's open (OCC's
    count from the prior night). One parquet per ticker-year."""
    build = lambda: _monthly(tk, year, lambda c, sym, a, b: c.option_history_open_interest(
        symbol=sym, expiration="*", max_dte=max_dte, start_date=a, end_date=b), "open_interest",
        ["date", "expiration", "strike", "right", "open_interest"])
    df = _cached(_year_key("open_interest", tk, year) + (f"_dte{max_dte}" if max_dte != 60 else ""), build)
    return df.astype({"date": "datetime64[ns]", "expiration": "datetime64[ns]", "strike": float, "open_interest": float})


def chain_5m(tk, day, expiration, interval="5m"):
    """Whole-chain NBBO at 5-minute (or interval) marks for one expiration on one session (ThetaData bulk quote)."""
    def build():
        d = pd.Timestamp(day).date()
        df = _theta_call(lambda c: _chain_frame(c.option_history_quote(
            symbol=_segments(tk, d, d)[0][0].replace(".", ""), expiration=pd.Timestamp(expiration).date(), strike="*", right="both",
            date=d, interval=interval)), f"chain_{interval} {tk} {day} {expiration}")
        if df is None:
            return pd.DataFrame(columns=["timestamp", "expiration", "strike", "right", "bid", "ask"])
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        return df[["timestamp", "expiration", "strike", "right", "bid", "ask", "bid_size", "ask_size"]]
    return _cached(f"chain{interval}/{tk}/{pd.Timestamp(day):%Y%m%d}_{pd.Timestamp(expiration):%Y%m%d}", build, _settled(day))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["fetch"])
    ap.add_argument("--start", default="2020-01-01")
    ap.add_argument("--tickers", default=",".join(UNIVERSE))
    ap.add_argument("--oi", action="store_true", help="fetch open interest instead of EOD chains")
    a = ap.parse_args()
    fred("DTB3"); fred("DEXCAUS")
    y0 = int(a.start[:4])
    for tk in a.tickers.split(","):
        b = bars(tk, start="2019-01-01")
        splits(tk); dividends(tk)
        if tk not in ("SPY", "QQQ"):
            earnings(tk)
        for y in range(y0, _today().year + 1):
            n = len(chain_eod(tk, y)) if not a.oi else len(open_interest(tk, y))
            print(f"{tk} {y}: {n} {'OI' if a.oi else 'chain'} rows", flush=True)
        print(f"{tk}: {len(b)} bars {b.index.min():%Y-%m-%d}..{b.index.max():%Y-%m-%d}", flush=True)


if __name__ == "__main__":
    main()
