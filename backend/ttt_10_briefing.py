"""Item 10, daily premarket research briefing (minimal version). Composes markdown from local, timestamped inputs only:
  market state  = last row of engine/reports/diary/weeks.csv (weekly diary) and the latest DB SPY/QQQ closes
  macro         = FRED VIXCLS, BAA10Y, T10Y3M (engine/.cache/fred/*.csv), last observation
  regime shift  = diary vix_regime / trend / breadth of the last week vs the week before
  strategy      = flagship rotation book (engine/.cache/studies/flagship_history.json): last months vs SPY
  new research  = newest engine/reports/ttt_*.md by modification time
  analogs       = link to the latest-date example in ttt_3_market_similarity.md
  events        = EODHD earnings dates in the next 14 days for live PIT top-500 names
Every claim carries its source and as-of date. Inputs older than their allowed age are flagged STALE. An audit re-reads
a sample of claims straight from the source files / DB (a second, independent parse) and reports matches.
Not covered: positions requiring review (no live position or fill logs in this checkout).
Usage: python ttt_10_briefing.py [YYYY-MM-DD]  -> engine/reports/ttt_10_briefing.md"""
import csv, datetime as dt, json, os, sys
import pandas as pd

ROOT = "/app/engine"
MAX_AGE = {"diary": 9, "fred": 5, "db": 4, "flagship": 40, "earnings": 30}     # calendar days


def stale(asof, today, max_days):
    """True when `asof` is more than `max_days` calendar days before `today` (or missing)."""
    if asof is None or pd.isna(asof):
        return True
    return (pd.Timestamp(today) - pd.Timestamp(asof)).days > max_days


def tag(asof, today, kind):
    a = pd.Timestamp(asof).strftime("%Y-%m-%d") if asof is not None and not pd.isna(asof) else "missing"
    return f"(as of {a}{', **STALE**' if stale(asof, today, MAX_AGE[kind]) else ''})"


def audit(claims, tol=1e-6):
    """claims: [(name, shown_value, refetch_callable)] -> rows (name, shown, source, ok)."""
    out = []
    for name, shown, refetch in claims:
        try:
            src = refetch()
            ok = abs(float(src) - float(shown)) <= tol * max(1.0, abs(float(src)))
        except Exception as ex:                                 # an audit failure is a finding, not a crash
            src, ok = f"error: {ex}", False
        out.append((name, shown, src, ok))
    return out


def fred_last(s):
    x = pd.read_csv(f"{ROOT}/.cache/fred/{s}.csv", index_col=0, parse_dates=True, na_values=".").iloc[:, 0].dropna()
    return x.index[-1], float(x.iloc[-1])


def fred_last_raw(s):
    """independent parse: last non-missing line of the raw CSV text."""
    for line in reversed(open(f"{ROOT}/.cache/fred/{s}.csv").read().strip().splitlines()):
        v = line.split(",")[-1].strip()
        if v not in (".", "") and v[0] in "-0123456789":
            return float(v)


