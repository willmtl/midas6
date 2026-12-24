"""Kalshi daily BTC range buckets (KXBTC, 5 pm ET) vs a lognormal model priced off implied or realized vol, 2026-12-24.
Proxy for the year-end range bet (KXBTCY has no settled history). At h hours before the close, model each bucket's
odds as N(d2(lo)) - N(d2(hi)) from BTC spot (EODHD 1h close) and vol; buy YES at the candle's closing yes_ask when
model - ask - taker fee > edge, buy NO at 1 - yes_bid when (1 - model) - that - fee > edge. Settles on Kalshi's result.
Vol: Deribit DVOL (30-day implied, hourly) or trailing 7-day realized from 1h bars. Fee 0.07 * P * (1 - P) per contract.
Buckets only (no open-ended tails), within 6% of spot at the event open. IS = before 2026, OOS = 2026.
  python3 is stdlib-only here, so run in the backend image:
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/kalshi_btc_range.py"""
import json, math, time, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from engine import data

K = "https://api.elections.kalshi.com/trade-api/v2"
CUT = dt.datetime(2026, 11, 8, tzinfo=dt.timezone.utc)  # settled before this: /historical endpoints (Kalshi cutoff)
HOURS, EDGES, BAND = (24, 12, 6, 3, 1), (0.0, 0.02, 0.05, 0.10), 0.06


def kget(path):
    time.sleep(0.2)
    return json.loads(data._get(K + path, tries=8))


def ts(s):
    return int(dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())


def events():
    def build():
        out, cur = [], ""
        while True:
            d = kget("/events?series_ticker=KXBTC&status=settled&limit=200" + (f"&cursor={cur}" if cur else ""))
            out += [e["event_ticker"] for e in d["events"]]
            cur = d.get("cursor")
            if not cur or not d["events"]:
                return pd.DataFrame({"event": [e for e in out if e.endswith("17")]})
    return data._cached("kalshi/KXBTC_daily_events_20261224", build).event.tolist()


def markets(ev):
    def build():
        rows = []
        for base in ("/markets", "/historical/markets"):
            cur = ""
            while True:
                d = kget(f"{base}?event_ticker={ev}&limit=200" + (f"&cursor={cur}" if cur else ""))
                rows += d.get("markets") or []
                cur = d.get("cursor")
                if not cur or not d.get("markets"):
                    break
            if rows:
                break
        return pd.DataFrame([{k: m.get(k) for k in ("ticker", "strike_type", "floor_strike", "cap_strike", "result",
                                                    "open_time", "close_time")} for m in rows])
    return data._cached(f"kalshi/markets/{ev}", build)


def _px(c, side, f):
    v = (c.get(side) or {}).get(f) or (c.get(side) or {}).get(f + "_dollars")
    return float(v) if v is not None else np.nan


def candles(ev, mk, spot_open):
    """Hourly yes bid/ask closes for the buckets within BAND of spot at the open."""
    def build():
        b = mk[(mk.strike_type == "between") & ((mk.floor_strike + mk.cap_strike) / 2 / spot_open - 1).abs().le(BAND)]
        o, c = ts(mk.open_time.min()), ts(mk.close_time.max())
        rows = []
        if pd.Timestamp(mk.close_time.max()) >= CUT:
            d = kget(f"/series/KXBTC/events/{ev}/candlesticks?start_ts={o}&end_ts={c}&period_interval=60")
            got = dict(zip(d["market_tickers"], d["market_candlesticks"]))
        else:
            got = {t: kget(f"/historical/markets/{t}/candlesticks?start_ts={o}&end_ts={c}&period_interval=60")
                   .get("candlesticks", []) for t in b.ticker}
        for t in b.ticker:
            for x in got.get(t, []):
                rows.append((t, x["end_period_ts"], _px(x, "yes_bid", "close"), _px(x, "yes_ask", "close")))
        return pd.DataFrame(rows, columns=["ticker", "t", "bid", "ask"])
    return data._cached(f"kalshi/candles/{ev}", build)


def dvol():
    def build():
        end, out = int(time.time() * 1000), []
        start = int(dt.datetime(2024, 5, 1, tzinfo=dt.timezone.utc).timestamp() * 1000)
        while end > start:
            d = json.loads(data._get(f"https://www.deribit.com/api/v2/public/get_volatility_index_data?currency=BTC"
                                     f"&start_timestamp={start}&end_timestamp={end}&resolution=3600"))["result"]
            if not d["data"]:
                break
            out += d["data"]
            end = d.get("continuation") or min(r[0] for r in d["data"]) - 1
            time.sleep(0.2)
        return pd.DataFrame(out, columns=["t", "o", "h", "l", "c"]).drop_duplicates("t").sort_values("t")
    s = data._cached("deribit/dvol_btc_1h_20261224", build)
    return pd.Series(s.c.values / 100, index=pd.to_datetime(s.t, unit="ms", utc=True))


def btc():
    raw = data._cached("crypto1h/BTC-USD.CC_20261223", lambda: None)
    raw = raw.set_index(raw.columns[0]).sort_index()
    idx = pd.to_datetime(raw.index, utc=True) if not isinstance(raw.index, pd.DatetimeIndex) else raw.index.tz_convert("UTC") if raw.index.tz else raw.index.tz_localize("UTC")
    close = pd.Series(raw.close.values, index=idx + pd.Timedelta(hours=1))  # bar labelled by its start: close at +1h
    rv = np.log(close).diff().rolling(24 * 7).std() * math.sqrt(24 * 365)
    return close, rv


