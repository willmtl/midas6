#!/usr/bin/env python3
"""Backfill dated SHORT-INTEREST history from Polygon -> .data/short_interest_polygon.jsonl (as-of archive).

Fundamental.short_pct_float is a current snapshot (no history), so short interest was un-backtestable.
Polygon /stocks/v1/short-interest returns bi-monthly settlement history back to ~2017 (short_interest shares,
avg_daily_volume, days_to_cover) — deep enough for the 2021-2026 H4 window, and covered even on small-caps.
Writes one jsonl row per (ticker, settlement_date) so h4_c_short can join it as-of and bucket the dip-buy.
Run: MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python -u /app/fetch_short_interest.py
"""
import os, json, time, urllib.request, urllib.error, warnings
warnings.filterwarnings("ignore")

OUT = "/app/.data/short_interest_polygon.jsonl"
KEY = os.environ.get("POLYGON_API_KEY")


def fetch(tk):
    url = f"https://api.polygon.io/stocks/v1/short-interest?ticker={tk}&limit=1000&apiKey={KEY}"
    rows = []
    for _ in range(6):                       # follow next_url paging
        try:
            r = json.load(urllib.request.urlopen(url, timeout=20))
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(2); continue
            return []   # a failed page: partial history would replace the archived full one (merge keys by ticker)
        except Exception:
            return []
        for x in r.get("results", []):
            # `settlement_date` is the key every live consumer (si_fetch / flagship_si_exclusion /
            # survivorship) reads; `date` kept for h4_c_short. Settlement != publication (~8-10bd later):
            # consumers must lag it.
            rows.append({"ticker": tk, "settlement_date": x.get("settlement_date"),
                         "date": x.get("settlement_date"),
                         "short_interest": x.get("short_interest"),
                         "avg_daily_volume": x.get("avg_daily_volume"),
                         "days_to_cover": x.get("days_to_cover")})
        nxt = r.get("next_url")
        if not nxt:
            break
        url = nxt + f"&apiKey={KEY}"
    else:
        return []   # ran out of attempts with pages left: incomplete
    return rows


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
    import django; django.setup()
    from h4_on_signals_study import candidate_windows
    import intraday_data as ID
    allowedC, _ = candidate_windows("C")
    cached = {p.stem for p in (ID.DATA / "4h").glob("*.parquet")}
    names = sorted(set(allowedC) | cached)      # C names + any cached-4h name (reusable archive)
    print(f"backfilling short interest for {len(names)} names...", flush=True)
    n_rows = n_ok = 0
    from pathlib import Path
    Path(OUT).parent.mkdir(parents=True, exist_ok=True)
    # The archive is SHARED with the live nightly si_fetch (flagship SI). Merge: keep every existing row
    # for tickers this run did not (successfully) fetch, replace only fetched tickers, write atomically.
    # (Previously truncated the shared file with "w" and wrote rows keyed `date` only -> wiped the live
    # archive and left consumers reading `settlement_date` with nothing.)
    fresh = {}
    for i, tk in enumerate(names):
        rows = [r for r in fetch(tk) if r["settlement_date"] and r["short_interest"] is not None]
        if rows:
            n_ok += 1
            dedup = {r["settlement_date"]: r for r in rows}
            fresh[tk] = [dedup[k] for k in sorted(dedup)]
            n_rows += len(dedup)
        if (i + 1) % 50 == 0:
            print(f"  {i+1}/{len(names)}  names_with_data={n_ok}  rows={n_rows}", flush=True)
        time.sleep(0.05)
    if not fresh:
        print("no rows fetched — archive left untouched", flush=True)
        return
    tmp = OUT + ".tmp"
    kept = 0
    with open(tmp, "w") as f:
        if os.path.exists(OUT):
            with open(OUT) as old:
                for line in old:
                    try:
                        r = json.loads(line)
                    except ValueError:
                        continue
                    if r.get("ticker") in fresh:
                        continue
                    if "settlement_date" not in r and r.get("date"):
                        r["settlement_date"] = r["date"]
                    f.write(json.dumps(r) + "\n"); kept += 1
        for tk in sorted(fresh):
            for r in fresh[tk]:
                f.write(json.dumps(r) + "\n")
    os.replace(tmp, OUT)
    print(f"DONE: {n_ok}/{len(names)} names, {n_rows} rows (+{kept} kept) -> {OUT}", flush=True)


if __name__ == "__main__":
    main()
