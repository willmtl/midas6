"""Kalshi settled events + markets + hourly candles for CPI, S&P/Nasdaq daily range and city high-temperature series
-> engine/.cache/kalshi_hist/{events,markets,candles}_<SERIES>.parquet (per-event resume cache in _work/).
Settled before the /historical cutoff: /historical/markets + per-market /historical/markets/<t>/candlesticks (only
markets with volume > 0); later: /markets + one /series/<s>/events/<ev>/candlesticks call.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/ideas100/fetch/kalshi_hist.py [SERIES ...]"""
import os, sys, datetime as dt
import pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from common import get

K = "https://api.elections.kalshi.com/trade-api/v2"
OUT = "engine/.cache/kalshi_hist"
SERIES = sys.argv[1:] or ["KXCPI", "KXCPIYOY", "KXCPICORE", "KXCPICOREYOY", "KXHIGHNY", "KXHIGHCHI", "KXHIGHMIA",
                          "KXHIGHAUS", "KXINX", "KXNASDAQ100"]
GAP = 0.22
cut = pd.Timestamp(get(K + "/historical/cutoff")["market_settled_ts"])
MK = ["ticker", "event_ticker", "strike_type", "floor_strike", "cap_strike", "result", "expiration_value", "open_time",
      "close_time", "expected_expiration_time", "settlement_ts"]


def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def px(c, side):
    v = c.get(side) or {}
    return f(v.get("close") if v.get("close") is not None else v.get("close_dollars"))


def ts(s):
    return int(pd.Timestamp(s).timestamp())


def pages(url, key):
    out, cur = [], ""
    while True:
        d = get(url + (f"&cursor={cur}" if cur else ""), min_gap=GAP)
        out += d.get(key) or []
        cur = d.get("cursor")
        if not cur or not d.get(key):
            return out


for s in SERIES:
    w = f"{OUT}/_work/{s}"
    os.makedirs(w, exist_ok=True)
    evs = pages(f"{K}/events?series_ticker={s}&status=settled&limit=200", "events")
    ev = pd.DataFrame([{k: e.get(k) for k in ("event_ticker", "series_ticker", "title", "sub_title", "strike_date",
                                               "category")} for e in evs]).drop_duplicates("event_ticker")
    print(s, len(ev), "events", flush=True)
    for i, e in enumerate(ev.event_ticker):
        fm, fc = f"{w}/{e}.m.parquet", f"{w}/{e}.c.parquet"
        if os.path.exists(fc):
            continue
        ms = pages(f"{K}/markets?event_ticker={e}&limit=200", "markets") or \
            pages(f"{K}/historical/markets?event_ticker={e}&limit=200", "markets")
        if not ms:
            continue
        m = pd.DataFrame([{**{k: x.get(k) for k in MK},
                           "volume": f(x.get("volume_fp") if x.get("volume_fp") is not None else x.get("volume")),
                           "last_price": f(x.get("last_price_dollars")),
                           "open_interest": f(x.get("open_interest_fp") if x.get("open_interest_fp") is not None
                                              else x.get("open_interest"))} for x in ms])
        m.to_parquet(fm, index=False)
        o, c = ts(m.open_time.min()), ts(m.close_time.max())
        rows = []
        # Kalshi caps 5000 candles per call: long-lived markets get hourly for the last 4990 h plus daily for all
        wins = [(60, max(o, c - 4990 * 3600))] + ([(1440, o)] if c - o > 4990 * 3600 else [])
        for per, o2 in wins:
            if pd.Timestamp(m.close_time.max()) >= cut:
                d = get(f"{K}/series/{s}/events/{e}/candlesticks?start_ts={o2}&end_ts={c}&period_interval={per}", min_gap=GAP)
                got = dict(zip(d.get("market_tickers", []), d.get("market_candlesticks", [])))
            else:
                got = {}
                for t in m.ticker[m.volume.fillna(0) > 0]:
                    got[t] = get(f"{K}/historical/markets/{t}/candlesticks?start_ts={o2}&end_ts={c}&period_interval={per}",
                                 min_gap=GAP).get("candlesticks", [])
            for t, cs in got.items():
                for x in cs:
                    rows.append((t, per, x["end_period_ts"], px(x, "yes_bid"), px(x, "yes_ask"),
                                 f((x.get("price") or {}).get("close")), f(x.get("volume")), f(x.get("open_interest"))))
        pd.DataFrame(rows, columns=["ticker", "period_min", "t", "yes_bid", "yes_ask", "last", "volume", "open_interest"]).to_parquet(fc, index=False)
        if i % 100 == 0:
            print(s, i, e, len(rows), flush=True)
    ms = [pd.read_parquet(f"{w}/{x}") for x in sorted(os.listdir(w)) if x.endswith(".m.parquet")]
    cs = [pd.read_parquet(f"{w}/{x}") for x in sorted(os.listdir(w)) if x.endswith(".c.parquet")]
    ev.to_parquet(f"{OUT}/events_{s}.parquet", index=False)
    M = pd.concat(ms, ignore_index=True)
    C = pd.concat([c for c in cs if len(c)], ignore_index=True)
    M.to_parquet(f"{OUT}/markets_{s}.parquet", index=False)
    C.to_parquet(f"{OUT}/candles_{s}.parquet", index=False)
    print("DONE", s, len(ev), "events", len(M), "markets", len(C), "candles", M.close_time.min(), M.close_time.max(), flush=True)