N = np.vectorize(lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2))))


def prob(S, lo, hi, sig, T):
    d = lambda k: (np.log(S / k) - sig * sig * T / 2) / (sig * np.sqrt(T))
    return N(d(lo)) - N(d(hi))


def build_trades():
    close, rv = btc()
    iv = dvol()
    evs = events()
    print(len(evs), "daily events")
    def one(ev):
        mk = markets(ev)
        if mk.empty:
            return None
        o = pd.Timestamp(mk.open_time.min()).floor("h")
        s0 = close.asof(o)
        if not s0 == s0:
            return None
        return ev, mk, candles(ev, mk, s0)
    with ThreadPoolExecutor(2) as ex:
        got = [g for g in ex.map(one, evs) if g]
    rows = []
    for ev, mk, cd in got:
        if cd.empty:
            continue
        cl = pd.Timestamp(mk.close_time.max())
        m = mk.set_index("ticker")
        for h in HOURS:
            t = cl - pd.Timedelta(hours=h)
            x = cd[cd.t == int(t.timestamp())]
            S = close.asof(t)
            if x.empty or not S == S or t < pd.Timestamp(mk.open_time.min()):
                continue
            mm = m.loc[x.ticker]
            T = h / (24 * 365)
            for vname, sig in (("dvol", iv.asof(t)), ("rv7d", rv.asof(t))):
                p = prob(S, mm.floor_strike.values, mm.cap_strike.values + 0.01, sig, T)
                rows.append(pd.DataFrame({"event": ev, "day": cl.date(), "h": h, "vol": vname, "sig": sig,
                                          "ticker": x.ticker.values, "dist": ((mm.floor_strike.values + mm.cap_strike.values) / 2 / S - 1) / (sig * math.sqrt(T)),
                                          "p": p, "bid": x.bid.values, "ask": x.ask.values,
                                          "win": (mm.result.values == "yes").astype(float)}))
    return pd.concat(rows, ignore_index=True)


def trades(df, edge):
    fee = lambda q: 0.07 * q * (1 - q)
    y = df[(df.ask > 0) & (df.ask < 1)].assign(side="yes", cost=lambda d: d.ask)
    y = y.assign(e=y.p - y.cost - fee(y.cost), pnl=y.win - y.cost - fee(y.cost))
    n = df[(df.bid > 0) & (df.bid < 1)].assign(side="no", cost=lambda d: 1 - d.bid)
    n = n.assign(e=(1 - n.p) - n.cost - fee(n.cost), pnl=(1 - n.win) - n.cost - fee(n.cost))
    return pd.concat([y, n])[lambda d: d.e > edge]


def summ(t):
    if t.empty:
        return "n=0"
    w = t.pnl.sort_values(ascending=False)
    day = t.groupby("day").pnl.sum()
    top = w.head(max(1, len(w) // 100)).sum()
    return (f"n={len(t):6d} days={t.day.nunique():4d} median={t.pnl.median():+.3f} hit={(t.pnl > 0).mean():.2f} "
            f"sum={t.pnl.sum():+8.1f} perCost={t.pnl.sum() / t.cost.sum():+.3f} top1%={top:+7.1f} ex-top1%={t.pnl.sum() - top:+8.1f} "
            f"daysUp={(day > 0).mean():.2f} worstDay={day.min():+.1f}")


if __name__ == "__main__":
    df = build_trades()
    df["oos"] = pd.to_datetime(df.day) >= "2026-01-01"
    print("rows", len(df), "days", df.day.nunique(), df.day.min(), "->", df.day.max())
    # calibration: model vs market vs outcome, by model-probability decile
    for v in ("dvol", "rv7d"):
        d = df[(df.vol == v) & (df.ask > 0) & (df.ask < 1)].copy()
        d["mid"] = (d.bid.clip(lower=0) + d.ask) / 2
        d["q"] = pd.cut(d.p, [0, .02, .05, .1, .2, .3, .5, 1])
        print(f"\ncalibration {v}  (model p bucket: mean model, mean market mid, actual win rate, n)")
        print(d.groupby("q", observed=True).agg(model=("p", "mean"), mid=("mid", "mean"), won=("win", "mean"), n=("win", "size")).round(3).to_string())
    for v in ("dvol", "rv7d"):
        for edge in EDGES:
            t = trades(df[df.vol == v], edge)
            print(f"\n== {v} edge>{edge:.2f}\n all  {summ(t)}\n IS   {summ(t[~t.oos])}\n OOS  {summ(t[t.oos])}")
            for side in ("yes", "no"):
                print(f" {side:4} IS  {summ(t[(t.side == side) & ~t.oos])}\n {side:4} OOS {summ(t[(t.side == side) & t.oos])}")
            if edge == 0.05:
                for h in HOURS:
                    print(f"  h={h:2d} IS {summ(t[(t.h == h) & ~t.oos])}\n       OOS {summ(t[(t.h == h) & t.oos])}")
                for lo, hi in ((0, .5), (.5, 1), (1, 2), (2, 9)):
                    s = t[t.dist.abs().between(lo, hi, inclusive="left")]
                    print(f"  |dist| {lo}-{hi} sd IS {summ(s[~s.oos])}\n              OOS {summ(s[s.oos])}")
