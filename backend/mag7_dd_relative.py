"""
Pine v6 "DD Downside - Relative Leadership" (user's paste, 2026-12-18) on the Mag 7, standalone.
Score = 0.7 * DD(stock/QQQ) + 0.3 * DD(QQQ/SPY); DD = EMA5(log ret) / (sqrt(EMA14(min(ret,0)^2)) + 0.05 * dd30).
Long a name while its line is green (> 0) on BOTH daily and weekly, else cash (0%).
Weekly line at each daily close = the weekly chart's live bar (this week's close so far), no lookahead;
"wk-done" uses the last completed week instead. Signal at close t, held t -> t+1 (MOC).

Run:  deck-stack exec backend -- python -u mag7_dd_relative.py
"""
import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np, pandas as pd
from core.models import Candle

MAG7 = ["AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA"]
RET_LEN, DOWN_LEN, DD_LEN, DD_W, STOCK_W = 5, 14, 30, 0.05, 0.70


def dd_parts(src):
    """Per-bar EMA states so the live weekly bar can be stepped from the last completed week."""
    ret = np.log(src / src.shift(1))
    m = ret.ewm(span=RET_LEN, adjust=False, min_periods=RET_LEN).mean()
    d2 = (ret.clip(upper=0) ** 2).ewm(span=DOWN_LEN, adjust=False, min_periods=DOWN_LEN).mean()
    return m, d2


def dd_score(src):
    m, d2 = dd_parts(src)
    dd = (1 - src / src.rolling(DD_LEN).max()).clip(lower=0)
    return m / np.maximum(np.sqrt(d2) + dd * DD_W, 1e-6)


def dd_live_weekly(daily_src):
    """Weekly DD at each daily close with this week's bar = today's value."""
    wk = daily_src.resample("W-FRI").last().dropna()
    m, d2 = dd_parts(wk)
    wid = daily_src.index.to_period("W-FRI").to_timestamp(how="end").normalize()
    wk.index = wk.index.normalize()
    prev = wk.index.to_series().shift(1)            # previous completed week for each week
    p = prev.reindex(wid).values
    pc, pm, pd2 = (s.reindex(p).values for s in (wk, m, d2))
    c = daily_src.values
    ret = np.log(c / pc)
    a1, a2 = 2 / (RET_LEN + 1), 2 / (DOWN_LEN + 1)
    mm = a1 * ret + (1 - a1) * pm
    dd2 = a2 * np.minimum(ret, 0) ** 2 + (1 - a2) * pd2
    # peak over the last DD_LEN-1 completed weeks plus today
    pk = wk.rolling(DD_LEN - 1).max().reindex(p).values
    dd = np.clip(1 - c / np.fmax(pk, c), 0, None)
    out = mm / np.maximum(np.sqrt(dd2) + dd * DD_W, 1e-6)
    return pd.Series(np.where(np.isnan(pk), np.nan, out), index=daily_src.index)


def relative(stock, qqq, spy, f):
    return STOCK_W * f(stock / qqq) + (1 - STOCK_W) * f(qqq / spy)


def stats(r):
    r = r.dropna()
    eq = (1 + r).cumprod()
    yrs = len(r) / 252
    cagr = eq.iloc[-1] ** (1 / yrs) - 1
    sh = r.mean() / r.std() * np.sqrt(252) if r.std() > 0 else np.nan
    return f"{cagr*100:7.1f}% {sh:5.2f} {(eq / eq.cummax().clip(lower=1) - 1).min()*100:7.1f}%"


def main():
    big = pd.DataFrame.from_records(list(Candle.objects.filter(ticker__in=MAG7 + ["SPY", "QQQ"], interval="1d")
                                         .values_list("ticker", "date", "close")), columns=["t", "d", "c"])
    big["d"] = pd.to_datetime(big["d"])
    px = {k: g.set_index("d")["c"].sort_index().astype(float) for k, g in big.groupby("t")}
    spy, qqq = px["SPY"], px["QQQ"]
    weekly_done = lambda s: dd_score(s.resample("W-FRI").last().dropna()).reindex(
        s.index, method="ffill")    # week value known at its Friday close
    books = {}
    for tk in MAG7:
        df = pd.concat([px[tk], qqq, spy], axis=1, keys=["s", "q", "p"]).dropna()
        s, q, p = df["s"], df["q"], df["p"]
        d = relative(s, q, p, dd_score) > 0
        w = relative(s, q, p, dd_live_weekly) > 0
        wd = (STOCK_W * weekly_done(s / q) + (1 - STOCK_W) * weekly_done(q / p)) > 0
        r = s.pct_change().shift(-1)                  # return earned after the signal close
        rules = {"B&H": pd.Series(True, index=s.index), "daily": d, "weekly": w,
                 "daily+weekly": d & w, "daily+wk-done": d & wd}
        for name, sig in rules.items():
            books.setdefault(name, {})[tk] = (r * sig).iloc[60:-1]
            books.setdefault(name + " %in", {})[tk] = sig.iloc[60:-1].mean()
    first = max(px[t].index[0] for t in MAG7)
    for era, lo in [("all", first), ("2016+", "2016"), ("2021+", "2021")]:
        print(f"\n== {era}  (start {pd.Timestamp(lo).date()})   CAGR  Sharpe  MaxDD  | per-name Sharpe")
        for name in ["B&H", "daily", "weekly", "daily+weekly", "daily+wk-done"]:
            per = pd.DataFrame(books[name]).loc[lo:]
            ew = per.mean(axis=1)                     # equal-weight 7 sleeves, idle sleeves in cash
            names = " ".join(f"{t}:{stats(per[t]).split()[1]}" for t in MAG7)
            print(f"{name:14s} {stats(ew)} | {names}")
    print("\n% days long:", {n: round(np.mean(list(books[n + ' %in'].values())) * 100) for n in
                             ["daily", "weekly", "daily+weekly", "daily+wk-done"]})


if __name__ == "__main__":
    main()
