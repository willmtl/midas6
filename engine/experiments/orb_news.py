"""Opening-range breakout on news gappers ("stocks in play", Zarattini-Aziz 2023 style). Each session the 10 liquid
stocks with the largest absolute opening gap (known at 09:30: price >= $5 at the prior close, 20-session median dollar
volume >= $10M, ATR(14) >= $0.50, |gap| >= 3%) are the stocks in play. On Polygon 5-minute bars: the 09:30 bar is the
opening range (trades simulated on 1-minute bars); green bar = long on a stop at its high, red = short on a stop at its low (doji skipped), any later bar
that trades through fills at the level (or the bar's open if it gapped past). Stop = 10% of ATR(14) from the entry; a
bar that touches both entry and stop counts as stopped. Exit at the close. Size: risk 1% of equity per trade, at most
LEV/10 of equity in one name (LEV total). Costs: 5 bps per side + $0.005/share. The paper picks stocks by opening
5-minute relative volume; the gap ranking here is a stand-in that needs no 14 days of opening bars per ticker.
  deck-stack exec backend -- python -m engine.experiments.orb_news"""
import os
import concurrent.futures as cf
import numpy as np
import pandas as pd
from engine import data
from engine.metrics import stats
from engine.experiments.gap_news import panel

TOP, LEV, COST, CPS = 10, 4.0, 0.0005, 0.005


def bars_1m(tk, day):
    """Regular-session 1-minute bars, cached; same as data.bars_5m at 1-minute resolution."""
    def build():
        rows = data._polygon(f"/v2/aggs/ticker/{data._segments(tk, day, day)[0][0]}/range/1/minute/{day}/{day}", adjusted="false", limit=50000)
        if not rows:
            return pd.DataFrame(columns=["open", "high", "low", "close", "volume"])
        df = pd.DataFrame(rows).rename(columns={"o": "open", "h": "high", "l": "low", "c": "close", "v": "volume"})
        df.index = pd.to_datetime(df["t"], unit="ms", utc=True).dt.tz_convert("America/New_York")
        return df.between_time("09:30", "15:59")[["open", "high", "low", "close", "volume"]]
    return data._cached(f"bars1m/{tk}/{day}", build)


def secs(tk, t0):
    """1-second bars of the minute starting at t0 (tz-aware), cached."""
    def build():
        a = int(t0.timestamp() * 1000)
        rows = data._polygon(f"/v2/aggs/ticker/{tk}/range/1/second/{a}/{a + 59999}", adjusted="false", limit=50000)
        df = pd.DataFrame(rows, columns=["t", "o", "h", "l", "c"]).rename(columns={"o": "open", "h": "high", "l": "low", "c": "close"})
        return df.set_index("t")[["open", "high", "low", "close"]]
    return data._cached(f"secs/{tk}/{t0:%Y%m%d%H%M}", build)


def candidates(start="2018-01-01"):
    def build():
        p = panel(start)
        g = p.groupby("ticker")
        p["prev"] = g.close.shift()
        tr = np.maximum(p.high, p.prev) - np.minimum(p.low, p.prev)
        p["atr"] = tr.groupby(p.ticker).transform(lambda v: v.shift().rolling(14).mean())
        p["dvol"] = (p.close * p.volume).groupby(p.ticker).transform(lambda v: v.shift().rolling(20, min_periods=10).median())
        p["gap"] = p.open / p.prev - 1
        p["gapdays"] = g.date.diff().dt.days
        p = p[(p.prev >= 5) & (p.dvol >= 1e7) & (p.atr >= .5) & (p.gap.abs() >= .03) & (p.gapdays <= 4)]
        p = p.assign(a=p.gap.abs()).sort_values("a", ascending=False).groupby("date").head(TOP)
        return p[["date", "ticker", "prev", "open", "close", "gap", "atr", "dvol"]].reset_index(drop=True)
    return data._cached("orb_candidates", build)


