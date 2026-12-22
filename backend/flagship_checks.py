"""Offline checks shared by flagship traces and the forward ledger."""
import pandas as pd


def signature(book):
    return (book.get("exposure", 1.0),
            [(p["ticker"], p.get("weight"), p.get("conviction")) for p in book["picks"] if p.get("ticker")])


def basket_risk(book, stocks, etfs, sessions, start, end):
    """Buy-and-hold losses from entry and running peak on synchronized daily closes."""
    dates = sessions[(sessions >= start) & (sessions <= end)]
    if len(dates) == 0:
        return None, None
    returns = pd.Series(0.0, index=dates)
    weight = 0.0
    for pick in book["picks"]:
        if not pick.get("ticker") or pick.get("weight") is None:   # None = dropped from the basket return
            continue
        name, w = pick["ticker"], pick.get("weight")
        frame = stocks.get(name, etfs.get(name))
        if frame is None or "Close" not in frame or not w:
            return None, None
        series = frame["Close"]
        base = series.asof(start)
        marks = series.reindex(dates)
        if name.endswith((".TO", ".V")):                 # Canadian holiday: carry the last TSX close one session
            marks = series.reindex(series.index.union(dates)).ffill(limit=1).reindex(dates)
        if not base > 0 or marks.isna().any():
            return None, None
        returns += w * (marks / base - 1)
        weight += w
    if not weight:
        return None, None
    equity = 1 + returns * book.get("exposure", 1.0) / weight
    return min(0.0, float(equity.min() - 1)), float((equity / equity.cummax().clip(lower=1) - 1).min())
