"""Analyst rating news split by the stock's trend at the event (analyst_ratings pooled every trend). Question: does an
upgrade make an uptrend go up faster, or a downtrend fall slower? Trend known the session before entry: up = close >
SMA50 > SMA200, down = close < SMA50 < SMA200, else mixed. Entry = analyst_ratings timing (pre-09:30 ET: that open, else
next open), same universe ($3+, $1M median dollar volume, one event per ticker per 30 days). Outcome = open -> close h-1
sessions later, minus the same-day mean of every universe stock in the same trend state (the trend's own drift), so
"excess > 0" in an uptrend = faster up, in a downtrend = slower down. Tails reported: median, share beating the same-day peer median, mean without the
top 1%; IS 2017-2020 vs OOS 2021+.
  deck-stack exec backend -- python -m engine.experiments.analyst_trend"""
import concurrent.futures as cf
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.gap_news import panel

BUY = {"buy", "strong buy", "outperform", "overweight", "market outperform", "sector outperform", "accumulate", "positive", "add"}


def month(m):   # same cache as analyst_ratings.month; copied: importing analyst_ratings pulls exchange_calendars via insider_cluster
    a = pd.Period(m, "M")
    cols = ["date", "time", "ticker", "rating_action", "rating", "price_target", "previous_price_target", "firm"]
    return data._cached(f"benzinga/ratings_{m}", lambda: pd.DataFrame(
        data._polygon("/benzinga/v1/ratings", limit=1000, **{"date.gte": str(a.start_time.date()), "date.lt": str((a + 1).start_time.date())}),
        columns=cols)[cols])

HOLDS = (5, 21, 63)


def main():
    months = [str(p) for p in pd.period_range("2016-10", pd.Timestamp.today().to_period("M") - 1, freq="M")]
    with cf.ThreadPoolExecutor(4) as ex:
        b = pd.concat(list(ex.map(month, months)), ignore_index=True)
    b = b[b.ticker.str.fullmatch(r"[A-Z]{1,5}", na=False)]
    pt = pd.to_numeric(b.price_target, errors="coerce") / pd.to_numeric(b.previous_price_target, errors="coerce")
    typ = {"upgrade": b.rating_action == "upgrades", "init_buy": b.rating_action.str.startswith("initiates") & b.rating.str.lower().isin(BUY),
           "pt_up20": pt >= 1.2, "downgrade": b.rating_action == "downgrades", "pt_cut20": pt <= 1 / 1.2}
    b["filed"] = pd.to_datetime(b.date) - pd.to_timedelta((b.time.fillna("23:59") < "09:30").astype(int), unit="D")

    p = panel()
    sess = pd.DatetimeIndex(sorted(p.date.unique()))
    cl = p.pivot(index="date", columns="ticker", values="close").reindex(sess)
    op = p.pivot(index="date", columns="ticker", values="open").reindex(sess)
    dv = (cl * p.pivot(index="date", columns="ticker", values="volume").reindex(sess)).rolling(20, min_periods=10).median().shift()
    s50, s200 = cl.rolling(50, min_periods=50).mean(), cl.rolling(200, min_periods=200).mean()
    state = pd.DataFrame(np.select([(cl > s50) & (s50 > s200), (cl < s50) & (s50 < s200)], [1.0, -1.0], 0.0),
                         index=sess, columns=cl.columns).where(s200.notna()).shift()   # 1 up, -1 down, 0 mixed; known before the entry open
    del s50, s200
    ok = (cl.shift() >= 3) & (dv >= 1e6) & state.notna()
    fwd = {h: (cl.ffill(limit=max(HOLDS)).shift(-(h - 1)) / op - 1).clip(-0.95, 5) for h in HOLDS}   # clip bad prints; delisted inside the hold: exit at the last close
    ST = {"up": 1.0, "down": -1.0, "mixed": 0.0}
    base = {h: {v: fwd[h].where(ok & (state == v)) for v in ST.values()} for h in HOLDS}
    med = {h: {v: x.median(axis=1) for v, x in base[h].items()} for h in HOLDS}   # hit rate vs peer median: skew-neutral
    base = {h: {v: x.mean(axis=1) for v, x in base[h].items()} for h in HOLDS}
    print("state share of universe:", {k: round(float((state == v)[ok].sum().sum() / ok.sum().sum()), 2) for k, v in ST.items()})

    rows = []
    for name, mask in typ.items():
        e = b[mask & b.ticker.isin(cl.columns)].sort_values("filed")
        e = e[e.groupby("ticker").filed.diff().dt.days.fillna(999) > 30][["ticker", "filed"]].copy()
        e["i"] = sess.searchsorted(e.filed, side="right")
        e = e[e.i < len(sess)]
        ci = cl.columns.get_indexer(e.ticker)
        e["ok"] = ok.values[e.i, ci]
        e["state"] = state.values[e.i, ci]
        e = e[e.ok.astype(bool)]
        e["oos"] = sess[e.i] >= "2021-01-01"
        for h in HOLDS:
            raw = fwd[h].values[e.i, cl.columns.get_indexer(e.ticker)]
            bl = np.array([base[h][s].iat[i] for s, i in zip(e.state, e.i)])
            e[f"x{h}"] = raw - bl
            e[f"w{h}"] = raw > np.array([med[h][s].iat[i] for s, i in zip(e.state, e.i)])
        for st, v in ST.items():
            for per, g in (("IS", e[(e.state == v) & ~e.oos]), ("OOS", e[(e.state == v) & e.oos])):
                for h in HOLDS:
                    x = g[f"x{h}"].dropna()
                    w = g.loc[x.index, f"w{h}"]
                    if len(x) < 30:
                        continue
                    trim = x[x < x.quantile(0.99)]
                    rows.append(dict(type=name, trend=st, per=per, h=h, n=len(x), mean=x.mean() * 100, t=x.mean() / x.std() * np.sqrt(len(x)),
                                     median=x.median() * 100, beat_med=w.mean() * 100, mean_x_top1=trim.mean() * 100))
    r = pd.DataFrame(rows)
    pd.set_option("display.width", 200)
    print(r.to_string(index=False, float_format=lambda v: f"{v:+.2f}"))
    return r


if __name__ == "__main__":
    main()
