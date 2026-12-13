#!/usr/bin/env python3
"""Score the frozen forward ledger (forward_ledger.jsonl, written by LIVE_PICK) from raw core_candle closes.
Each book is held from its formation date to the next book's date (the last one: to today, marked open).
No engine code involved, so a backtest bug can't leak into the forward record.
Run: deck-stack exec backend -- python -u forward_score.py   -> writes /app/.data/studies/forward_score.json"""
import json, os
from pathlib import Path

LEDGER = Path("/app/.data/studies/forward_ledger.jsonl")


def score(books, close_on, today):
    """books: ledger rows sorted by date; close_on(ticker, date) -> last close on/before date (None if none)."""
    rows, eq, spy_eq = [], 1.0, 1.0
    for i, b in enumerate(books):
        end = books[i + 1]["date"] if i + 1 < len(books) else today
        if end <= b["date"]:
            continue
        ret, missing = 0.0, []
        for p in b["picks"]:
            c0, c1 = close_on(p["ticker"], b["date"]), close_on(p["ticker"], end)
            if not c0 or c1 is None:
                missing.append(p["ticker"]); continue
            ret += p["weight"] * (c1 / c0 - 1)       # delisted names hold their last close (no recovery assumed)
        s0, s1 = close_on("SPY", b["date"]), close_on("SPY", end)
        spy = s1 / s0 - 1 if s0 and s1 else None
        eq *= 1 + ret; spy_eq *= 1 + (spy or 0)
        rows.append({"date": b["date"], "end": end, "open": i + 1 == len(books), "ret": round(ret, 4),
                     "spy": None if spy is None else round(spy, 4), "missing": missing})
    return {"months": rows, "total": round(eq - 1, 4), "spy_total": round(spy_eq - 1, 4)}


if __name__ == "__main__":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
    import django
    django.setup()
    import pandas as pd
    from django.db import connection

    def close_on(t, d):
        with connection.cursor() as cur:
            cur.execute("SELECT close FROM core_candle WHERE ticker=%s AND interval='1d' AND date<=%s "
                        "ORDER BY date DESC LIMIT 1", [t, d])
            r = cur.fetchone()
        return r[0] if r else None

    books = sorted((json.loads(l) for l in LEDGER.read_text().splitlines() if l.strip()), key=lambda b: b["date"]) \
        if LEDGER.exists() else []
    out = score(books, close_on, pd.Timestamp.today().strftime("%Y-%m-%d"))
    Path("/app/.data/studies/forward_score.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))
