"""Score frozen flagship books at exact session closes. Run inside the backend container."""
import json
import math
import os
from pathlib import Path

import exchange_calendars as xc
import pandas as pd

LEDGER = Path("/app/.data/studies/forward_ledger.jsonl")
CAL = xc.get_calendar("XNYS")
LOCAL = {".TO": xc.get_calendar("XTSE"), ".V": xc.get_calendar("XTSE")}


def mark_day(ticker, day):
    """Exact close on the holding's own exchange: a TSX name on a Canadian holiday marks at its last session."""
    cal = next((c for suffix, c in LOCAL.items() if ticker.endswith(suffix)), None)
    return day if cal is None else cal.date_to_session(day, direction="previous").date().isoformat()


def entry_day(book):
    """First session close strictly after recording, no earlier than formation."""
    stamp = pd.Timestamp(book["recorded_at"])
    if stamp.tzinfo is None:
        raise ValueError("recorded_at requires a timezone")
    day = max(book["date"], stamp.tz_convert("America/New_York").date().isoformat())
    session = CAL.date_to_session(day, direction="next")
    if CAL.session_close(session) <= stamp:
        session = CAL.next_session(session)
    return session.date().isoformat()


def completed_day(now):
    day = CAL.date_to_session(now.tz_convert("America/New_York").date(), direction="previous")
    if now < CAL.session_close(day):
        day = CAL.previous_session(day)
    return day.date().isoformat()


def missing_months(books, now):
    """Allow both scheduled attempts on days one and two."""
    local = now.tz_convert("America/New_York")
    expected = pd.Period(local.date(), freq="M") - (1 if local.day > 2 else 2)
    seen = {pd.Period(b["date"], freq="M") for b in books}
    if len(seen) != len(books):
        raise ValueError("Multiple frozen books in one month")
    return [str(m) for m in pd.period_range(min(seen), expected, freq="M") if m not in seen]


def score(books, close_on, today):
    """Use exact closes only. A missing active mark invalidates the compound return."""
    rows, eq, spy_eq = [], 1.0, 1.0
    starts = [entry_day(b) for b in books]
    for i, b in enumerate(books):
        start = starts[i]
        if i and (start <= starts[i-1] or b["date"] <= books[i-1]["date"]):
            raise ValueError("Duplicate or nonchronological forward ledger")
        if start > today:
            continue
        end = min(today, starts[i+1]) if i+1 < len(books) else today
        if end <= start:
            continue
        exposure = float(b.get("exposure", 1))
        picks = b["picks"]
        weights = [float(p["weight"]) for p in picks]
        if not 0 <= exposure <= 1 or any(not math.isfinite(w) or w < 0 for w in weights):
            raise ValueError("Invalid flagship exposure or weight")
        total = sum(weights)
        if picks and exposure and not total:
            raise ValueError("Invested book has no positive weights")

        def change(ticker):
            a, z = close_on(ticker, mark_day(ticker, start)), close_on(ticker, mark_day(ticker, end))
            if a is None or z is None or not (0 < a < math.inf and 0 <= z < math.inf):
                return None
            return z / a - 1

        ret, missing, uncovered = 0.0, [], 0.0
        for p, w in zip(picks, weights):
            allocation = exposure * w / total if total else 0
            move = change(p["ticker"])
            if move is None:
                missing.append(p["ticker"])
                uncovered += allocation
            else:
                ret += allocation * move
        spy = change("SPY")
        eq = None if uncovered or eq is None else eq * (1 + ret)
        spy_eq = None if spy is None or spy_eq is None else spy_eq * (1 + spy)
        rows.append(dict(date=b["date"], recorded_at=b["recorded_at"], entry=start, end=end,
                         open=i+1 == len(books) or starts[i+1] > today,
                         ret=None if uncovered else round(ret, 4),
                         spy=None if spy is None else round(spy, 4), missing=missing,
                         missing_weight=uncovered, provisional=bool(uncovered or spy is None)))
    return dict(months=rows, total=None if eq is None or not rows else round(eq-1, 4),
                spy_total=None if spy_eq is None or not rows else round(spy_eq-1, 4),
                pending=[b["date"] for b, start in zip(books, starts) if start >= today])


if __name__ == "__main__":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
    import django
    django.setup()
    from django.db import connection

    def close_on(t, d):
        with connection.cursor() as cur:
            cur.execute("SELECT close FROM core_candle WHERE ticker=%s AND interval='1d' AND date=%s", [t, d])
            r = cur.fetchone()
        return r[0] if r else None

    books = sorted((json.loads(line) for line in LEDGER.read_text().splitlines() if line.strip()),
                   key=lambda b: b["date"])
    if not books:
        raise ValueError("No frozen books")
    now = pd.Timestamp.now(tz="UTC")
    gaps = missing_months(books, now)
    if gaps:
        raise ValueError(f"Missing monthly freezes: {gaps}")
    out = score(books, close_on, completed_day(now))
    dest = LEDGER.with_name("forward_score.json")
    backup = dest.with_suffix(".pre_normalization.json")
    if dest.exists() and not backup.exists():
        backup.write_bytes(dest.read_bytes())
    tmp = dest.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, indent=2, allow_nan=False))
    tmp.replace(dest)
    print(json.dumps(out, indent=2))