def build(today):
    import ttt_common as C
    import django
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings"); django.setup()
    from core.models import Candle
    L, claims = [f"# Premarket briefing {today}", "", f"Generated {dt.datetime.now():%Y-%m-%d %H:%M} from local inputs only.", ""], []

    # market state (DB) and diary
    def db_last(t):
        c = Candle.objects.filter(ticker=t, interval="1d", date__lte=today).order_by("-date").values_list("date", "close").first()
        return (pd.Timestamp(c[0]), float(c[1])) if c else (None, float("nan"))
    L.append("## Overnight / last session")
    for t in ("SPY", "QQQ"):
        d, c = db_last(t)
        L.append(f"- {t} close {c:.2f} {tag(d, today, 'db')} [DB Candle]")
        claims.append((f"{t} close", c, lambda t=t, d=d: float(Candle.objects.filter(ticker=t, interval="1d", date=d.date()).values_list("close", flat=True)[0])))
    W = pd.read_csv(f"{ROOT}/reports/diary/weeks.csv", parse_dates=["week"])
    w, w0 = W.iloc[-1], W.iloc[-2]
    L.append(f"- Diary week {w.week:%Y-%m-%d}: SPY {w.spy:+.2f}%, QQQ {w.qqq:+.2f}%, VIX {w.vix:.1f} {tag(w.week, today, 'diary')} "
             f"[reports/diary/weeks.csv]")
    claims.append(("diary SPY week %", w.spy, lambda: float(list(csv.DictReader(open(f"{ROOT}/reports/diary/weeks.csv")))[-1]["spy"])))

    L += ["", "## Regime"]
    for s, lab in (("VIXCLS", "VIX"), ("BAA10Y", "BAA-10y credit spread"), ("T10Y3M", "10y-3m curve")):
        d, v = fred_last(s)
        L.append(f"- {lab} {v:.2f} {tag(d, today, 'fred')} [FRED {s}]")
        claims.append((f"FRED {s}", v, lambda s=s: fred_last_raw(s)))
    shifts = [f"{k}: {w0[k]} -> {w[k]}" for k in ("vix_regime", "trend", "breadth", "fed", "yields") if k in W and w[k] != w0[k]]
    L.append("- Regime shifts vs prior week: " + ("; ".join(shifts) if shifts else "none") + f" {tag(w.week, today, 'diary')}")

    L += ["", "## Strategy health (flagship rotation book)"]
    fp = f"{ROOT}/.cache/studies/flagship_history.json"
    if os.path.exists(fp):
        M = [m for m in json.load(open(fp))["months"] if m.get("basket_ret") is not None]
        last = M[-6:]
        ex = [100 * (m["basket_ret"] - (m.get("spy_ret") or 0)) for m in last]
        L.append(f"- Last {len(last)} months basket minus SPY: " + ", ".join(f"{m['date'][:7]} {e:+.1f}" for m, e in zip(last, ex)) +
                 f" pp {tag(M[-1]['date'], today, 'flagship')} [flagship_history.json]")
        L.append(f"- Current picks ({M[-1]['date']}): " + ", ".join(p["ticker"] for p in M[-1].get("picks", [])))
    else:
        L.append("- flagship_history.json missing: **STALE**")
    L += ["", "## Positions requiring review", "- Not available: no live position, order or fill log in this checkout."]

    L += ["", "## New research (newest reports)"]
    rp = f"{ROOT}/reports"
    new = sorted((f for f in os.listdir(rp) if f.startswith("ttt_") and f.endswith(".md")), key=lambda f: -os.path.getmtime(f"{rp}/{f}"))[:6]
    for f in new:
        head = [x for x in open(f"{rp}/{f}").read().splitlines() if x.strip()][1][:140]
        L.append(f"- [{f}]({f}) ({dt.datetime.fromtimestamp(os.path.getmtime(f'{rp}/{f}')):%Y-%m-%d %H:%M}): {head}")
    L.append("- Historical analogs: see the latest-date example in [ttt_3_market_similarity.md](ttt_3_market_similarity.md) "
             "(note: item 3 found analog forecasts no better than unconditional history).")

    L += ["", "## Upcoming earnings (next 14 days, live PIT top-500)"]
    import ttt_earn_common as EC
    E = EC.raw(); P = C.panel()
    live = set(P["live"].columns[P["live"].iloc[-1].values.astype(bool)])
    t0 = pd.Timestamp(today)
    up = E[(E.report_date > t0) & (E.report_date <= t0 + pd.Timedelta(days=14)) & E.t.isin(live)].sort_values("report_date")
    em = pd.Timestamp(os.path.getmtime(f"{ROOT}/.cache/ttt_earn_events.pkl"), unit="s")
    L.append(f"- {len(up)} reports {tag(em, today, 'earnings')} [EODHD cache ttt_earn_events.pkl]: " +
             (", ".join(f"{r.t} {r.report_date:%m-%d}{' ' + r.when[:1] if isinstance(r.when, str) else ''}" for r in up.head(40).itertuples()) or f"none (latest report date in the cache {E.report_date.max():%Y-%m-%d}; the cache only holds dates known when it was built)"))

    A = audit(claims)
    L += ["", f"## Audit (sample of {len(A)} claims re-read from source)", "", "| claim | shown | source | match |", "|---|---|---|---|"]
    L += [f"| {n} | {s:.4f} | {v if isinstance(v, str) else f'{float(v):.4f}'} | {'ok' if ok else '**MISMATCH**'} |" for n, s, v, ok in A]
    st = [x for x in L if "STALE" in x]
    L.insert(4, f"**Stale inputs: {len(st)}.** Audit: {sum(a[3] for a in A)}/{len(A)} match." + "\n")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    from zoneinfo import ZoneInfo   # container clock is UTC: after 19:00/20:00 ET date.today() is already tomorrow
    day = sys.argv[1] if len(sys.argv) > 1 else f"{dt.datetime.now(ZoneInfo('America/New_York')):%Y-%m-%d}"
    md = build(day)
    _dst = f"{ROOT}/reports/ttt_10_briefing.md"
    _tmp = str(_dst) + ".tmp"
    open(_tmp, "w").write(md)
    os.replace(_tmp, _dst)
    print(md)
