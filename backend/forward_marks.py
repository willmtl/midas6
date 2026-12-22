"""Stale-mark audit for forward scoring (engineering line: flag stale marks, tell missing quotes from confirmed
delistings, report sensitivity to unresolved recovery values). forward_score.score() stays the source of truth and is not
changed: it refuses to compound a month with any missing mark. This module explains *why* a mark is missing and what
the compound return would be under recovery assumptions.

Status of a mark (ticker, day):
  ok        exact close on that session
  delisted  no close, and DelistedCompany (or the caller) confirms a delisting on/before the day
  stale     no close, not confirmed delisted, last close within STALE_DAYS calendar days (feed lag, halt, holiday)
  missing   no close and nothing recent: unresolved
Sensitivity: re-score with every non-ok end mark replaced by recovery x last available close, recovery = 0 / 0.5 / 1.
Run inside the backend container: python forward_marks.py (reads the same ledger as forward_score.py)."""
import math

import forward_score as F

STALE_DAYS = 7
RECOVERIES = (0.0, 0.5, 1.0)


def classify(ticker, day, close_on, last_close, delisted_on):
    """close_on(t, d) -> float|None; last_close(t, d) -> (date_iso, close)|None strictly before d;
    delisted_on(t) -> date_iso|None."""
    c = close_on(ticker, day)
    if c is not None and math.isfinite(c) and c >= 0:
        return dict(status="ok", close=c, last=None)
    last = last_close(ticker, day)
    gone = delisted_on(ticker)
    if gone is not None and gone <= day:
        return dict(status="delisted", close=None, last=last, delisted=gone)
    if last is not None and (_days(last[0], day) <= STALE_DAYS):
        return dict(status="stale", close=None, last=last)
    return dict(status="missing", close=None, last=last)


def _days(a, b):
    from datetime import date
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def audit(books, close_on, last_close, delisted_on, today):
    """One row per non-ok mark in the scored months."""
    out = F.score(books, close_on, today)
    rows = []
    for m in out["months"]:
        for t in m["missing"]:
            for side, day in (("entry", m["entry"]), ("end", m["end"])):
                k = classify(t, F.mark_day(t, day), close_on, last_close, delisted_on)
                if k["status"] != "ok":
                    rows.append(dict(month=m["date"], ticker=t, side=side, day=day, **k))
    return out, rows


def sensitivity(books, close_on, last_close, today, recoveries=RECOVERIES):
    """Compound total under each recovery value for unresolved marks (entry marks use the last close as is)."""
    res = {}
    starts = [F.entry_day(b) for b in books]
    ends = starts[1:] + [today]
    entry = {(p["ticker"], F.mark_day(p["ticker"], s)) for b, s in zip(books, starts) for p in b["picks"]}
    end = {(p["ticker"], F.mark_day(p["ticker"], min(e, today))) for b, e in zip(books, ends) for p in b["picks"]}
    for r in recoveries:
        def filled(t, d, r=r):
            c = close_on(t, d)
            if c is not None:
                return c
            last = last_close(t, d)
            if last is None:
                return None
            return last[1] if (t, d) in entry and (t, d) not in end else last[1] * r
        out = F.score(books, filled, today)
        res[r] = dict(total=out["total"], spy_total=out["spy_total"],
                      provisional=sum(m["provisional"] for m in out["months"]))
    return res


if __name__ == "__main__":
    import json
    import os
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
    import django
    django.setup()
    from django.db import connection

    def q(sql, args):
        with connection.cursor() as cur:
            cur.execute(sql, args)
            return cur.fetchone()

    def close_on(t, d):
        r = q("SELECT close FROM core_candle WHERE ticker=%s AND interval='1d' AND date=%s", [t, d])
        return float(r[0]) if r else None

    def last_close(t, d):
        r = q("SELECT date, close FROM core_candle WHERE ticker=%s AND interval='1d' AND date<%s ORDER BY date DESC LIMIT 1", [t, d])
        return (r[0].isoformat(), float(r[1])) if r else None

    def delisted_on(t):
        r = q("SELECT delisted_date FROM core_delistedcompany WHERE ticker=%s ORDER BY delisted_date LIMIT 1", [t])
        return r[0].isoformat() if r and r[0] else None

    if not F.LEDGER.exists():
        raise SystemExit(f"No forward ledger at {F.LEDGER}")
    books = sorted((json.loads(x) for x in F.LEDGER.read_text().splitlines() if x.strip()), key=lambda b: b["date"])
    import pandas as pd
    today = F.completed_day(pd.Timestamp.now(tz="UTC"))
    out, rows = audit(books, close_on, last_close, delisted_on, today)
    print(json.dumps(dict(non_ok_marks=rows, sensitivity=sensitivity(books, close_on, last_close, today)), indent=2, default=str))
