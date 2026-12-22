#!/usr/bin/env python3
"""Rebalance-timing test for the flagship book, every arm scored the same way from daily closes.
  delay N : each new book is traded N trading days after its formation close (the old book is held meanwhile).
  semi    : month-end book until the mid-month book (MID_MONTH=1 trace, flagship_history_mid.json), and so on.
Run: deck-stack exec backend -- python -u rebal_timing_score.py"""
import json
import numpy as np, pandas as pd

STUDIES = "/app/.data/studies/"


def books_of(path):
    out = []
    for m in json.load(open(STUDIES + path))["months"]:
        w = {p["ticker"]: float(p.get("weight") or 1) for p in m["picks"] if p.get("ticker")}
        tot = sum(w.values())
        out.append((pd.Timestamp(m["date"]), {t: v / tot for t, v in w.items()} if tot else {}))
    return out


def load_px(books, start):
    """Daily split-cleaned price index (dates x tickers) for every ticker in books, from `start`. Needs django set up."""
    from compute_news_effect import load_candles
    tk = sorted({t for _, w in books for t in w})
    close = pd.DataFrame({t: d["Close"] for t, d in load_candles(tk).items()}).sort_index()
    close = close[close.index >= start - pd.Timedelta(days=5)]
    r = close.pct_change(fill_method=None)
    r = r.mask((r < -0.65) | (r > 2.0), 0.0)        # shortcut: split-like daily jumps zeroed (raw closes); a real -65% day is lost too
    return (1 + r.fillna(0)).cumprod().where(close.ffill().notna())


def simulate(books, px, delay=0, cost=0.0):
    """books [(formation date, {ticker: weight})]; px: daily split-cleaned price index (dates x tickers).
    Buy-and-hold between switches; cost per side x turnover at each switch. Returns daily equity."""
    days = px.index
    sw = [(int(days.searchsorted(d, side="right")) - 1 + delay, w) for d, w in books]
    sw = [(i, w) for i, w in sw if 0 <= i < len(days) - 1]
    eq, v, prev = pd.Series(np.nan, index=days), 1.0, {}
    for k, (i0, w) in enumerate(sw):
        i1 = sw[k + 1][0] if k + 1 < len(sw) else len(days) - 1
        if i1 <= i0:
            continue
        v0 = v
        v *= 1 - cost * sum(abs(w.get(t, 0) - prev.get(t, 0)) for t in set(w) | set(prev))
        seg = px.iloc[i0:i1 + 1]
        live = [t for t in w if t in seg and pd.notna(seg[t].iloc[0])]     # no price at entry: that weight sits in cash
        rel = sum(w[t] * seg[t].ffill() / seg[t].iloc[0] for t in live) + (1 - sum(w[t] for t in live))
        eq.iloc[i0:i1 + 1] = v * rel.values
        eq.iloc[i0] = v0                                    # switch-day close is pre-trade: the cost lands in the next day's return (incl. the first entry)
        v, prev = v * float(rel.iloc[-1]), w
    return eq.dropna()


def stats(eq):
    m = eq.resample("ME").last().pct_change().dropna()
    yrs = (eq.index[-1] - eq.index[0]).days / 365.25
    half = m.index[len(m) // 2]
    return dict(total=eq.iloc[-1] / eq.iloc[0] - 1, cagr=(eq.iloc[-1] / eq.iloc[0]) ** (1 / yrs) - 1,
                sharpe=m.mean() / m.std() * 12 ** .5, dd=float((eq / eq.cummax() - 1).min()),
                h1=float((1 + m[m.index < half]).prod() - 1), h2=float((1 + m[m.index >= half]).prod() - 1))


if __name__ == "__main__":
    import os
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
    import django; django.setup()
    end_b = books_of("flagship_history.json")
    mid_b = books_of("flagship_history_mid.json") if os.path.exists(STUDIES + "flagship_history_mid.json") else end_b[:1]   # no mid trace yet: delay arms only
    start = max(end_b[0][0], mid_b[0][0])
    end_b = [b for b in end_b if b[0] >= start]; mid_b = [b for b in mid_b if b[0] >= start]
    px = load_px(end_b + mid_b, start)
    today = px.index[-1]
    semi = sorted(end_b + [b for b in mid_b if b[0] <= today], key=lambda b: b[0])
    arms = [(f"monthly, trade day +{n}", end_b, n) for n in (0, 1, 2, 3, 5)] + \
           ([("semi-monthly, trade day +0", semi, 0), ("semi-monthly, trade day +1", semi, 1)] if len(mid_b) > 1 else [])
    print(f"{start.date()} to {today.date()}, daily closes; cost = per side x turnover")
    for c in (0.0, 0.0025):
        print(f"\ncost {c * 1e4:.0f} bps per side")
        print(f"{'arm':28}{'total':>10}{'CAGR':>8}{'Sharpe':>8}{'DD':>8}{'H1':>9}{'H2':>9}")
        for lab, bk, n in arms:
            s = stats(simulate(bk, px, n, c))
            print(f"{lab:28}{s['total']:>+10.0%}{s['cagr']:>+8.1%}{s['sharpe']:>8.2f}{s['dd']:>8.1%}{s['h1']:>+9.0%}{s['h2']:>+9.0%}")