def trade(row):
    """(weight-free) return of the ORB trade and the share price, or None if no trigger."""
    try:
        d = row.date.strftime("%Y-%m-%d")
        b, m = data.bars_5m(row.ticker, d), bars_1m(row.ticker, d)
    except Exception:
        return None
    if len(b) < 10 or len(m) < 30 or abs(b.open.iloc[0] / row.open - 1) > .02:      # missing bars or a bad first print
        return None
    o, rest = b.iloc[0], m[m.index >= b.index[0] + pd.Timedelta(minutes=5)]     # 5-min range, 1-min execution
    if o.close == o.open:
        return None
    side = 1 if o.close > o.open else -1
    lvl, dist = (o.high, row.atr * .1) if side == 1 else (o.low, row.atr * .1)
    hit = rest[(rest.high >= lvl) if side == 1 else (rest.low <= lvl)]
    if hit.empty:
        return None
    t0 = hit.index[0]
    entry = max(lvl, rest.loc[t0, "open"]) if side == 1 else min(lvl, rest.loc[t0, "open"])
    stop = entry - side * dist
    after = rest.loc[t0:]
    hs = after[(after.low <= stop) if side == 1 else (after.high >= stop)]
    if len(hs) and hs.index[0] == t0:             # entry minute touched both: replay it on 1-second bars
        sec = secs(row.ticker, t0)
        go = sec[(sec.high >= lvl) if side == 1 else (sec.low <= lvl)]
        if len(go):
            s0 = go.index[0]
            entry = max(lvl, go.open.iloc[0]) if side == 1 else min(lvl, go.open.iloc[0])
            stop = entry - side * dist
            later = sec.loc[s0:]                  # the entry second itself still counts as stopped if it touches
            if not ((later.low <= stop) if side == 1 else (later.high >= stop)).any():
                hs = after.iloc[1:][(after.low.iloc[1:] <= stop) if side == 1 else (after.high.iloc[1:] >= stop)]
    exit_ = stop if len(hs) else after.close.iloc[-1]
    if len(hs):
        bar = hs.iloc[0]
        if hs.index[0] != t0:                     # on the entry bar itself the open came before the entry: fill at the stop
            exit_ = min(stop, bar.open) if side == 1 else max(stop, bar.open)    # a gap through the stop fills worse
    return dict(date=row.date, ticker=row.ticker, side=side, entry=entry, ret=side * (exit_ / entry - 1),
                stop_pct=dist / entry, stopped=bool(len(hs)), rvol=o.volume * o.close / row.dvol)


def main(c=None, top=TOP):
    c = candidates() if c is None else c
    print(f"{len(c)} candidate ticker-days, {c.date.nunique()} sessions")
    with cf.ThreadPoolExecutor(8) as ex:
        t = pd.DataFrame([x for x in ex.map(trade, c.itertuples()) if x])
    t["net"] = t.ret - 2 * COST - 2 * CPS / t.entry
    t["w"] = np.minimum(0.01 / t.stop_pct, LEV / top)
    _dst = data.ROOT / "orb_trades.csv"
    _tmp = str(_dst) + ".tmp"
    t.to_csv(_tmp, index=False)
    os.replace(_tmp, _dst)
    sess = pd.DatetimeIndex(sorted(c.date.unique()))
    r = (t.w * t.net).groupby(t.date).sum().reindex(sess).fillna(0)
    eq = pd.concat([pd.Series(1.0, [sess[0] - pd.Timedelta(days=1)]), (1 + r).cumprod()])   # base 1.0: stats() measures from the first level
    pct = lambda v: f"{v:+.1%}"
    print(f"{len(t)} trades; mean {t.net.mean():+.3%} (gross {t.ret.mean():+.3%}), win {(t.net > 0).mean():.0%},"
          f" stopped {t.stopped.mean():.0%}, mean weight {t.w.mean():.2f}, R per trade {(t.net / t.stop_pct).mean():+.2f}")
    for name, e in (("all", eq), ("2018-2021", eq[:"2021-12-31"]), ("2022+", eq[eq.index[eq.index < "2022-01-01"][-1]:])):   # 2022+ from the 2021 year-end close
        s = stats(e / e.iloc[0])
        print(f"{name:10} CAGR {pct(s['cagr'])} Sharpe {s['sharpe']:.2f} max DD {pct(s['max_dd'])}")
    print((1 + r).groupby(r.index.year).prod().sub(1).to_string(float_format=pct))
    q = t.groupby(t.date.dt.year >= 2022).rvol.transform(lambda v: pd.qcut(v, 5, labels=False))
    print("gross / net mean by opening-bar volume share quintile (0 = lowest), IS 2018-2021 vs OOS 2022+:")
    print(t.groupby([t.date.dt.year >= 2022, q])[["ret", "net"]].mean().unstack(0).to_string(float_format=lambda v: f"{v:+.3%}"))
    print("by side:", t.groupby("side").net.agg(["mean", "size"]).to_dict())
    print("by gap direction (long = up-gap and green bar):", t.groupby([np.sign(t.side)]).net.mean().round(4).to_dict())


if __name__ == "__main__":
    main()
